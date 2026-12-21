"""Per-configuration asynchronous bandwidth limiting.

The module implements a token bucket without importing ``main`` at module load
 time.  That keeps the application import graph acyclic and makes the limiter
usable in unit tests.  A zero rate means unlimited traffic.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Final

MIN_RATE: Final[int] = 1  # bytes/second; positive rates are respected exactly
MIN_BURST: Final[int] = 16 * 1024
MAX_RATE: Final[int] = 10 * 1024**4  # defensive input bound (10 TiB/s)
BUCKET_IDLE_TTL: Final[float] = 15 * 60


@dataclass(slots=True)
class _Bucket:
    """A serialized token bucket that also handles chunks larger than capacity."""

    rate: int
    capacity: float = field(init=False)
    tokens: float = field(init=False)
    updated_at: float = field(init=False)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def __post_init__(self) -> None:
        self.rate = max(MIN_RATE, min(int(self.rate), MAX_RATE))
        self.capacity = float(max(MIN_BURST, self.rate))
        self.tokens = self.capacity
        self.updated_at = time.monotonic()

    def _refill(self, now: float | None = None) -> None:
        current = time.monotonic() if now is None else now
        elapsed = max(0.0, current - self.updated_at)
        if elapsed:
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.updated_at = current

    async def consume(self, amount: int) -> None:
        """Wait for ``amount`` bytes of credit, including oversized chunks.

        The previous implementation waited for an entire chunk to fit into the
        bucket.  For a 256 KiB relay read and a 1 KiB/s limit that could never
        happen because bucket capacity was only 16 KiB.  Here credit is consumed
        in bounded slices so every valid positive rate eventually makes progress.
        """
        remaining = max(0, int(amount))
        if not remaining:
            return

        async with self.lock:
            while remaining:
                self._refill()
                available = min(float(remaining), self.tokens)
                if available >= 1:
                    used = min(remaining, int(available))
                    self.tokens -= used
                    remaining -= used
                    continue

                # Sleep only until one token is available, then re-evaluate.
                wait_seconds = max(0.001, (1.0 - self.tokens) / self.rate)
                await asyncio.sleep(min(wait_seconds, 1.0))


_buckets: dict[str, _Bucket] = {}


def _get_bucket(config_id: str, rate: int) -> _Bucket:
    normalized = max(MIN_RATE, min(int(rate), MAX_RATE))
    bucket = _buckets.get(config_id)
    if bucket is None or bucket.rate != normalized:
        bucket = _Bucket(normalized)
        _buckets[config_id] = bucket
    return bucket


async def throttle(config_id: str, nbytes: int) -> None:
    """Apply the configured upload/download rate limit for a link.

    The link is fetched at call time so this module does not create a circular
    import when ``main`` imports the relay routers.
    """
    if not config_id or nbytes <= 0:
        return

    from main import LINKS, LINKS_LOCK  # deliberate lazy import

    async with LINKS_LOCK:
        link = LINKS.get(config_id)
        rate = int((link or {}).get("speed_limit_bytes", 0) or 0)

    if rate <= 0:
        _buckets.pop(config_id, None)
        return

    await _get_bucket(config_id, rate).consume(int(nbytes))


def reset_bucket(config_id: str | None = None) -> None:
    """Forget one bucket, or all buckets when no config ID is supplied."""
    if config_id is None:
        _buckets.clear()
    else:
        _buckets.pop(config_id, None)


def prune_buckets(max_idle_seconds: float = BUCKET_IDLE_TTL) -> int:
    """Remove idle buckets; returns the number removed."""
    now = time.monotonic()
    stale = [key for key, bucket in _buckets.items()
             if now - bucket.updated_at > max_idle_seconds and not bucket.lock.locked()]
    for key in stale:
        _buckets.pop(key, None)
    return len(stale)


__all__ = ["throttle", "reset_bucket", "prune_buckets"]

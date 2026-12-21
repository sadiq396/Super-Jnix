"""XHTTP relay endpoints (packet-up and stream-up transports).

This module preserves the route contract used by generated VLESS share links:

    GET  /xhttp-siz10/{mode}/{uuid}/{session_id}
    POST /xhttp-siz10/packet-up/{uuid}/{session_id}/{seq}
    POST /xhttp-siz10/stream-up/{uuid}/{session_id}

The implementation uses bounded queues and sequence buffers, incremental
VLESS-header parsing, exact per-chunk quota accounting, strict session binding,
and deterministic teardown.  A session is always bound to one config, client
IP and transport mode.
"""

from __future__ import annotations

import asyncio
import secrets
import socket
import time
from datetime import datetime
from typing import Any, AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from main import (
    LINKS,
    LINKS_LOCK,
    connections,
    error_logs,
    is_ip_allowed,
    is_link_allowed,
    logger,
    resolve_client_ip,
    save_state,
    stats,
)
from relay_vless import (
    IncompleteVlessHeader,
    check_and_use,
    parse_vless_header,
    parse_vless_header_bytes,
)
from speed_limit import throttle

router = APIRouter()

# Memory, networking and lifecycle bounds.
XHTTP_BUF = 64 * 1024
DOWNLINK_QUEUE_MAX = 32
SESSION_IDLE_TIMEOUT = 45.0
REAPER_INTERVAL = 10.0
TCP_CONNECT_TIMEOUT = 10.0
MAX_HEADER_BUFFER = 1024
MAX_PACKET_BYTES = 1024 * 1024
MAX_SEQUENCE_AHEAD = 64
MAX_SEQUENCE_BUFFER_BYTES = 2 *  1024 * 1024
WRITE_HIGH_WATER = 512 * 1024
SOCK_BUF_SIZE = 1024 * 1024

FINGERPRINTS = {
    "chrome": {
        "content-type": "application/grpc",
        "cache-control": "no-cache, no-store",
        "x-accel-buffering": "no",
    },
    "plain": {
        "content-type": "application/octet-stream",
        "cache-control": "no-store",
        "x-accel-buffering": "no",
    },
}
DEFAULT_FINGERPRINT = "chrome"

xhttp_sessions: dict[str, dict[str, Any]] = {}
XHTTP_LOCK = asyncio.Lock()
_reaper_task: asyncio.Task | None = None


def _resp_headers(fingerprint: str) -> dict[str, str]:
    selected = FINGERPRINTS.get((fingerprint or "").lower(), FINGERPRINTS[DEFAULT_FINGERPRINT])
    return dict(selected)


def _tune_socket(writer: asyncio.StreamWriter) -> None:
    sock = writer.transport.get_extra_info("socket")
    if sock is None:
        return
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, SOCK_BUF_SIZE)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, SOCK_BUF_SIZE)
    except OSError:
        # Some managed hosts deliberately restrict socket buffer tuning.
        pass


def _req_client_ip(request: Request) -> str:
    return resolve_client_ip(request)


def _req_ua(request: Request) -> str:
    return (request.headers.get("user-agent") or "")[:300]


def _record_error(error: BaseException, context: str) -> None:
    error_logs.append({
        "error": f"{context}: {type(error).__name__}: {str(error)[:300]}",
        "time": datetime.now().isoformat(),
    })
    stats["total_errors"] = int(stats.get("total_errors", 0) or 0) + 1


async def _check_link(uuid: str) -> dict:
    async with LINKS_LOCK:
        link = LINKS.get(uuid)
        if not is_link_allowed(link):
            raise HTTPException(status_code=403, detail="not authorized")
        return dict(link)


async def _get_or_create_session(
    uuid: str,
    mode: str,
    session_id: str,
    ip: str = "نامشخص",
    ua: str = "",
) -> dict[str, Any]:
    if mode not in {"packet-up", "stream-up"}:
        raise HTTPException(status_code=404, detail="unknown XHTTP mode")
    if not session_id or len(session_id) > 128:
        raise HTTPException(status_code=400, detail="invalid session id")

    await _check_link(uuid)
    async with XHTTP_LOCK:
        existing = xhttp_sessions.get(session_id)
        if existing is not None:
            if (existing["uuid"], existing["mode"], existing["ip"]) != (uuid, mode, ip):
                raise HTTPException(status_code=409, detail="session binding mismatch")
            if existing["closed"]:
                raise HTTPException(status_code=410, detail="session closed")
            existing["last_seen"] = time.monotonic()
            return existing

        async with LINKS_LOCK:
            link = LINKS.get(uuid)
            if not is_link_allowed(link):
                raise HTTPException(status_code=403, detail="not authorized")
            allowed_ip = is_ip_allowed(link, uuid, ip)
        if not allowed_ip:
            logger.warning("XHTTP rejected config=%s ip=%s (IP limit)", uuid[:8], ip)
            raise HTTPException(status_code=403, detail="IP limit reached")

        conn_id = secrets.token_urlsafe(9)
        connection = {
            "uuid": uuid,
            "ip": ip,
            "connected_at": datetime.now().isoformat(),
            "bytes": 0,
            "transport": f"xhttp-{mode}",
            "user_agent": ua,
        }
        connections[conn_id] = connection
        session = {
            "uuid": uuid,
            "mode": mode,
            "session_id": session_id,
            "conn_id": conn_id,
            "ip": ip,
            "user_agent": ua,
            "writer": None,
            "downlink_task": None,
            "down_q": asyncio.Queue(maxsize=DOWNLINK_QUEUE_MAX),
            "last_seen": time.monotonic(),
            "closed": False,
            "tcp_open": False,
            "write_lock": asyncio.Lock(),
            "header_buffer": bytearray(),
            "seq_buffer": {},
            "seq_buffer_bytes": 0,
            "next_seq": 0,
            "first_downlink_frame": True,
        }
        xhttp_sessions[session_id] = session
        logger.info("XHTTP session created mode=%s id=%s config=%s ip=%s", mode, session_id[:8], uuid[:8], ip)
        return session


async def _safe_close_writer(writer: asyncio.StreamWriter | None) -> None:
    if writer is None:
        return
    try:
        writer.close()
        await writer.wait_closed()
    except (OSError, RuntimeError, ConnectionError):
        pass


async def _teardown(session_id: str, *, reason: str = "closed") -> None:
    async with XHTTP_LOCK:
        session = xhttp_sessions.pop(session_id, None)
        if session is None:
            return
        session["closed"] = True

    current = asyncio.current_task()
    task = session.get("downlink_task")
    if task is not None and task is not current and not task.done():
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    await _safe_close_writer(session.get("writer"))
    connections.pop(session.get("conn_id"), None)

    queue = session.get("down_q")
    if queue is not None:
        # Ensure the streaming response can finish even when the queue is full.
        while queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        try:
            queue.put_nowait(None)
        except asyncio.QueueFull:
            pass

    logger.info("XHTTP session removed id=%s reason=%s active=%d", session_id[:8], reason, len(xhttp_sessions))


async def _reaper() -> None:
    while True:
        await asyncio.sleep(REAPER_INTERVAL)
        now = time.monotonic()
        async with XHTTP_LOCK:
            stale_ids = [sid for sid, session in xhttp_sessions.items()
                         if now - session["last_seen"] > SESSION_IDLE_TIMEOUT]
        for session_id in stale_ids:
            await _teardown(session_id, reason="idle timeout")


def ensure_reaper() -> None:
    global _reaper_task
    if _reaper_task is None or _reaper_task.done():
        _reaper_task = asyncio.create_task(_reaper(), name="super-jinx-xhttp-reaper")


async def _open_tcp_from_header(first_chunk: bytes, expected_uuid: str):
    command, address, port, payload = await parse_vless_header(
        first_chunk, expected_uuid=expected_uuid
    )
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(address, port), timeout=TCP_CONNECT_TIMEOUT
    )
    _tune_socket(writer)
    if payload:
        writer.write(payload)
        await writer.drain()
    return reader, writer, address, port


async def _open_tcp_for_session(session_id: str, session: dict, header_and_payload: bytes) -> None:
    reader, writer, address, port = await _open_tcp_from_header(
        header_and_payload, expected_uuid=session["uuid"]
    )
    if session["closed"]:
        await _safe_close_writer(writer)
        raise HTTPException(status_code=410, detail="session closed")

    session["writer"] = writer
    session["tcp_open"] = True
    session["header_buffer"].clear()
    connection = connections.get(session["conn_id"])
    if connection is not None:
        connection["dest"] = f"{address}:{port}"
    session["downlink_task"] = asyncio.create_task(
        _pump_tcp_to_queue(session_id, session["uuid"], reader, session["down_q"]),
        name=f"super-jinx-xhttp-down-{session_id[:8]}",
    )
    logger.info("XHTTP TCP opened id=%s destination=%s:%d", session_id[:8], address, port)
    asyncio.create_task(save_state())


def _chargeable_uplink_bytes(session: dict, chunk: bytes, *, in_order: bool = True) -> int:
    """Real payload bytes in an uplink chunk, excluding the VLESS header."""
    if session.get("writer") is not None or not in_order:
        return len(chunk)
    buffered = bytes(session.get("header_buffer") or b"")
    try:
        _command, _address, _port, payload = parse_vless_header_bytes(
            buffered + chunk, expected_uuid=session["uuid"]
        )
    except (IncompleteVlessHeader, ValueError):
        # Header not complete/valid yet; the write path validates it and
        # no quota is consumed by protocol header bytes.
        return 0
    header_length = len(buffered) + len(chunk) - len(payload)
    header_in_chunk = max(0, header_length - len(buffered))
    return max(0, len(chunk) - header_in_chunk)


async def _charge_uplink(session: dict, chunk: bytes, *, in_order: bool = True) -> None:
    if not chunk:
        return
    chargeable = _chargeable_uplink_bytes(session, chunk, in_order=in_order)
    if chargeable and not await check_and_use(session["uuid"], chargeable, "upload"):
        raise HTTPException(status_code=403, detail="quota exceeded or link disabled")
    await throttle(session["uuid"], chargeable)
    stats["total_requests"] = int(stats.get("total_requests", 0) or 0) + 1
    connection = connections.get(session["conn_id"])
    if connection is not None:
        connection["bytes"] = int(connection.get("bytes", 0) or 0) + chargeable


async def _write_uplink_unlocked(session_id: str, session: dict, chunk: bytes) -> None:
    """Incrementally parse the first VLESS header, then forward TCP payload.

    The caller must hold ``session["write_lock"]``.
    """
    if not chunk:
        return
    if session["closed"]:
        raise HTTPException(status_code=410, detail="session closed")
    session["last_seen"] = time.monotonic()

    if session["writer"] is None:
        buffer = session["header_buffer"]
        if len(buffer) + len(chunk) > MAX_HEADER_BUFFER + MAX_PACKET_BYTES:
            raise HTTPException(status_code=413, detail="initial VLESS data is too large")
        buffer.extend(chunk)
        try:
            await parse_vless_header(bytes(buffer), expected_uuid=session["uuid"])
        except IncompleteVlessHeader:
            if len(buffer) > MAX_HEADER_BUFFER:
                raise HTTPException(status_code=400, detail="VLESS header is too large")
            return
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        await _open_tcp_for_session(session_id, session, bytes(buffer))
        return

    writer = session["writer"]
    writer.write(chunk)
    if writer.transport.get_write_buffer_size() >= WRITE_HIGH_WATER:
        await writer.drain()


async def _write_uplink(session_id: str, session: dict, chunk: bytes) -> None:
    async with session["write_lock"]:
        await _write_uplink_unlocked(session_id, session, chunk)


async def _pump_tcp_to_queue(
    session_id: str,
    uuid: str,
    reader: asyncio.StreamReader,
    down_queue: asyncio.Queue,
) -> None:
    first_frame = True
    try:
        while True:
            data = await reader.read(XHTTP_BUF)
            if not data:
                break
            if not await check_and_use(uuid, len(data), "download"):
                logger.info("XHTTP downlink stopped: quota/config state changed id=%s", session_id[:8])
                break
            await throttle(uuid, len(data))

            async with XHTTP_LOCK:
                session = xhttp_sessions.get(session_id)
            if session is None or session["closed"]:
                break
            connection = connections.get(session["conn_id"])
            if connection is not None:
                connection["bytes"] = int(connection.get("bytes", 0) or 0) + len(data)
            session["last_seen"] = time.monotonic()

            payload = (b"\x00\x00" + data) if first_frame else data
            first_frame = False
            await asyncio.wait_for(down_queue.put(payload), timeout=SESSION_IDLE_TIMEOUT)
    except asyncio.CancelledError:
        raise
    except asyncio.TimeoutError:
        logger.info("XHTTP downlink queue stalled id=%s", session_id[:8])
    except (OSError, ConnectionError, RuntimeError) as exc:
        _record_error(exc, "XHTTP downlink")
    finally:
        await _teardown(session_id, reason="TCP downlink ended")


async def _downstream_iter(session: dict) -> AsyncIterator[bytes]:
    try:
        while True:
            try:
                item = await asyncio.wait_for(session["down_q"].get(), timeout=SESSION_IDLE_TIMEOUT)
            except asyncio.TimeoutError:
                break
            if item is None:
                break
            session["last_seen"] = time.monotonic()
            yield item
    finally:
        # Disconnecting the consumer must close its TCP connection and free quota state.
        await _teardown(session["session_id"], reason="downlink client disconnected")


@router.get("/xhttp-siz10/{mode}/{uuid}/{session_id}")
async def xhttp_downlink(mode: str, uuid: str, session_id: str, request: Request):
    ensure_reaper()
    if mode not in {"packet-up", "stream-up"}:
        raise HTTPException(status_code=404, detail="unknown XHTTP mode")
    await _check_link(uuid)
    session = await _get_or_create_session(
        uuid, mode, session_id, _req_client_ip(request), _req_ua(request)
    )
    headers = _resp_headers(request.query_params.get("fp", DEFAULT_FINGERPRINT))
    return StreamingResponse(
        _downstream_iter(session),
        headers=headers,
        media_type=headers["content-type"],
    )


@router.post("/xhttp-siz10/packet-up/{uuid}/{session_id}/{seq}")
async def packet_up_upload(uuid: str, session_id: str, seq: int, request: Request):
    ensure_reaper()
    if seq < 0:
        raise HTTPException(status_code=400, detail="sequence must not be negative")
    session = await _get_or_create_session(
        uuid, "packet-up", session_id, _req_client_ip(request), _req_ua(request)
    )
    body = await request.body()
    if not body:
        session["last_seen"] = time.monotonic()
        return {"ok": True, "empty": True}
    if len(body) > MAX_PACKET_BYTES:
        raise HTTPException(status_code=413, detail="packet is too large")

    async with session["write_lock"]:
        if session["closed"]:
            raise HTTPException(status_code=410, detail="session closed")
        if seq < session["next_seq"] or seq in session["seq_buffer"]:
            # Duplicate/retried packet: acknowledge without charging twice.
            return {"ok": True, "duplicate": True}
        if seq > session["next_seq"] + MAX_SEQUENCE_AHEAD:
            raise HTTPException(status_code=409, detail="sequence gap is too large")

        buffered_bytes = session["seq_buffer_bytes"] + len(body)
        if buffered_bytes > MAX_SEQUENCE_BUFFER_BYTES:
            raise HTTPException(status_code=413, detail="out-of-order packet buffer is full")

        await _charge_uplink(session, body, in_order=(seq == session["next_seq"]))
        session["last_seen"] = time.monotonic()

        if seq > session["next_seq"]:
            session["seq_buffer"][seq] = body
            session["seq_buffer_bytes"] = buffered_bytes
            return {"ok": True, "buffered": True}

        # Consume this in-order packet and any now-contiguous buffered packets.
        current_seq = seq
        current_body = body
        try:
            while current_body is not None:
                await _write_uplink_unlocked(session_id, session, current_body)
                session["next_seq"] = current_seq + 1
                current_seq = session["next_seq"]
                current_body = session["seq_buffer"].pop(current_seq, None)
                if current_body is not None:
                    session["seq_buffer_bytes"] -= len(current_body)
                    # Buffered packets were charged when accepted; do not charge again.
        except HTTPException:
            await _teardown(session_id, reason="packet uplink rejected")
            raise
        except Exception as exc:
            _record_error(exc, "XHTTP packet uplink")
            await _teardown(session_id, reason="packet uplink error")
            raise HTTPException(status_code=502, detail="packet write failed") from exc

    return {"ok": True, "next_seq": session["next_seq"]}


@router.post("/xhttp-siz10/stream-up/{uuid}/{session_id}")
async def stream_up_upload(uuid: str, session_id: str, request: Request):
    ensure_reaper()
    session = await _get_or_create_session(
        uuid, "stream-up", session_id, _req_client_ip(request), _req_ua(request)
    )
    try:
        async for chunk in request.stream():
            if not chunk:
                continue
            if len(chunk) > MAX_PACKET_BYTES:
                raise HTTPException(status_code=413, detail="stream chunk is too large")
            await _charge_uplink(session, chunk)
            await _write_uplink(session_id, session, chunk)

        if session["writer"] is None:
            raise HTTPException(status_code=400, detail="incomplete VLESS header")
        session["last_seen"] = time.monotonic()
        return {"ok": True}
    except HTTPException:
        await _teardown(session_id, reason="stream uplink rejected")
        raise
    except asyncio.CancelledError:
        await _teardown(session_id, reason="stream uplink cancelled")
        raise
    except Exception as exc:
        _record_error(exc, "XHTTP stream uplink")
        await _teardown(session_id, reason="stream uplink error")
        raise HTTPException(status_code=502, detail="stream write failed") from exc


__all__ = [
    "router",
    "xhttp_sessions",
    "ensure_reaper",
    "packet_up_upload",
    "stream_up_upload",
    "xhttp_downlink",
]

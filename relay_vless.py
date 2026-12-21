"""VLESS-over-WebSocket relay implementation.

The public ``websocket_tunnel`` and ``parse_vless_header`` symbols are imported
by ``main.py`` and ``xhttp_siz10.py``.  Their call signatures remain compatible,
while parsing, accounting, cancellation and socket cleanup are made strict.
"""

from __future__ import annotations

import asyncio
import ipaddress
import secrets
import socket
import uuid as uuidlib
from datetime import datetime
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from main import (
    LINKS,
    LINKS_LOCK,
    SUBS,
    SUBS_LOCK,
    connections,
    detect_device as _device_from_ua,
    error_logs,
    hourly_traffic,
    is_ip_allowed,
    is_link_allowed,
    log_activity,
    logger,
    normalize_link_usage,
    now_ir,
    resolve_client_ip,
    save_state,
    stats,
)
from speed_limit import throttle

RELAY_BUF = 256 * 1024
HEADER_MAX_BYTES = 1024
TCP_CONNECT_TIMEOUT = 10.0
FIRST_MESSAGE_TIMEOUT = 15.0
USAGE_SAVE_DELAY = 12.0

_active_ws: dict[str, WebSocket] = {}
_usage_save_task: asyncio.Task | None = None


class IncompleteVlessHeader(ValueError):
    """Raised when more bytes are needed to finish a VLESS request header."""


def _normalise_uuid(value: str | bytes) -> bytes:
    try:
        if isinstance(value, bytes):
            return value if len(value) == 16 else uuidlib.UUID(value.decode("ascii")).bytes
        return uuidlib.UUID(str(value).strip()).bytes
    except (ValueError, AttributeError, UnicodeDecodeError) as exc:
        raise ValueError("invalid VLESS UUID") from exc


def parse_vless_header_bytes(
    chunk: bytes,
    expected_uuid: str | bytes | None = None,
) -> tuple[int, str, int, bytes]:
    """Parse and validate a VLESS request header.

    Supported command: TCP CONNECT (0x01), matching this project's TCP relay.
    Supported address types: IPv4, domain and IPv6.  The expected UUID is
    checked against the UUID embedded in the protocol header when supplied.
    """
    if not isinstance(chunk, (bytes, bytearray, memoryview)):
        raise TypeError("VLESS data must be bytes")
    data = bytes(chunk)
    if len(data) < 18:
        raise IncompleteVlessHeader("VLESS header is incomplete")
    if data[0] != 0:
        raise ValueError("unsupported VLESS version")

    client_uuid = data[1:17]
    if expected_uuid is not None and client_uuid != _normalise_uuid(expected_uuid):
        raise ValueError("VLESS UUID does not match the requested configuration")

    pos = 17
    addons_length = data[pos]
    pos += 1
    if addons_length > HEADER_MAX_BYTES:
        raise ValueError("VLESS addons are too large")
    if len(data) < pos + addons_length + 4:
        raise IncompleteVlessHeader("VLESS header is incomplete")
    pos += addons_length

    command = data[pos]
    pos += 1
    if command != 0x01:
        raise ValueError("only VLESS TCP CONNECT is supported")

    port = int.from_bytes(data[pos:pos + 2], "big")
    pos += 2
    if not 1 <= port <= 65535:
        raise ValueError("invalid destination port")
    if pos >= len(data):
        raise IncompleteVlessHeader("VLESS address type is missing")

    address_type = data[pos]
    pos += 1
    if address_type == 0x01:  # IPv4
        needed = 4
        if len(data) < pos + needed:
            raise IncompleteVlessHeader("IPv4 address is incomplete")
        address = str(ipaddress.IPv4Address(data[pos:pos + needed]))
        pos += needed
    elif address_type == 0x02:  # Domain name
        if pos >= len(data):
            raise IncompleteVlessHeader("Domain length is missing")
        length = data[pos]
        pos += 1
        if length == 0:
            raise ValueError("empty destination domain")
        if len(data) < pos + length:
            raise IncompleteVlessHeader("Domain name is incomplete")
        try:
            address = data[pos:pos + length].decode("idna").rstrip(".").lower()
        except UnicodeError as exc:
            raise ValueError("invalid destination domain") from exc
        if len(address) > 253 or not address or any(not label or len(label) > 63 for label in address.split(".")):
            raise ValueError("invalid destination domain")
        pos += length
    elif address_type == 0x03:  # IPv6
        needed = 16
        if len(data) < pos + needed:
            raise IncompleteVlessHeader("IPv6 address is incomplete")
        address = str(ipaddress.IPv6Address(data[pos:pos + needed]))
        pos += needed
    else:
        raise ValueError(f"unsupported VLESS address type: {address_type}")

    return command, address, port, data[pos:]


async def parse_vless_header(
    chunk: bytes,
    expected_uuid: str | bytes | None = None,
) -> tuple[int, str, int, bytes]:
    """Async compatibility wrapper around the strict VLESS header parser."""
    return parse_vless_header_bytes(chunk, expected_uuid=expected_uuid)


async def _persist_usage_later() -> None:
    global _usage_save_task
    try:
        await asyncio.sleep(USAGE_SAVE_DELAY)
        await save_state()
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # persistence must not crash a relay task
        logger.warning("Usage persistence failed: %s", type(exc).__name__)
    finally:
        _usage_save_task = None


def _schedule_usage_persist() -> None:
    global _usage_save_task
    if _usage_save_task is None or _usage_save_task.done():
        try:
            _usage_save_task = asyncio.create_task(_persist_usage_later())
        except RuntimeError:
            _usage_save_task = None


def _ws_client_ip(ws: WebSocket) -> str:
    return resolve_client_ip(ws)


async def check_and_use(uid: str, n: int, direction: str = "upload") -> bool:
    """Atomically validate a link and charge exact quota bytes.

    Quota is the larger direction only (see ``quota_used_bytes``): a 1 GB
    download consumes exactly 1 GB of quota, without the accompanying
    upload requests adding roughly another 50 MB.  Real upload/download
    counters still record every relayed byte for statistics.
    """
    amount = int(n)
    if amount < 0 or direction not in {"upload", "download"}:
        return False
    if amount == 0:
        return True

    async with LINKS_LOCK:
        link = LINKS.get(uid)
        if not is_link_allowed(link):
            return False

        # Migrate any legacy combined counter before measuring the delta.
        old_quota = normalize_link_usage(link)
        upload = int(link.get("upload_bytes") or 0)
        download = int(link.get("download_bytes") or 0)
        if direction == "upload":
            upload += amount
        else:
            download += amount
        new_quota = max(upload, download)
        quota_delta = new_quota - old_quota

        link_limit = max(0, int(link.get("limit_bytes", 0) or 0))
        if link_limit and new_quota > link_limit:
            return False

        sub_id = link.get("sub_id")
        if sub_id:
            async with SUBS_LOCK:
                sub = SUBS.get(sub_id)
                if sub is None:
                    return False
                sub_limit = max(0, int(sub.get("total_limit_bytes", 0) or 0))
                sub_used = max(0, int(sub.get("total_used_bytes", 0) or 0))
                if sub_limit and sub_used + quota_delta > sub_limit:
                    return False
                sub["total_used_bytes"] = sub_used + quota_delta

        link["upload_bytes"] = upload
        link["download_bytes"] = download
        link["used_bytes"] = new_quota
        stats[f"{direction}_bytes"] = int(stats.get(f"{direction}_bytes", 0) or 0) + amount
        stats["total_bytes"] = int(stats.get("total_bytes", 0) or 0) + amount
        hourly_traffic[now_ir().strftime("%H:00")] += quota_delta

    _schedule_usage_persist()
    return True


def _add_connection_bytes(conn_id: str, amount: int) -> None:
    connection = connections.get(conn_id)
    if connection is not None:
        connection["bytes"] = int(connection.get("bytes", 0) or 0) + amount


def _record_error(message: str) -> None:
    stats["total_errors"] = int(stats.get("total_errors", 0) or 0) + 1
    error_logs.append({"error": message[:500], "time": datetime.now().isoformat()})


async def relay_ws_to_tcp(
    ws: WebSocket,
    writer: asyncio.StreamWriter,
    conn_id: str,
    uid: str,
) -> None:
    """Copy client frames to the TCP destination with quota and rate control."""
    try:
        while True:
            message = await ws.receive()
            if message.get("type") == "websocket.disconnect":
                return
            payload = message.get("bytes")
            if payload is None:
                payload = (message.get("text") or "").encode("utf-8")
            if not payload:
                continue
            if not await check_and_use(uid, len(payload), "upload"):
                try:
                    await ws.close(code=1008, reason="quota or configuration disabled")
                except Exception:
                    pass
                return
            await throttle(uid, len(payload))
            writer.write(payload)
            _add_connection_bytes(conn_id, len(payload))
            stats["total_requests"] = int(stats.get("total_requests", 0) or 0) + 1
            if writer.transport.get_write_buffer_size() >= RELAY_BUF:
                await writer.drain()
    except WebSocketDisconnect:
        return
    except asyncio.CancelledError:
        raise
    except (ConnectionError, OSError, RuntimeError) as exc:
        logger.debug("WS uplink ended [%s]: %s", conn_id, type(exc).__name__)
    finally:
        try:
            if not writer.is_closing() and writer.can_write_eof():
                writer.write_eof()
                await writer.drain()
        except (OSError, RuntimeError, ConnectionError):
            pass


async def relay_tcp_to_ws(
    ws: WebSocket,
    reader: asyncio.StreamReader,
    conn_id: str,
    uid: str,
) -> None:
    """Copy TCP response data back to the VLESS WebSocket client."""
    first_frame = True
    try:
        while True:
            data = await reader.read(RELAY_BUF)
            if not data:
                return
            if not await check_and_use(uid, len(data), "download"):
                try:
                    await ws.close(code=1008, reason="quota or configuration disabled")
                except Exception:
                    pass
                return
            await throttle(uid, len(data))
            _add_connection_bytes(conn_id, len(data))
            frame = (b"\x00\x00" + data) if first_frame else data
            first_frame = False
            await ws.send_bytes(frame)
    except WebSocketDisconnect:
        return
    except asyncio.CancelledError:
        raise
    except (ConnectionError, OSError, RuntimeError) as exc:
        logger.debug("WS downlink ended [%s]: %s", conn_id, type(exc).__name__)


async def _cancel_task(task: asyncio.Task | None) -> None:
    if task is None or task.done():
        return
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    except Exception:
        pass


async def websocket_tunnel(ws: WebSocket, uuid: str) -> None:
    """Authenticate a VLESS config, open its TCP destination and bridge both sides."""
    await ws.accept()
    async with LINKS_LOCK:
        link = LINKS.get(uuid)
    if not is_link_allowed(link):
        await ws.close(code=1008, reason="not authorized")
        return

    client_ip = _ws_client_ip(ws)
    if not is_ip_allowed(link, uuid, client_ip):
        log_activity(
            "connection",
            f"اتصال {client_ip} به کانفیگ «{link.get('label', '?')}» رد شد (محدودیت آی‌پی)",
            "warn",
        )
        await ws.close(code=1008, reason="IP limit reached")
        return

    user_agent = ws.headers.get("user-agent", "")[:300]
    conn_id = secrets.token_urlsafe(9)
    _active_ws[conn_id] = ws
    connections[conn_id] = {
        "uuid": uuid,
        "ip": client_ip,
        "transport": "vless-ws",
        "connected_at": datetime.now().isoformat(),
        "bytes": 0,
        "user_agent": user_agent,
    }
    device = _device_from_ua(user_agent)
    logger.info("WS connected id=%s config=%s ip=%s", conn_id, uuid[:8], client_ip)
    log_activity(
        "connection",
        f"اتصال جدید از {client_ip} (کانفیگ {link.get('label', '?')}) — {device}",
        "info",
        meta={"ip": client_ip, "config": link.get("label", "?"), "device": device, "user_agent": user_agent},
    )

    reader: asyncio.StreamReader | None = None
    writer: asyncio.StreamWriter | None = None
    uplink_task: asyncio.Task | None = None
    downlink_task: asyncio.Task | None = None
    try:
        first_message = await asyncio.wait_for(ws.receive(), timeout=FIRST_MESSAGE_TIMEOUT)
        if first_message.get("type") == "websocket.disconnect":
            return
        first_chunk = first_message.get("bytes")
        if first_chunk is None:
            first_chunk = (first_message.get("text") or "").encode("utf-8")
        if not first_chunk:
            raise ValueError("empty VLESS request")

        _command, address, port, initial_payload = await parse_vless_header(
            first_chunk, expected_uuid=uuid
        )
        # Charge only the real payload; the VLESS header itself is not
        # user traffic and must not consume quota.
        if not await check_and_use(uuid, len(initial_payload), "upload"):
            await ws.close(code=1008, reason="quota exceeded or link disabled")
            return
        await throttle(uuid, len(initial_payload))
        _add_connection_bytes(conn_id, len(initial_payload))
        stats["total_requests"] = int(stats.get("total_requests", 0) or 0) + 1
        connections[conn_id]["dest"] = f"{address}:{port}"

        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(address, port), timeout=TCP_CONNECT_TIMEOUT
        )
        sock = writer.get_extra_info("socket")
        if sock is not None:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        if initial_payload:
            writer.write(initial_payload)
            await writer.drain()

        uplink_task = asyncio.create_task(relay_ws_to_tcp(ws, writer, conn_id, uuid))
        downlink_task = asyncio.create_task(relay_tcp_to_ws(ws, reader, conn_id, uuid))
        done, pending = await asyncio.wait(
            {uplink_task, downlink_task}, return_when=asyncio.FIRST_COMPLETED
        )
        for task in pending:
            await _cancel_task(task)
        for task in done:
            try:
                task.result()
            except asyncio.CancelledError:
                pass
            except Exception as exc:
                logger.debug("Relay task ended id=%s: %s", conn_id, type(exc).__name__)

    except WebSocketDisconnect:
        pass
    except asyncio.TimeoutError:
        _record_error("VLESS connection timed out")
        logger.warning("WS timeout id=%s", conn_id)
        try:
            await ws.close(code=1011, reason="connection timeout")
        except Exception:
            pass
    except (ValueError, OSError, ConnectionError) as exc:
        _record_error(f"VLESS connection error: {type(exc).__name__}")
        logger.warning("WS rejected/failed id=%s: %s", conn_id, type(exc).__name__)
        try:
            await ws.close(code=1002 if isinstance(exc, ValueError) else 1011, reason="connection failed")
        except Exception:
            pass
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        _record_error(f"VLESS internal error: {type(exc).__name__}")
        logger.exception("Unexpected VLESS relay error id=%s", conn_id)
    finally:
        await _cancel_task(uplink_task)
        await _cancel_task(downlink_task)
        if writer is not None:
            try:
                writer.close()
                await writer.wait_closed()
            except (OSError, RuntimeError, ConnectionError):
                pass
        _active_ws.pop(conn_id, None)
        connections.pop(conn_id, None)
        _schedule_usage_persist()
        try:
            await ws.close(code=1000, reason="relay closed")
        except Exception:
            pass
        logger.info("WS disconnected id=%s active=%d", conn_id, len(connections))


__all__ = [
    "IncompleteVlessHeader",
    "parse_vless_header",
    "parse_vless_header_bytes",
    "check_and_use",
    "websocket_tunnel",
]

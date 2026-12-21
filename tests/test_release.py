"""Regression and protocol tests for سـوپـر جـینکـس ᵛ¹‧⁰."""

from __future__ import annotations

import asyncio
import ipaddress
import os
import tempfile
import unittest
from pathlib import Path

from starlette.requests import Request

_TEST_DATA = tempfile.TemporaryDirectory(prefix="super-jinx-test-")
os.environ.setdefault("DATA_DIR", _TEST_DATA.name)
os.environ.setdefault("ADMIN_USERNAME", "Admin")
os.environ.setdefault("ADMIN_PASSWORD", "Admin")
os.environ.setdefault("SECRET_KEY", "super-jinx-test-secret-not-for-production")

import main  # noqa: E402
from pages import DASHBOARD_HTML, LOGIN_HTML, get_public_page_html  # noqa: E402
from relay_vless import (  # noqa: E402
    IncompleteVlessHeader,
    check_and_use,
    parse_vless_header,
)
from speed_limit import _Bucket  # noqa: E402
from xhttp_siz10 import (  # noqa: E402
    _chargeable_uplink_bytes,
    _get_or_create_session,
    _teardown,
    _write_uplink,
    packet_up_upload,
    xhttp_sessions,
    router as xhttp_router,
)


TEST_UUID = "00112233-4455-6677-8899-aabbccddeeff"
TEST_UUID_BYTES = bytes.fromhex(TEST_UUID.replace("-", ""))


def vless_header(address_type: int, address: bytes, port: int = 443, payload: bytes = b"") -> bytes:
    if address_type == 2:
        address = bytes([len(address)]) + address
    return (
        b"\x00" + TEST_UUID_BYTES + b"\x00" + b"\x01"
        + port.to_bytes(2, "big") + bytes([address_type]) + address + payload
    )


class SuperJinXReleaseTests(unittest.TestCase):
    def test_display_version_is_exact_requested_glyph(self):
        self.assertEqual(main.APP_VERSION, "ᵛ¹‧⁰")
        self.assertIn("ᵛ¹‧⁰", main.app.title)
        self.assertNotIn("ᵛ²‧⁰", DASHBOARD_HTML)

    def test_password_hash_round_trip(self):
        encoded = main.hash_password("Correct-Horse-Battery-42")
        self.assertTrue(main.verify_password("Correct-Horse-Battery-42", encoded))
        self.assertFalse(main.verify_password("incorrect", encoded))

    def test_provider_announcement(self):
        self.assertEqual(
            main.ANNOUNCEMENT_TEXT,
            "تلگرام https://t.me/Super_Jinx",
        )

    def test_super_jinx_names_and_config_name(self):
        self.assertEqual(main.APP_NAME, "سـوپـر جـینکـس")
        self.assertEqual(main.client_config_name(), "جینکس | 𝐒𝐮𝐩𝐞𝐫 𝐉𝐢𝐧𝐗")
        headers = main._subscription_headers(main.client_config_name())
        self.assertEqual(headers["support-url"], "https://t.me/Jinx_ad")
        for html in (LOGIN_HTML, DASHBOARD_HTML):
            self.assertIn("سـوپـر جـینکـس", html)
            # Signature belongs only in the GitHub README, not the panel.
            self.assertNotIn("متعلق به سـوپـر جـینکـس", html)
            self.assertIn("/jinx-logo.jpg", html)
            self.assertNotIn("FineVPN", html)
        self.assertIn(
            "متعلق به سـوپـر جـینکـس",
            Path(__file__).resolve().parents[1].joinpath("README.md").read_text(),
        )

    def test_quick_group_creates_ten_profiles(self):
        self.assertEqual(len(main.QUICK_PROFILES), 10)
        self.assertEqual(len(set(main.QUICK_PROFILES)), 10)
        self.assertIn("۱۰ پروفایل", DASHBOARD_HTML)

    def test_login_has_password_visibility_control(self):
        self.assertIn("toggleLoginPassword()", LOGIN_HTML)
        self.assertIn('id="login-pass-eye"', LOGIN_HTML)

    def test_about_panel_is_removed(self):
        self.assertNotIn('data-pg="appearance"', DASHBOARD_HTML)
        self.assertNotIn('id="pg-appearance"', DASHBOARD_HTML)

    def test_live_stats_endpoint_is_registered(self):
        paths = {route.path for route in main.app.routes}
        self.assertIn("/api/live", paths)
        self.assertIn("/stats", paths)

    def test_dashboard_uses_sse_and_polling_fallback(self):
        self.assertIn("new EventSource('/api/live')", DASHBOARD_HTML)
        self.assertIn("liveStatsFallback=setInterval", DASHBOARD_HTML)

    def test_dashboard_palette_lock_is_red_black_white(self):
        self.assertIn("global palette lock: red, black and white", DASHBOARD_HTML)
        self.assertIn("--accent:#e50924", DASHBOARD_HTML)
        self.assertIn("--bg:#080809", DASHBOARD_HTML)

    def test_public_subscription_palette_is_valid_and_red_black_white(self):
        html = get_public_page_html(TEST_UUID)
        self.assertIn("Final public-subscription palette lock", html)
        self.assertIn("--accent:#e50924", html)
        self.assertNotIn("{{{{", html)
        self.assertIn("t.me/Super_Jinx", html)
        # Support on the subscription page is @Jinx_ad; cooperation stays,
        # the signature does not appear there.
        self.assertIn("https://t.me/Jinx_ad", html)
        self.assertIn("پشتیبانی · @Jinx_ad", html)
        self.assertIn("هـمـکاری سـوپـر جـینکـس با مـحـمـدصـادق افغان", html)
        self.assertNotIn("متعلق به سـوپـر جـینکـس", html)
        # One button opens the compatible-apps download page with real
        # app logos for Android, iPhone and Windows.
        self.assertIn("openAppsPage()", html)
        self.assertIn('id="apps-page"', html)
        self.assertIn("mzstatic.com", html)
        self.assertIn("V2BoxIcon", html)
        for platform in ("اندروید", "آیفون", "ویندوز"):
            self.assertIn(platform, html)
        # Download button is very small, between refresh and the ms chip;
        # app logos are tiny (28px hard cap), never full-width.
        self.assertLess(html.index('id="refresh-sub-btn"'), html.index("apps-open-btn\" onclick"))
        self.assertLess(html.index("apps-open-btn\" onclick"), html.index('id="public-rtt"'))
        self.assertIn("height:28px!important", html)
        self.assertIn("width:28px!important;height:28px!important;max-width:28px!important", html)
        self.assertIn('width="28" height="28"', html)


class ExistingDataBootstrapTests(unittest.IsolatedAsyncioTestCase):
    async def _load_with_state(self, state):
        import json
        old_auth = dict(main.AUTH)
        old_links, old_subs, old_cats = dict(main.LINKS), dict(main.SUBS), dict(main.CATEGORIES)
        main.DATA_FILE.write_text(json.dumps(state), encoding="utf-8")
        try:
            await main.load_state()
            return dict(main.AUTH)
        finally:
            main.AUTH.update(old_auth)
            main.LINKS.clear(); main.LINKS.update(old_links)
            main.SUBS.clear(); main.SUBS.update(old_subs)
            main.CATEGORIES.clear(); main.CATEGORIES.update(old_cats)

    async def test_existing_default_admin_password_restored(self):
        auth = await self._load_with_state({
            "links": {}, "subs": {}, "categories": {},
            "username": "Admin",
            "password_hash": main.hash_password("some-old-unknown-password"),
        })
        self.assertEqual(auth["username"], "Admin")
        self.assertTrue(main.verify_password("Admin", auth["password_hash"]))
        # persisted, so next boot keeps working
        import json
        saved = json.loads(main.DATA_FILE.read_text(encoding="utf-8"))
        self.assertTrue(main.verify_password("Admin", saved["password_hash"]))

    async def test_renamed_owner_untouched(self):
        old_hash = main.hash_password("owner-chosen-password")
        auth = await self._load_with_state({
            "links": {}, "subs": {}, "categories": {},
            "username": "sadiq-owner", "password_hash": old_hash,
        })
        self.assertEqual(auth["username"], "sadiq-owner")
        self.assertEqual(auth["password_hash"], old_hash)


class VlessProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_parse_ipv4_domain_and_ipv6(self):
        ipv4_header = vless_header(1, ipaddress.IPv4Address("203.0.113.9").packed, payload=b"abc")
        command, address, port, payload = await parse_vless_header(ipv4_header, TEST_UUID)
        self.assertEqual((command, address, port, payload), (1, "203.0.113.9", 443, b"abc"))

        domain_header = vless_header(2, b"example.com", 8443)
        _, address, port, _ = await parse_vless_header(domain_header, TEST_UUID)
        self.assertEqual((address, port), ("example.com", 8443))

        ipv6_header = vless_header(3, ipaddress.IPv6Address("2001:db8::1").packed, 443)
        _, address, _, _ = await parse_vless_header(ipv6_header, TEST_UUID)
        self.assertEqual(address, "2001:db8::1")

    async def test_rejects_wrong_uuid_and_non_tcp_command(self):
        header = vless_header(1, ipaddress.IPv4Address("203.0.113.9").packed)
        with self.assertRaisesRegex(ValueError, "UUID"):
            await parse_vless_header(header, "11111111-1111-1111-1111-111111111111")

        udp_header = header[:18] + b"\x02" + header[19:]
        with self.assertRaisesRegex(ValueError, "TCP"):
            await parse_vless_header(udp_header, TEST_UUID)

    async def test_reports_incomplete_header_without_index_error(self):
        with self.assertRaises(IncompleteVlessHeader):
            await parse_vless_header(b"\x00" + TEST_UUID_BYTES[:5])

    async def test_quota_is_not_allowed_to_overshoot(self):
        main.LINKS[TEST_UUID] = {
            "label": "quota test", "active": True, "used_bytes": 90,
            "upload_bytes": 0, "download_bytes": 90, "limit_bytes": 100,
            "expires_at": None, "ip_limit": 0, "speed_limit_bytes": 0,
        }
        try:
            self.assertFalse(await check_and_use(TEST_UUID, 11, "download"))
            self.assertEqual(main.LINKS[TEST_UUID]["used_bytes"], 90)
            self.assertTrue(await check_and_use(TEST_UUID, 10, "download"))
            self.assertEqual(main.LINKS[TEST_UUID]["used_bytes"], 100)
            self.assertFalse(await check_and_use(TEST_UUID, 1, "download"))
        finally:
            main.LINKS.pop(TEST_UUID, None)

    async def test_usage_is_exact_not_upload_plus_download(self):
        # 1 MB downloaded + ~50 KB of accompanying upload must consume
        # exactly 1 MB of quota, not 1 MB + 50 KB (and not +50 MB per GB).
        one_mb = 1024 * 1024
        sub_id = "exact-usage-group"
        main.LINKS[TEST_UUID] = {
            "label": "exact usage", "active": True, "used_bytes": 0,
            "upload_bytes": 0, "download_bytes": 0, "limit_bytes": 0,
            "expires_at": None, "ip_limit": 0, "speed_limit_bytes": 0,
            "sub_id": sub_id,
        }
        main.SUBS[sub_id] = {
            "name": "exact", "link_ids": [TEST_UUID],
            "total_limit_bytes": 1024 ** 3, "total_used_bytes": 0,
        }
        try:
            self.assertTrue(await check_and_use(TEST_UUID, one_mb, "download"))
            self.assertTrue(await check_and_use(TEST_UUID, 50 * 1024, "upload"))
            link = main.LINKS[TEST_UUID]
            self.assertEqual(link["download_bytes"], one_mb)
            self.assertEqual(link["upload_bytes"], 50 * 1024)
            self.assertEqual(link["used_bytes"], one_mb)
            self.assertEqual(main.quota_used_bytes(link), one_mb)
            self.assertEqual(main.SUBS[sub_id]["total_used_bytes"], one_mb)
            # Subscription clients add upload+download; the reported pair
            # must sum to the exact quota usage too.
            reported_up, reported_down = main.subscription_usage_pair([link])
            self.assertEqual(reported_up + reported_down, one_mb)
            # Uploading past the download only charges the excess.
            self.assertTrue(await check_and_use(TEST_UUID, one_mb, "upload"))
            self.assertEqual(main.LINKS[TEST_UUID]["used_bytes"], one_mb + 50 * 1024)
            self.assertEqual(
                main.SUBS[sub_id]["total_used_bytes"], one_mb + 50 * 1024
            )
        finally:
            main.LINKS.pop(TEST_UUID, None)
            main.SUBS.pop(sub_id, None)

    def test_legacy_usage_migration_gives_back_double_count(self):
        one_gb = 1024 ** 3
        links = {TEST_UUID: {
            "used_bytes": one_gb + 50 * 1024 * 1024,
            "upload_bytes": 50 * 1024 * 1024,
            "download_bytes": one_gb,
            "sub_id": "legacy-group",
        }}
        subs = {"legacy-group": {
            "link_ids": [TEST_UUID],
            "total_used_bytes": one_gb + 50 * 1024 * 1024,
        }}
        main.normalize_usage_state(links, subs)
        self.assertEqual(links[TEST_UUID]["used_bytes"], one_gb)
        self.assertEqual(subs["legacy-group"]["total_used_bytes"], one_gb)

    def test_xhttp_charge_excludes_vless_header(self):
        payload = b"x" * 1000
        chunk = vless_header(2, b"example.com", 443, payload=payload)
        session = {
            "uuid": TEST_UUID, "writer": None,
            "header_buffer": bytearray(),
        }
        self.assertEqual(_chargeable_uplink_bytes(session, chunk), len(payload))


class SpeedLimitTests(unittest.IsolatedAsyncioTestCase):
    async def test_chunk_larger_than_bucket_capacity_completes(self):
        bucket = _Bucket(1024)
        await asyncio.wait_for(bucket.consume(16 * 1024 + 100), timeout=2.0)
        self.assertLessEqual(bucket.tokens, bucket.capacity)


class SuperJinXSingleSubscriptionTests(unittest.IsolatedAsyncioTestCase):
    async def test_single_link_has_public_subscription_panel(self):
        uid = main.generate_uuid()
        main.LINKS[uid] = {
            "label": "Single panel test",
            "active": True,
            "used_bytes": 0,
            "upload_bytes": 0,
            "download_bytes": 0,
            "limit_bytes": 1024,
            "expires_at": None,
            "created_at": "2026-11-25T12:00:00",
            "protocol": main.DEFAULT_PROTOCOL,
            "ip_limit": 0,
            "speed_limit_bytes": 0,
            "port": 443,
            "fingerprint": "chrome",
            "alpn": "http/1.1",
        }
        scope = {
            "type": "http", "http_version": "1.1", "method": "GET",
            "scheme": "http", "path": f"/api/public/sub/{uid}",
            "raw_path": f"/api/public/sub/{uid}".encode(), "query_string": b"",
            "headers": [(b"host", b"localhost")], "server": ("localhost", 80),
            "client": ("127.0.0.1", 12345),
        }
        try:
            response = await main.public_sub_data(uid, Request(scope))
            self.assertEqual(response["kind"], "single")
            self.assertEqual(response["name"], "Single panel test")
            self.assertEqual(len(response["links"]), 1)
            self.assertEqual(response["links"][0]["uuid"], uid)
            self.assertTrue(response["sub_url"].endswith(f"/sub/{uid}"))
        finally:
            main.LINKS.pop(uid, None)

    async def test_xhttp_routes_are_registered(self):
        paths = {route.path for route in xhttp_router.routes}
        self.assertIn("/xhttp-siz10/{mode}/{uuid}/{session_id}", paths)
        self.assertIn("/xhttp-siz10/packet-up/{uuid}/{session_id}/{seq}", paths)
        self.assertIn("/xhttp-siz10/stream-up/{uuid}/{session_id}", paths)


class XHTTPRelayTests(unittest.IsolatedAsyncioTestCase):
    async def test_stream_mode_accepts_split_vless_header(self):
        received = asyncio.Future()

        async def echo_server(reader, writer):
            try:
                data = await reader.read(64)
                if not received.done():
                    received.set_result(data)
                writer.write(b"reply:" + data)
                await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()

        server = await asyncio.start_server(echo_server, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        main.LINKS[TEST_UUID] = {
            "label": "XHTTP partial-header test", "active": True,
            "used_bytes": 0, "upload_bytes": 0, "download_bytes": 0,
            "limit_bytes": 1024 * 1024, "expires_at": None,
            "ip_limit": 0, "speed_limit_bytes": 0,
        }
        session_id = "xhttp-test-session"
        session = None
        try:
            session = await _get_or_create_session(
                TEST_UUID, "stream-up", session_id, "127.0.0.1", "unit-test"
            )
            packet = vless_header(
                1, ipaddress.IPv4Address("127.0.0.1").packed, port, payload=b"hello"
            )
            await _write_uplink(session_id, session, packet[:11])
            self.assertIsNone(session["writer"])
            self.assertEqual(bytes(session["header_buffer"]), packet[:11])
            await _write_uplink(session_id, session, packet[11:])
            self.assertIsNotNone(session["writer"])
            self.assertEqual(await asyncio.wait_for(received, 2.0), b"hello")
            downlink = await asyncio.wait_for(session["down_q"].get(), 2.0)
            self.assertEqual(downlink, b"\x00\x00reply:hello")
        finally:
            await _teardown(session_id, reason="test cleanup")
            main.LINKS.pop(TEST_UUID, None)
            server.close()
            await server.wait_closed()


    async def test_packet_mode_buffers_out_of_order_sequence(self):
        received = asyncio.Future()

        async def echo_server(reader, writer):
            try:
                data = await reader.readexactly(len(b"hello world"))
                if not received.done():
                    received.set_result(data)
                writer.write(b"reply:" + data)
                await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()

        async def make_request(body: bytes, path: str) -> Request:
            sent = False

            async def receive():
                nonlocal sent
                if sent:
                    return {"type": "http.request", "body": b"", "more_body": False}
                sent = True
                return {"type": "http.request", "body": body, "more_body": False}

            scope = {
                "type": "http", "http_version": "1.1", "method": "POST",
                "scheme": "http", "path": path, "raw_path": path.encode(),
                "query_string": b"", "headers": [(b"host", b"localhost")],
                "server": ("localhost", 80), "client": ("127.0.0.1", 12345),
            }
            return Request(scope, receive)

        server = await asyncio.start_server(echo_server, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        main.LINKS[TEST_UUID] = {
            "label": "XHTTP packet order test", "active": True,
            "used_bytes": 0, "upload_bytes": 0, "download_bytes": 0,
            "limit_bytes": 1024 * 1024, "expires_at": None,
            "ip_limit": 0, "speed_limit_bytes": 0,
        }
        session_id = "xhttp-packet-order"
        try:
            later = await make_request(b" world", f"/xhttp-siz10/packet-up/{TEST_UUID}/{session_id}/1")
            early = await make_request(
                vless_header(1, ipaddress.IPv4Address("127.0.0.1").packed, port, payload=b"hello"),
                f"/xhttp-siz10/packet-up/{TEST_UUID}/{session_id}/0",
            )
            self.assertTrue((await packet_up_upload(TEST_UUID, session_id, 1, later))["buffered"])
            result = await asyncio.wait_for(packet_up_upload(TEST_UUID, session_id, 0, early), 2.0)
            self.assertEqual(result["next_seq"], 2)
            self.assertEqual(await asyncio.wait_for(received, 2.0), b"hello world")
            session = xhttp_sessions.get(session_id)
            self.assertIsNotNone(session)
            response = await asyncio.wait_for(session["down_q"].get(), 2.0)
            self.assertEqual(response, b"\x00\x00reply:hello world")
        finally:
            from xhttp_siz10 import _teardown
            await _teardown(session_id, reason="test cleanup")
            main.LINKS.pop(TEST_UUID, None)
            server.close()
            await server.wait_closed()

class BlackTilesResponsiveGroupModalTests(unittest.TestCase):
    def test_no_blue_palette_and_modal_responsive(self):
        pages = DASHBOARD_HTML
        for blue in ("#050b19", "#07152b", "#0b2040", "rgba(56,189,248", "rgba(14,165,233"):
            self.assertNotIn(blue, pages)
        self.assertIn(".sr-tile:hover{border-color:rgba(229,9,36,.38)!important", pages)
        self.assertIn("width:min(520px,calc(100vw - 20px))", pages)
        self.assertIn("max-height:calc(100dvh - 20px)", pages)
        self.assertIn("@media(max-width:560px)", pages)
        self.assertIn("@media(min-width:1024px)", pages)
        self.assertIn("grid-template-columns:repeat(3,minmax(0,1fr))", pages)


class SettingsDarkerPremiumTests(unittest.TestCase):
    def test_settings_dark_clean_logo(self):
        pages = DASHBOARD_HTML
        self.assertIn("settings darker clean premium", pages)
        self.assertIn("#pg-settings .sec-hero-tile{background:linear-gradient(160deg,#111113,#070708)!important", pages)
        self.assertIn('class="set-brand"><img width="40" height="40" src="/jinx-logo.jpg"', pages)
        self.assertIn('sec-hero-ico"><img width="36" height="36" src="/jinx-logo.jpg"', pages)
        self.assertIn('sec-panel-ico"><img width="36" height="36" src="/jinx-logo.jpg"', pages)
        self.assertIn("settings fix: small logo, clear tidy", pages)
        self.assertIn("#pg-settings img{max-width:44px!important;max-height:44px!important", pages)
        self.assertIn(".main::before{display:none!important", pages)

class SecurityHardeningTests(unittest.TestCase):
    def test_security_and_anti_tamper(self):
        import pathlib
        main_src = pathlib.Path("main.py").read_text(encoding="utf-8")
        for needle in ("security_middleware", "sec-fetch-site", "Strict-Transport-Security",
                       "X-Frame-Options", "_session_key", "SESSION_IDLE_TTL",
                       "LOGIN_MAX_FAILURES = 5", "_integrity_digest", "X-Panel-Integrity"):
            self.assertIn(needle, main_src)
        self.assertIn("anti-tamper copy protection", LOGIN_HTML)
        self.assertIn("anti-tamper copy protection", DASHBOARD_HTML)

class ChicBlackTests(unittest.TestCase):
    def test_chic_black_persian_stronger_crypto_no_live_users(self):
        import pathlib
        main_src = pathlib.Path("main.py").read_text(encoding="utf-8")
        self.assertIn("chic black premium compact", DASHBOARD_HTML)
        self.assertIn("گروه بساز، حجم مشترک تعیین کن و ۱۰ پروفایل بساز</div>", DASHBOARD_HTML)
        self.assertNotIn(">Create a group, set shared quota", DASHBOARD_HTML)
        self.assertIn("مدیریت امن تونل", DASHBOARD_HTML)
        self.assertEqual(main.ANNOUNCEMENT_TEXT, "تلگرام https://t.me/Super_Jinx")
        self.assertNotIn('id="live-users"', DASHBOARD_HTML)
        self.assertNotIn("وضعیت زنده کاربران", DASHBOARD_HTML)
        self.assertNotIn('"live_users"', main_src)
        for needle in ("iterations = 600_000", "secrets.token_hex(32)",
                       "secrets.token_urlsafe(48)", "hmac.new"):
            self.assertIn(needle, main_src)


if __name__ == "__main__":
    unittest.main()


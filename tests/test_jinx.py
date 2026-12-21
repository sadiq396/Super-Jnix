"""JinX v1.0 release checks: pages embedded, credits, announcement, no stray page files."""
import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import jinxpages

ROOT = os.path.join(os.path.dirname(__file__), "..")

class TestPages(unittest.TestCase):
    def test_assets_decode(self):
        for name in ("home", "wait", "sub", "ui"):
            self.assertGreater(len(jinxpages.get(name)), 1000, name)

    def test_no_separate_page_files(self):
        bad = []
        for dp, dns, fns in os.walk(ROOT):
            dns[:] = [d for d in dns if d not in (".git", "__pycache__")]
            bad += [f for f in fns if f.endswith((".html", ".js"))]
        self.assertEqual(bad, [])

    def test_credits_present(self):
        ui = jinxpages.get("ui").decode()
        for needle in ("کانال تلگرام", "همکاری", "https://t.me/Super_Jinx", "سـوپـر جـینکـس", "ᵛ¹.⁰"):
            self.assertIn(needle, ui)

    def test_red_glass_no_gold_pink(self):
        for name in ("home", "wait", "sub", "ui"):
            txt = jinxpages.get(name).decode().lower()
            for old in ("#ffe27a", "#f5b921", "#f5006e", "#ff4d9d"):
                self.assertNotIn(old, txt, f"{name} {old}")
            self.assertIn("#e50924", txt, name)

    def test_final_smoked_glass_everywhere(self):
        for name in ("home", "wait", "sub", "ui"):
            txt = jinxpages.get(name).decode()
            self.assertIn("jx-final-glass", txt, name)
            self.assertIn("blur(22px) saturate(1.6)", txt, name)
            if name in ("sub", "ui"):
                self.assertIn("https://t.me/Super_Jinx", txt, name)

    def test_sample_charcoal_final(self):
        for name in ("home", "wait", "sub", "ui"):
            txt = jinxpages.get(name).decode()
            self.assertIn("jx-sample-final", txt, name)
            self.assertIn("#121214", txt, name)  # dark charcoal sidebar like sample
            self.assertIn("border:1px solid #333338", txt, name)  # framed buttons
        ui = jinxpages.get("ui").decode()
        self.assertNotIn("im.src='/jinx-logo.jpg'", ui)  # runtime logo is data URI, no 403
        self.assertIn("data:image/jpeg;base64", ui)
        self.assertIn("aside [data-active=true]", ui)

    def test_announcement_only_channel(self):
        import base64
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        vals = re.findall(r'add_header Announce "base64:([^"]+)"', nginx)
        self.assertTrue(vals)
        for v in vals:
            self.assertEqual(base64.b64decode(v).decode(), "https://t.me/Super_Jinx")

    def test_brand_dark_only_no_support_popup(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-brand-css", ui)
        self.assertIn('jxLs("jx_mode") === "light"', ui)
        self.assertIn("jx-pref-btn", ui); self.assertIn('data-jx-mode-btn="light"', ui); self.assertIn('data-jx-lang-btn="en"', ui); self.assertNotIn("border-radius:999px", ui); self.assertNotIn("border-radius:50%", ui)
        # login: one small logo only, no big circle, eye icon not oversized
        self.assertIn("#jx-login-brand img{display:block;margin:0 auto;width:44px!important", ui)
        self.assertNotIn("width:132px", ui)
        self.assertIn(".jx-eye svg{width:18px!important", ui)
        self.assertIn("<h1>سـوپـر جـینکـس</h1><p>ᵛ¹.⁰</p>", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn("rewrite ^ /wait break; proxy_pass http://pages;", nginx)
        self.assertNotIn("t.me/Jinx_ad", nginx)
        # GitHub/Star + moon toggle removed completely; one small logo; logo route must not 403
        self.assertIn('a[href*="github.com"]', ui)
        self.assertIn("lucide-(moon|sun|languages)", ui)
        self.assertIn("width:36px!important;height:36px!important", ui)
        self.assertNotIn("jx_bad", nginx)
        self.assertIn("location = /jinx-logo.jpg", nginx)
        self.assertIn("default_type image/jpeg", nginx)

    def test_telegram_logo_and_login_clean(self):
        for name in ("home", "wait", "sub", "ui"):
            txt = jinxpages.get(name).decode()
            self.assertIn("jx-tg-ic", txt, name)
            self.assertNotIn("همکاری سـوپـر جـینکـس با محمدصادق افغان<br>پشتیبانی اصلی", txt, name)
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-login-fix", ui)
        self.assertIn('pw.parentNode.querySelector("button")', ui)  # one eye only

    def test_status_only_colors(self):
        for name in ("home", "wait", "sub", "ui"):
            txt = jinxpages.get(name).decode()
            self.assertIn("jx-status-only", txt, name)
            self.assertIn("button[role=switch][aria-checked=true]", txt, name)   # online green
            self.assertIn("background:#16a34a", txt, name)
            self.assertIn("button[role=switch][aria-checked=false]", txt, name)  # offline red
            self.assertIn("background:#b91c1c", txt, name)
            self.assertIn("button:not([role=switch])", txt, name)                # other buttons B/W
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-status-on", ui); self.assertIn("jx-status-off", ui)
        self.assertIn("آنلاین", ui); self.assertIn("آفلاین", ui)

    def test_login_final_black_name_eye_footer(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-login-final", ui)
        self.assertIn("body:has(#jx-login-brand)", ui)          # fully black, no grey
        self.assertIn("background:#000!important", ui)
        self.assertIn("#jx-login-brand h1{letter-spacing:0!important", ui)  # clear name
        self.assertIn("padding-inline-end:52px", ui)            # eye clear of placeholder
        foot = ui.split("var FOOT=", 1)[1].split("function fix", 1)[0]
        self.assertIn("همکاری سـوپـر جـینکـس با مـحـمـدصـادق افغان", foot)
        self.assertIn("jx-tg-ic", foot)                         # Telegram logo
        self.assertNotIn("@Super_Jinx", foot)                   # no username shown
        self.assertNotIn("@sadiq_AFG1", foot)

    def test_thirty_configs(self):
        src = open(os.path.join(ROOT, "bootstrap.py"), encoding="utf-8").read()
        self.assertIn("/nova/", src); self.assertIn("/titan/", src)
        self.assertEqual(len(re.findall(r'\("JX-[A-Z]', src)), 20)  # 20 main + 10 Shield = 30
        self.assertEqual(src.count("🛡 𝗦𝗵𝗶𝗲𝗹𝗱") + src.count("🛡 𝗣𝗿𝗼 𝗦𝗵𝗶𝗲𝗹𝗱"), 10)
        gp = open(os.path.join(ROOT, "genpaths.py"), encoding="utf-8").read()
        for tag in ("JX-VLESS-WS-4", "JX-TROJAN-WS-2", "JX-VMESS-HU", "JX-VLESS-HU-2",
                    "JX-TROJAN-HU-2", "JX-VLESS-WS-5", "JX-VMESS-WS-2"):
            self.assertIn(tag, gp)  # new paths auto-added on upgrade, old kept
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-wifi-premium", ui); self.assertIn("jx-wifi-pulse", ui)
        self.assertIn("jx-tidy-final", ui); self.assertIn("min-height:36px", ui)
        self.assertIn("jx-polish-final", ui)
        self.assertIn("jx-sidebar-final", ui)  # dark compact sidebar, no white items
        self.assertIn("gap:2px!important", ui)
        self.assertIn("[data-slot=sidebar-menu-item]", ui)
        for name in ("home", "wait", "sub", "ui"):
            t = jinxpages.get(name).decode()
            self.assertNotIn("@sadiq_AFG1", t, name)   # cooperation only, no username
            self.assertNotIn("@Super_Jinx", t, name)
            self.assertIn("همکاری", t, name)

    def test_simple_sidebar_no_github_keep_telegram(self):
        for name in ("home", "wait", "sub", "ui"):
            t = jinxpages.get(name).decode()
            self.assertIn("jx-simple-final", t, name)       # one flat frame, no gloss/3D
            self.assertIn("backdrop-filter:none!important", t, name)
            self.assertIn("background:#141416!important", t, name)  # dark charcoal
            self.assertIn("https://t.me/Super_Jinx", t, name)        # Telegram kept
            self.assertIn("jx-tg-ic", t, name)                       # Telegram logo kept
        ui = jinxpages.get("ui").decode()
        # GitHub logo/link/Star removed from DOM, not only hidden
        self.assertIn('svg.lucide-github', ui)
        self.assertIn("[aria-label*='github' i]", ui)
        self.assertIn("w.remove()", ui)
        # final layer comes after the glossy sidebar layer so flat wins
        self.assertGreater(ui.index("jx-simple-final"), ui.index("jx-sidebar-final"))

    def test_star_widget_killed_and_sidebar_flat(self):
        for name in ("home", "wait", "sub", "ui"):
            t = jinxpages.get(name).decode()
            self.assertIn("jx-star-kill-final", t, name)
            self.assertIn("https://t.me/Super_Jinx", t, name)  # Telegram kept
        ui = jinxpages.get("ui").decode()
        # robust Star removal: text+count box, observer on documentElement, retry
        self.assertIn("[\\d]{1,3},[\\d]{3}", ui)          # count like 2,996
        self.assertIn("observe(document.documentElement", ui)
        self.assertNotIn("setInterval(kill", ui); self.assertNotIn("setInterval(fix", ui); self.assertNotIn("setInterval(heal", ui)
        self.assertIn("svg.lucide-moon", ui)               # stray moon toggle gone
        # sidebar inner frames removed, plain items like the sample
        self.assertIn(" *{border:0!important;box-shadow:none!important}", ui)
        self.assertGreater(ui.index("jx-star-kill-final"), ui.index("jx-simple-final"))
        # ui.js must not be stuck in browser cache after an update
        self.assertEqual(jinxpages._ROUTES["/ui.js"][2], "no-cache, must-revalidate")

    def test_responsive_phone_laptop_no_cut_table(self):
        for name in ("home", "wait", "sub", "ui"):
            t = jinxpages.get(name).decode()
            self.assertIn("jx-responsive-final", t, name)
            self.assertIn("@media(max-width:768px)", t, name)    # phone
            self.assertIn("@media(min-width:1024px)", t, name)   # laptop
            self.assertIn("overflow-x:clip!important", t, name)  # nothing half/cut
            self.assertNotIn("table-layout:fixed", t, name)  # fixed layout cut text
            self.assertIn("min-height:30px!important", t, name)  # compact frames
            self.assertGreater(t.index("jx-responsive-final"), t.index("jx-star-kill-final"), name)
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-table-wrap", ui)                       # wide tables scroll in-box
        self.assertIn("meta[name=viewport]", ui)                 # phone viewport guaranteed
        # fit-final (user screenshots): no cut/zoom, compact sidebar, framed cards
        self.assertIn("jx-fit-final", ui)
        self.assertGreater(ui.index("jx-fit-final"), ui.index("jx-login-fa-final"))
        # harmful fit rules must never return: no forced widths on shell/main,
        # no hiding sidebar-inset (that IS the main content), no grid override
        # broad sidebar selector must never carry a width (wrapper/inset/gap)
        self.assertNotIn("[class*=sidebar]){width:", ui)
        self.assertNotIn("[data-slot^=sidebar]){width:", ui)
        for bad in ("width:100vw!important", "[data-slot=sidebar-inset]",
                    "[data-slot=sidebar-gap]", "main .grid", "width:260px!important",
                    "max-width:82vw", "max-width:84vw"):
            self.assertNotIn(bad, ui, bad)
        self.assertIn("gap:3px!important", ui)                   # sidebar gap 3
        self.assertIn("justify-content:flex-start!important", ui)  # no huge sidebar gaps
        self.assertIn("height:36px!important", ui)               # compact sidebar items
        self.assertIn("border:1px solid #2c2c30!important", ui)  # framed cards/table box
        self.assertIn("width:max-content!important;min-width:100%!important", ui)  # table scrolls in frame
        self.assertIn("m.content='width=device-width,initial-scale=1,viewport-fit=cover'", ui)

    def test_no_flash_branding_mode_github(self):
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        # early inline script in <head>: mode + hide shell before first paint,
        # on both dashboard and login, with a hard reveal timeout
        self.assertEqual(nginx.count('id="jx-early"'), 2)
        self.assertNotIn("jx-early-hide", nginx)  # splash, not black hide
        self.assertIn('localStorage.getItem("jx_mode")', nginx)
        self.assertGreaterEqual(nginx.count("jx-login-brand"), 2)  # original headings hidden pre-paint
        self.assertNotIn("t0>6000", nginx)  # no splash gate at all
        self.assertNotIn('classList.remove("jx-ready")', nginx)  # never re-hide
        self.assertGreaterEqual(nginx.count('Cache-Control "no-store'), 4)  # no stale cached HTML
        self.assertIn('[class*="community" i]', nginx)         # community box hidden pre-paint
        self.assertIn('a[href*="github"]', nginx)
        self.assertIn('[href*="github.com"]', nginx)           # GitHub hidden pre-paint
        self.assertLess(nginx.index('id="jx-early"'), nginx.index('src="/jinx-ui.js?v='))
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-no-flash-final", ui)
        self.assertIn("html.jx-switching *", ui)                 # toggle: no transition flicker
        self.assertIn("[data-jx-mode-btn]", ui)
        self.assertIn("attributeFilter:['class']", ui)           # panel class flips re-asserted
        self.assertIn("__jxReveal", ui)                          # reveal once branded
        self.assertIn("svg.lucide-github", ui)                   # GitHub logo gone
        self.assertGreater(ui.index("jx-no-flash-final"), ui.index("jx-responsive-final"))

    def test_ultimate_kill_star_pasarguard(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-ultimate-kill", ui)
        self.assertIn("SHOW_TEXT", ui)                 # text-node scan (no href on widget)
        self.assertIn("pasarguard|پاسارگارد", ui)
        self.assertGreater(ui.index("jx-ultimate-kill"), ui.index("jx-no-flash-final"))
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertNotIn("__jxKill", nginx)  # no heavy early kill scan
        self.assertIn("jinx-ui.js?v=", nginx)          # cache-busted ui script
        self.assertIn('Cache-Control "no-store', nginx)


    def test_login_persian_default_footer_framed(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-login-fa-final", ui)
        self.assertIn("if(cur!=='fa'&&cur!=='en'){cur='fa'}", ui)  # Persian default
        self.assertIn("localStorage.setItem('i18nextLng',l)", ui)
        self.assertIn('همکاری سـوپـر جـینکـس با مـحـمـدصـادق افغان', ui)                      # exact one-line cooperation
        self.assertNotIn('𝑀𝑢ℎ𝑎𝑚𝑚𝑎𝑑𝒔𝒂𝒅𝒊𝒒', ui)          # decorative owner line removed (user: این نباشه)
        self.assertIn("white-space:nowrap!important", ui)
        self.assertIn("body:has(#jx-login-brand) form button:not(.jx-eye)", ui)  # framed buttons
        self.assertIn("border:1px solid #3a3a40!important", ui)
        self.assertIn("وارد حساب خود شوید", ui)
        foot = ui.split("var FOOT2=", 1)[1].split("var MAP=", 1)[0]
        self.assertIn("jx-tg-ic", foot)                  # Telegram logo
        self.assertNotIn("@sadiq_AFG1", foot)            # no username shown
        self.assertGreater(ui.index("jx-login-fa-final"), ui.index("jx-ultimate-kill"))
        self.assertIn("querySelectorAll('.jx-owner-name')", ui)  # leftover owner frame actively removed
        self.assertIn("f.id='jx-login-foot'", ui)              # footer recreated if missing
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertEqual(nginx.count("body::after"), 0)  # splash overlay removed entirely
        self.assertNotIn("__jxMut", nginx)  # no mutation-quiet gate
        self.assertIn("jx-no-splash-final", ui)  # no splash overlay ever
        self.assertEqual(nginx.count('localStorage.getItem("jx_lang")'), 2)  # early, pre-panel
        self.assertIn('l="fa"', nginx)
        self.assertIn('localStorage.getItem("jx_lang")', nginx)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)
        for line in nginx.splitlines():  # no stray single quote inside sub_filter (nginx crash)
            if "sub_filter " in line:
                self.assertEqual(line.count("'"), 4, line[:80])
                # nginx reads $ in sub_filter as a variable: a JS regex end
                # anchor )$/i crashes nginx ("invalid variable name"), so the
                # early script must stay $-free (use (?![^]) for end-of-string)
                self.assertNotIn("$", line.replace("$host", ""), line[:80])  # only valid $host var allowed

    def test_premium_final_every_surface(self):
        # user 2026-12-21: subscription + main panel, everything excellent,
        # FineVPN sample = compact framed tidy responsive; blue accent,
        # red/green only for status
        for name in ("home", "wait", "sub", "ui"):
            t = jinxpages.get(name).decode()
            self.assertIn("jx-premium-final", t, name)
            self.assertGreater(t.index("jx-premium-final"), t.index("jx-fit-final"), name)
            self.assertIn("#e50924", t, name); self.assertIn("#080809", t, name)
            self.assertIn("--ac:#e50924!important", t, name)      # FineVPN red accent
            self.assertIn(".btn{min-height:40px!important", t, name)   # compact sub buttons
            self.assertIn(".dock{height:56px!important", t, name)      # compact dock
            self.assertIn(".cfg{padding:10px!important", t, name)      # framed config rows
            self.assertIn("@media(min-width:1024px){.app{max-width:640px!important}}", t, name)
            self.assertIn("@media(max-width:420px)", t, name)
            self.assertNotIn("width:100vw!important", t, name)
        ui = jinxpages.get("ui").decode()
        self.assertIn("main h1{font-size:21px!important", ui)    # dashboard type scale
        self.assertIn("[role=menuitem],[role=option]){min-height:32px!important", ui)
        self.assertIn("https://t.me/Super_Jinx", ui)              # Telegram kept
        for name in ("home", "wait", "sub", "ui"):  # tidy final, FineVPN buttons
            t2 = jinxpages.get(name).decode()
            self.assertIn("jx-tidy-final", t2, name)
            self.assertGreater(t2.rindex("jx-tidy-final"), t2.index("jx-premium-final"), name) if name!="ui" else self.assertGreater(t2.index("jx-fine-system"), t2.index("jx-premium-final"), name)
            self.assertIn("a{color:#ff4358!important}", t2, name)  # no blue links
            self.assertIn("accent-color:#e50924!important", t2, name)

    def test_fine_system_login(self):
        # screenshots 2026-12-21: grey nested frames, blue submit, 2 eyes.
        # One clean FineVPN system replaces stacked layers; no blue anywhere.
        for name in ("home","wait","sub","ui"):
            t=jinxpages.get(name).decode()
            self.assertIn("jx-fine-system",t,name)
            for blue in ("#5b8def","#6b9bf2","#4f7fe0","#3f6fd6","#c7d7f8"):
                self.assertNotIn(blue,t,f"{name} {blue}")
            self.assertGreater(t.index("jx-fine-system"),t.index("jx-tidy-final"),name)
        ui=jinxpages.get("ui").decode()
        self.assertIn("body:has(#jx-login-brand) form button[type=submit]{background:linear-gradient(135deg,#ed1b35,#b80720)",ui)
        self.assertIn(".jx-login-ancestor{background:#080809",ui)
        self.assertIn("form.jx-login-card{background:linear-gradient(150deg,#171719,#101012)",ui)
        self.assertIn("eyes.forEach(function(b,i)",ui)  # exactly one eye kept
        self.assertIn("else b.remove()",ui)
        self.assertIn("h.textContent='سـوپـر جـینکـس'",ui)
        self.assertIn("p.textContent='ᵛ¹.⁰'",ui)
        # 500px live: card cut on left + password placeholder clipped.
        # Fixed min(430px,100vw-24px) overflowed the narrower React parent;
        # in RTL the overflow goes left and is clipped. Width must be
        # relative to the parent, capped at 430px.
        self.assertIn("form.jx-login-card",ui)
        self.assertIn("width:100%!important;max-width:min(430px,100%)!important;margin-inline:auto!important",ui)
        self.assertIn("#jx-login-foot{width:100%!important;max-width:min(430px,100%)!important",ui)
        self.assertIn("#jx-login-brand{text-align:center!important;margin:0 auto 12px!important;width:100%!important",ui)
        self.assertIn(".jx-login-ancestor{background:#080809",ui)
        self.assertIn("min-width:0!important;max-width:100%!important;margin-inline:auto!important",ui)
        self.assertIn("input.jx-pw{direction:rtl!important;text-align:right!important;padding:9px 12px 9px 38px!important",ui)
        self.assertIn("input::placeholder{color:#85858c!important;opacity:1!important;direction:rtl!important;text-align:right!important}",ui)
        self.assertIn("button.jx-eye{position:absolute!important;left:2px!important;right:auto!important",ui)
        self.assertIn("width:26px!important;height:26px!important",ui)
        self.assertNotIn("padding-inline-end:48px",ui)
        self.assertIn("pw.placeholder=_en?'Password':'گذرواژه'",ui)
        self.assertIn("pw.style.setProperty('padding','9px 12px 9px 38px','important')",ui)
        self.assertNotIn("width:min(430px,calc(100vw - 24px))",ui)

if __name__ == "__main__":
    unittest.main()

class TestUpgradeHardening(unittest.TestCase):
    """security/reliability upgrade pass: behavior checks on the real modules"""
    @classmethod
    def setUpClass(cls):
        import json, tempfile
        cls.tmp = tempfile.mkdtemp()
        with open(os.path.join(cls.tmp, "paths.json"), "w") as f: json.dump({}, f)
        os.environ["JINX_DATA"] = cls.tmp
        os.environ["JINX_RUN"] = cls.tmp
        for k in ("PUBLIC_DOMAIN", "RAILWAY_PUBLIC_DOMAIN", "RENDER_EXTERNAL_HOSTNAME",
                  "KOYEB_PUBLIC_DOMAIN", "FLY_PUBLIC_DOMAIN", "FLY_APP_NAME"):
            os.environ.pop(k, None)
        import bootstrap, cleanip
        cls.b, cls.c = bootstrap, cleanip

    def test_learned_domain_never_overwrites_saved(self):
        b = self.b
        with open(b.DOMAIN_FILE, "w") as f: f.write("panel.example.com")
        with open(b.HOST_LOG, "w") as f: f.write("evil.example.net\n")
        self.assertEqual(b.get_domain(), "panel.example.com")
        os.remove(b.DOMAIN_FILE)
        with open(b.HOST_LOG, "w") as f: f.write("fresh.example.org\n")
        self.assertEqual(b.get_domain(), "fresh.example.org")

    def test_existing_owner_password_never_reset(self):
        b = self.b
        calls = []
        old_tok, old_write = b.owner_token, b.write_password
        try:
            b.owner_token = lambda: "tok"                      # owner already exists
            b.write_password = lambda *a: calls.append(a) or True
            if os.path.exists(b.MARKER): os.remove(b.MARKER)   # marker lost on existing install
            b.ensure_owner()
            self.assertEqual(calls, [])                        # password untouched
            self.assertTrue(os.path.exists(b.MARKER))
        finally:
            b.owner_token, b.write_password = old_tok, old_write

    def test_owner_key_never_logged(self):
        import io, contextlib
        b = self.b
        old = b.temp_key
        try:
            b.temp_key = lambda: (_ for _ in ()).throw(AssertionError("must not mint a key for logs"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf): b.print_owner_key()
            self.assertNotIn("OWNER KEY (valid", buf.getvalue())
        finally:
            b.temp_key = old

    def test_cleanip_global_quota(self):
        c = self.c
        old_domain, old_jobs = c._get_domain, dict(c.JOBS)
        try:
            c._get_domain = lambda: "panel.example.com"
            import time as _t
            c.JOBS.clear()
            for i in range(c.MAX_CONCURRENT_JOBS):
                c.JOBS[str(i)] = {"done": False, "t": _t.time(), "scope": "x"}
            jid, err = c.start_job("global", "1.1.1.1")
            self.assertIsNone(jid); self.assertTrue(err)
        finally:
            c._get_domain = old_domain; c.JOBS.clear(); c.JOBS.update(old_jobs)

    def test_restore_rejects_traversal_and_devices(self):
        import io, tarfile
        b = self.b
        for name, kind in (("../evil", tarfile.REGTYPE), ("dev0", tarfile.CHRTYPE)):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tar:
                info = tarfile.TarInfo(name); info.type = kind
                if kind == tarfile.CHRTYPE: info.devmajor, info.devminor = 1, 3
                data = b"x"; info.size = len(data) if kind == tarfile.REGTYPE else 0
                tar.addfile(info, io.BytesIO(data) if kind == tarfile.REGTYPE else None)
                info2 = tarfile.TarInfo("db.sqlite3"); info2.size = 1
                tar.addfile(info2, io.BytesIO(b"x"))
            with self.assertRaises(ValueError):
                b._restore_backup(buf.getvalue())

    def test_nginx_hardening(self):
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn("location = /jx-status { return 404; }", nginx)
        self.assertIn("limit_req zone=jxlogin", nginx)
        self.assertIn("Strict-Transport-Security", nginx)
        self.assertIn("X-Content-Type-Options", nginx)
        self.assertNotIn("client_max_body_size 1m", nginx)   # backup restore must fit

    def test_pinnable_base_image(self):
        df = open(os.path.join(ROOT, "Dockerfile"), encoding="utf-8").read()
        self.assertIn("ARG PASARGUARD_TAG=latest", df)
        self.assertIn("pasarguard/panel:${PASARGUARD_TAG}", df)


    def test_display_settings_one_button(self):
        # exactly one button; tap opens bar dark/light + fa/en; no top pills
        for name in ("home", "wait", "sub", "ui"):
            t = jinxpages.get(name).decode()
            self.assertIn("jx-display-one", t, name)
            self.assertIn(".jx-bar .jx-seg{display:none!important}", t, name)
            self.assertIn("menu.hidden=true", t, name)
            self.assertIn("تنظیمات نمایش", t, name)
        ui = jinxpages.get("ui").decode()
        self.assertIn("prefs.forEach", ui)  # duplicates removed, one kept


class TestFastStart(unittest.TestCase):
    def test_wait_polls_fast_not_fixed_5s(self):
        wait = jinxpages.get("wait").decode()
        self.assertIn("jx-fast-wait", wait)
        self.assertIn("method:'HEAD'", wait)
        self.assertIn("setTimeout(tick,600)", wait)
        home = jinxpages.get("home").decode()
        self.assertIn("timer=setTimeout(poll,700)", home)
        self.assertNotIn("timer=setTimeout(poll,2500)", home)

    def test_boot_not_blocked_by_migration(self):
        ep = open(os.path.join(ROOT, "entrypoint.sh"), encoding="utf-8").read()
        self.assertIn("python -m alembic upgrade head 2>&1 ||", ep)
        self.assertIn(") &", ep.split("alembic")[1][:120])
        boot = open(os.path.join(ROOT, "bootstrap.py"), encoding="utf-8").read()
        self.assertIn("time.sleep(0.25)", boot)


class TestPersistAndPreview(unittest.TestCase):
    def test_language_branding_and_mode_persist(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-persist-final", ui)
        self.assertIn("document.getElementById('jx-login-brand')", ui)
        self.assertIn("b.id='jx-login-brand'", ui)  # self-heal after rerender
        self.assertIn("html.jx-light body:has(#jx-login-brand) form.jx-login-card", ui)
        self.assertIn("form button[type=submit]{background:linear-gradient(135deg,#ed1b35", ui)
        self.assertIn("jx-early-hide", ui)  # no original flash on lang reload
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn('form button[type="submit"]{background:linear-gradient(135deg,#ed1b35', nginx)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)

    def test_link_preview_own_name_logo(self):
        for name in ("home", "wait", "sub"):
            t = jinxpages.get(name).decode()
            self.assertIn("<title>سـوپـر جـینکـس", t, name)
            self.assertIn('property="og:title" content="سـوپـر جـینکـس', t, name)
            self.assertIn('property="og:image" content="/jinx-logo.jpg"', t, name)
            self.assertIn('rel="icon" type="image/jpeg" href="/jinx-logo.jpg"', t, name)
        ui = jinxpages.get("ui").decode()
        self.assertIn("document.title='سـوپـر جـینکـس ᵛ¹.⁰'", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn("<head><title>سـوپـر جـینکـس ᵛ¹.⁰</title>", nginx)
        self.assertIn('property="og:image" content="https://$host/jinx-logo.jpg"', nginx)
        # upstream second title + later favicon/manifest must not override ours
        self.assertEqual(nginx.count("sub_filter '<title>PasarGuard</title>' '';"), 2)
        self.assertEqual(nginx.count("sub_filter '/statics/favicon/favicon.ico' '/jinx-logo.jpg';"), 2)
        self.assertEqual(nginx.count("sub_filter '/statics/favicon/logo-pwa.png' '/jinx-logo.jpg';"), 2)
        self.assertEqual(nginx.count("sub_filter '/statics/favicon/site.webmanifest' '/jinx.webmanifest';"), 2)
        self.assertIn('location = /statics/favicon/site.webmanifest', nginx)
        self.assertIn('"name":"سـوپـر جـینکـس ᵛ¹.⁰"', nginx)
        self.assertNotIn('"name":"PasarGuard"', nginx)


class TestOneEye(unittest.TestCase):
    def test_exactly_one_eye_when_typing(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("form button:not(.jx-eye):has(>svg:only-child){display:none!important}", ui)
        self.assertIn("eyes.forEach(function(b,i){if(i===0)b.classList.add('jx-eye');else b.remove()})", ui)


class TestLiveFix(unittest.TestCase):
    def test_live_ce9a8d2_flaws(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-livefix-final", ui)
        # native centre eye hidden before paint + removed synchronously
        self.assertIn("button[aria-label*='password' i]:not(.jx-eye)", ui)
        self.assertIn(":has(>input[type=password])>button:not(.jx-eye)", ui)
        self.assertIn("addEventListener('input'", ui)
        # password dots visible both modes
        self.assertIn("-webkit-text-fill-color:#f5f5f6!important", ui)
        self.assertIn("-webkit-text-fill-color:#141416!important", ui)
        # English mode: placeholder + display button localised
        self.assertIn("'Display settings'", ui)
        self.assertIn("ph=isEn?", ui)
        # no reveal of unbranded original form (flash)
        self.assertNotIn("n>90", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertNotIn("n>90", nginx)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)


class TestDeepFinal(unittest.TestCase):
    def test_live_50c1d74_deep(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-deep-final", ui)
        self.assertIn("jx-eye-own", ui)  # own eye outside React tree
        self.assertNotIn("html:not(.jx-ready) #root{opacity:0", ui)  # root never hidden
        self.assertIn("html #root{opacity:1!important", ui)  # no-splash guard
        self.assertNotIn("setInterval(fix", ui)
        self.assertNotIn("characterData:true", ui)
        self.assertIn(":has(>*>*>input[type=password])>button", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        # early head: hide until ready + native eye + dots, before paint
        self.assertNotIn("html:not(.jx-ready) #root{opacity:0", nginx)
        self.assertNotIn("body::after", nginx)  # splash removed
        self.assertNotIn("MutationObserver", nginx)
        self.assertIn(":has(>*>input[autocomplete=current-password])>button", nginx)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)


class TestEyeOwnBox(unittest.TestCase):
    def test_eye_not_black_box(self):
        ui = jinxpages.get("ui").decode()
        # global button layers must not turn own eye into black box
        self.assertIn("#jx-eye-own{position:fixed!important", ui)
        self.assertIn("background:transparent!important", ui)
        self.assertIn("min-height:0!important", ui)
        self.assertIn("color:#d4d4d8!important", ui)
        self.assertIn("function pos(p,own)", ui)
        self.assertIn("visualViewport.addEventListener('resize',rp)", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)

class TestFinal2(unittest.TestCase):
    def test_final2(self):
        ui = jinxpages.get("ui").decode()
        nginx = open("nginx.conf.template", encoding="utf-8").read()
        self.assertIn("jx-final2", ui)
        self.assertIn("سـوپـر جـینکـس", ui)
        self.assertIn("jx-ver", ui)
        self.assertIn("https://$host/jinx-logo.jpg", nginx)
        self.assertIn("/manifest.webmanifest", nginx)
        self.assertNotIn("t0>6000", nginx)  # no splash failsafe needed

class TestOwnerLoginFix(unittest.TestCase):
    def test_admin_admin_recovery(self):
        src = open(os.path.join(ROOT, "bootstrap.py"), encoding="utf-8").read()
        self.assertIn('_uname0 in ("jinxowner", USER) and not _login_works(USER, PASS)', src)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertEqual(nginx.count("clean>=3"), 0)  # no splash gate
        self.assertIn("svg.lucide-eye", nginx)  # native eye hidden, exactly one eye  # reveal only branded + original text gone, stable
        self.assertIn("_login_works(USER, PASS)", src)
        ui = jinxpages.get("ui").decode()
        self.assertNotIn("classList.remove('jx-ready')", ui)  # never re-hide

class TestBrokenPipe(unittest.TestCase):
    def test_bootstrap_never_fatal_on_broken_pipe(self):
        src = open(os.path.join(ROOT, "bootstrap.py"), encoding="utf-8").read()
        self.assertIn("SIGPIPE", src)
        self.assertIn("except (BrokenPipeError, OSError, ValueError)", src)
        self.assertIn("transient pipe error, retrying", src)
        self.assertNotIn('log("FATAL"', src)
        self.assertIn("stdin=subprocess.DEVNULL", src)


class TestDashFinal(unittest.TestCase):
    def test_star_sidebar_no_splash(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-dash-final", ui)
        self.assertIn("jx-side-brand", ui)  # marker gates checked but never created
        self.assertIn("killStar", ui)
        self.assertIn("svg.lucide-star", ui)
        self.assertNotIn("@keyframes jxbar", ui)  # splash progress bar removed
        self.assertIn("jx-no-splash-final", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertNotIn("@keyframes jxbar", nginx)
        self.assertEqual(nginx.count('h.classList.add("jx-ready")'), 4)  # ready at once, both locations
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)

class TestStableFinal(unittest.TestCase):
    def test_no_jitter_mixed_labels(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-stable-final", ui)
        self.assertIn("transition:none!important;animation:none!important", ui)
        self.assertIn("'Use a passkey':'استفاده از کلید عبور'", ui)
        self.assertIn("'دسترسی مالک':'Owner access'", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        # early head syncs i18nextLng from jx_lang before React init
        self.assertEqual(nginx.count('localStorage.setItem("i18nextLng",l)'), 2)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)

class TestNoLionFlash(unittest.TestCase):
    def test_never_reveal_original(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("img:not(#jx-login-brand img)", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertEqual(nginx.count('t0>6000'), 0)  # splash gate gone


class TestNoSplash(unittest.TestCase):
    def test_splash_overlay_removed_everywhere(self):
        # live phone 2026-12-21 16:59: splash kept covering the screen
        for name in ("ui", "sub", "home", "wait"):
            txt = jinxpages.get(name).decode()
            self.assertNotIn("html:not(.jx-ready) #root{opacity:0", txt, name)
            self.assertNotIn("@keyframes jxbar", txt, name)
            self.assertNotIn("classList.remove('jx-ready')", txt, name)
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-no-splash-final", ui)
        self.assertIn("content:none!important;display:none!important", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertNotIn("body::after", nginx)
        self.assertNotIn("body::before", nginx)
        self.assertNotIn("jxbar", nginx)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)


class TestResponsiveAllPages(unittest.TestCase):
    def test_phone_laptop_all_pages(self):
        for name in ("ui", "sub", "home", "wait"):
            txt = jinxpages.get(name).decode()
            self.assertIn("jx-responsive-all-final", txt, name)
            self.assertIn("@media(max-width:768px)", txt, name)
            self.assertIn("@media(min-width:1024px)", txt, name)
            self.assertIn("overflow-x:clip!important", txt, name)
            self.assertIn("width=device-width,initial-scale=1,viewport-fit=cover", txt, name)
            self.assertNotIn("width:100vw!important", txt, name)


class TestNoLionPrePaintWaitFinal(unittest.TestCase):
    def test_lion_hidden_prepaint_no_overlay(self):
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        # lion is an <img alt="PasarGuard Logo">: hidden pre-paint, header too
        self.assertEqual(nginx.count('img[alt*="PasarGuard" i]'), 4)  # img + header, both locations
        self.assertEqual(nginx.count('div:has(>img[alt*="PasarGuard" i])'), 2)
        # lion files themselves serve our logo, never the lion
        self.assertIn("location = /statics/favicon/logo.png", nginx)
        self.assertIn("location = /statics/favicon/logo-dark.png", nginx)
        self.assertNotIn("body::after", nginx)  # still no splash overlay

    def test_wait_no_logo_circle_persian_default(self):
        wait = jinxpages.get("wait").decode()
        self.assertIn("jx-wait-final", wait)
        self.assertIn(".c img{display:none!important}", wait)  # no logo in circle
        self.assertIn("aspect-ratio:1/1!important", wait)      # perfect circle
        self.assertIn("border-radius:50%!important", wait)
        self.assertIn("html[data-jx-lang=fa] .c .en{display:none!important}", wait)
        self.assertIn("localStorage.setItem('jx_lang','fa')", wait)  # Persian default


class TestHomeCirclePersianLionZ8(unittest.TestCase):
    def test_home_no_logo_in_circle_perfect_circle_persian(self):
        home = jinxpages.get("home").decode()
        self.assertIn("jx-wait-final", home)
        self.assertIn(".stage .core,.stage .core img{display:none!important}", home)
        self.assertIn(".stage .ring{inset:0!important", home)
        self.assertIn("aspect-ratio:1/1!important", home)
        self.assertIn("jx_lang_reset", home)  # stale en reset to fa once
        wait = jinxpages.get("wait").decode()
        self.assertIn("jx_lang_reset", wait)

    def test_lion_kill_observer_prepaint(self):
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertEqual(nginx.count('id="jx-lion-kill"'), 2)
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)
        self.assertNotIn("$", [l for l in nginx.splitlines() if "jx-lion-kill" in l][0].split("jx-lion-kill")[1].replace("$host",""))


class TestPanelNameExact(unittest.TestCase):
    def test_name_exact_everywhere(self):
        # user order 2026-12-21: panel name exactly سـوپـر جـینکـس everywhere
        for name in ("home", "wait", "sub", "ui"):
            txt = jinxpages.get(name).decode()
            self.assertIn("سـوپـر جـینکـس", txt, name)
            for old in ("سـوپـرجـیـنکس", "سوپرجینکس", "سوپر جینکس",
                        "SUPER JINX", "Super JinX"):
                self.assertNotIn(old, txt, f"{name} {old}")
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn("<title>سـوپـر جـینکـس ᵛ¹.⁰</title>", nginx)
        self.assertIn('"name":"سـوپـر جـینکـس ᵛ¹.⁰"', nginx)
        self.assertNotIn("سـوپـرجـیـنکس", nginx)


class TestLoginBodyFinal(unittest.TestCase):
    def test_brand_name_and_no_pasarguard_footer(self):
        ui = jinxpages.get("ui").decode()
        self.assertIn("jx-login-body-final", ui)
        self.assertIn("#jx-login-brand h1{display:block!important", ui)
        self.assertIn("b.id='jx-login-brand'", ui)
        self.assertIn("<h1 dir=\"rtl\">سـوپـر جـینکـس</h1>", ui)
        self.assertIn("f.id='jx-login-foot'", ui)
        self.assertIn("همکاری سـوپـر جـینکـس با مـحـمـدصـادق افغان", ui)
        # non-leaf footer must be hidden too (children check was the bug)
        self.assertIn("querySelectorAll('a,p,span,small,footer,div')", ui)
        nginx = open(os.path.join(ROOT, "nginx.conf.template"), encoding="utf-8").read()
        self.assertIn("jinx-ui.js?v=20261221z10", nginx)
        self.assertEqual(nginx.count('querySelectorAll("a,p,span,small,footer,div,h1,h2,h3")'), 2)
        self.assertNotIn("if(e.children.length)return;var tx", nginx)

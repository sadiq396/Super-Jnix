"""Super JinX bootstrap: zero-touch setup for PasarGuard on Railway. Idempotent: safe on every boot.
v1.0: works in every Railway region (domain is learned live, never skipped) + multi-location
(extra Railway services in other regions join this panel as nodes with one code)."""
import base64, hashlib, hmac, http.client, io, json, os, queue, re, secrets, shutil, sys, tarfile, threading, time, urllib.error, urllib.parse, urllib.request
import subprocess

BASE = "http://127.0.0.1:8000"
DATA = os.getenv("JINX_DATA", "/var/lib/pasarguard")
RUN = os.getenv("JINX_RUN", "/run/jinx")
USER, PASS = "Admin", "Admin"          # first-boot login; change it later in the panel or with the owner key
RESELLER_USER, RESELLER_PASS, RESELLER_GB = "reseller", "reseller", 50
CORE_NAME, NODE_NAME = "JinX-Core", "JinX-Core"
# group names (old names are renamed in place, users and templates stay attached)
PRO_GROUP, STD_GROUP, IP_GROUP = "♛ JinX Royal", "◆ JinX Prime", "◈ JinX Phantom"
OLD_NAMES = {"pro": ("جینکس پرو",), "std": ("𝗝𝗶𝗻𝗫", "jinx-all"), "ip": ()}
TITLE_DEFAULT = (os.getenv("CONFIG_TITLE") or "جینکس | 𝐒𝐮𝐩𝐞𝐫 𝐉𝐢𝐧𝐗").strip()   # subscription group name (V2Ray apps) + config name suffix
TITLE_FILE = f"{DATA}/sub_title.txt"      # panel-set group name; survives restart/redeploy, overrides CONFIG_TITLE
_TITLE_CACHE = {}
def clean_title(v):
    """1-64 visible chars: control chars/newlines stripped, whitespace collapsed."""
    return " ".join("".join(c if ord(c) >= 32 and ord(c) != 127 else " " for c in str(v or "")).split())
def get_title():
    try: stamp = (os.path.getmtime(TITLE_FILE), os.path.getsize(TITLE_FILE))
    except Exception: stamp = None
    if "title" not in _TITLE_CACHE or _TITLE_CACHE.get("stamp") != stamp:
        custom = ""
        if stamp:
            try: custom = clean_title(open(TITLE_FILE, encoding="utf-8").read())[:64]
            except Exception: custom = ""
        _TITLE_CACHE.update(stamp=stamp, title=custom or TITLE_DEFAULT, custom=bool(custom))
    return _TITLE_CACHE["title"]
GB = 1024 ** 3
DAY = 86400

# All configs go through Railway's TLS edge on 443 with alpn=http/1.1 (the only thing Railway serves).
# ?ed=2560 = early data: the first packet rides on the handshake -> one round trip less per connection.
INBOUNDS = [
    # tag              proto     port  net            server path  fp         name            group
    ("JX-VLESS-WS-1", "vless",  10001, "ws",          "/ws/",     "chrome",  "𝗣𝗿𝗼",          "pro"),
    ("JX-VLESS-WS-2", "vless",  10002, "ws",          "/stream/", "firefox", "⚡ 𝗙𝗹𝗮𝘀𝗵",    "std"),
    ("JX-TROJAN-WS",  "trojan", 10003, "ws",          "/live/",   "safari",  "🔥 𝗙𝗶𝗿𝗲",     "std"),
    ("JX-VMESS-WS",   "vmess",  10004, "ws",          "/gw/",     "edge",    "💎 𝗗𝗶𝗮𝗺𝗼𝗻𝗱", "std"),
    ("JX-VLESS-HU",   "vless",  10005, "httpupgrade", "/cdn/",    "ios",     "🌙 𝗡𝗶𝗴𝗵𝘁",    "std"),
    ("JX-VLESS-WS-3", "vless",  10006, "ws",          "/nova/",   "safari",  "✨ 𝗡𝗼𝘃𝗮",     "std"),
    ("JX-TROJAN-HU",  "trojan", 10007, "httpupgrade", "/titan/",  "chrome",  "⚔ 𝗧𝗶𝘁𝗮𝗻",    "std"),
    # 30 configs in every subscription: 20 main + 10 Shield (ports 10021+ keep clear of clean-IP twins 10011-10017)
    ("JX-VLESS-WS-4", "vless",  10021, "ws",          "/bolt/",   "android", "⚡ 𝗕𝗼𝗹𝘁",     "std"),
    ("JX-TROJAN-WS-2","trojan", 10022, "ws",          "/storm/",  "firefox", "🌩 𝗦𝘁𝗼𝗿𝗺",    "std"),
    ("JX-VMESS-HU",   "vmess",  10023, "httpupgrade", "/crown/",  "chrome",  "👑 𝗖𝗿𝗼𝘄𝗻",    "std"),
    ("JX-VLESS-HU-2", "vless",  10024, "httpupgrade", "/ghost/",  "ios",     "👻 𝗚𝗵𝗼𝘀𝘁",    "std"),
    ("JX-TROJAN-HU-2","trojan", 10025, "httpupgrade", "/orbit/",  "edge",    "🛰 𝗢𝗿𝗯𝗶𝘁",    "std"),
    ("JX-VLESS-WS-5", "vless",  10026, "ws",          "/blaze/",  "safari",  "🔥 𝗕𝗹𝗮𝘇𝗲",    "std"),
    ("JX-VMESS-WS-2", "vmess",  10027, "ws",          "/wave/",   "android", "🌊 𝗪𝗮𝘃𝗲",     "std"),
    ("JX-VLESS-WS-6", "vless",  10028, "ws",          "/peak/",   "chrome",  "🏔 𝗣𝗲𝗮𝗸",     "std"),
    ("JX-TROJAN-WS-3","trojan", 10029, "ws",          "/river/",  "firefox", "🌊 𝗥𝗶𝘃𝗲𝗿",    "std"),
    ("JX-VMESS-WS-3", "vmess",  10030, "ws",          "/star/",   "safari",  "⭐ 𝗦𝘁𝗮𝗿",     "std"),
    ("JX-VLESS-HU-3", "vless",  10031, "httpupgrade", "/sky/",    "ios",     "☁ 𝗦𝗸𝘆",       "std"),
    ("JX-TROJAN-HU-3","trojan", 10032, "httpupgrade", "/moon/",   "edge",    "🌙 𝗠𝗼𝗼𝗻",     "std"),
    ("JX-VLESS-WS-7", "vless",  10033, "ws",          "/king/",   "android", "👑 𝗞𝗶𝗻𝗴",     "std"),
]
EARLY_DATA = "?ed=2560"
# "Shield" twins: the same config with the TLS hello cut in small pieces (fragment). It gets through on
# operators / cities where the plain one is slow or blocked (SNI filtering). Normal ones stay untouched.
SHIELD = {"JX-VLESS-WS-1": "🛡 𝗣𝗿𝗼 𝗦𝗵𝗶𝗲𝗹𝗱", "JX-VLESS-WS-2": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱", "JX-VLESS-HU": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗡𝗶𝗴𝗵𝘁",
          "JX-TROJAN-WS": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗙𝗶𝗿𝗲", "JX-VMESS-WS": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗗𝗶𝗮𝗺𝗼𝗻𝗱", "JX-VLESS-WS-3": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗡𝗼𝘃𝗮",
          "JX-VLESS-WS-4": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗕𝗼𝗹𝘁", "JX-TROJAN-WS-2": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗦𝘁𝗼𝗿𝗺",
          "JX-VLESS-WS-6": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗣𝗲𝗮𝗸", "JX-VLESS-WS-7": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗞𝗶𝗻𝗴"}
SHIELD_MARK = "🛡"
FRAGMENT = {"xray": {"packets": "tlshello", "length": "100-200", "interval": "10-20"}}
# clean IP twins: the same 7 configs on their own inbounds, so they can live in their own group
IP_INBOUNDS = [(t + "-IP", pr, po + 10, n, pa, fp, nm, "ip") for (t, pr, po, n, pa, fp, nm, g) in INBOUNDS[:7]]
try:
    _P = json.load(open(f"{DATA}/paths.json"))
    INBOUNDS = [(t, pr, po, n, _P.get(t, pa), fp, nm, g) for (t, pr, po, n, pa, fp, nm, g) in INBOUNDS]
    IP_INBOUNDS = [(t, pr, po, n, _P[t], fp, nm, g) for (t, pr, po, n, pa, fp, nm, g) in IP_INBOUNDS if t in _P]
except Exception as _e:
    print("[bootstrap] paths.json missing, run genpaths.py first:", _e, flush=True); sys.exit(1)
TEMPLATES = [  # name, GB, days, groups, old name (renamed in place)
    ("◆ Prime · 10GB · 30 روز", 10, 30, ("std",), "10GB - 30 روز"),
    ("◆ Prime · 30GB · 30 روز", 30, 30, ("std",), "30GB - 30 روز"),
    ("◆ Prime · 50GB · 30 روز", 50, 30, ("std",), "50GB - 30 روز"),
    ("◆ Prime · 100GB · 30 روز", 100, 30, ("std",), "100GB - 30 روز"),
    ("◆ Prime · 200GB · 60 روز", 200, 60, ("std",), "200GB - 60 روز"),
    ("◆ Prime · نامحدود · 30 روز", 0, 30, ("std",), "نامحدود - 30 روز"),
    ("♛ Royal · 30GB · 30 روز", 30, 30, ("pro",), "Pro 30GB - 30 روز"),
    ("♛ Royal · 50GB · 30 روز", 50, 30, ("pro",), "Pro 50GB - 30 روز"),
    ("♛ Royal · 100GB · 30 روز", 100, 30, ("pro",), "Pro 100GB - 30 روز"),
    ("♛ Royal · نامحدود · 30 روز", 0, 30, ("pro",), "Pro نامحدود - 30 روز"),
    # only when the clean IP group exists: domain configs + clean IP configs together
    ("◈ Phantom · 50GB · 30 روز", 50, 30, ("std", "ip"), None),
    ("◈ Phantom · 100GB · 30 روز", 100, 30, ("std", "ip"), None),
    ("◈ Phantom · نامحدود · 30 روز", 0, 30, ("std", "ip"), None),
]
FIRST_USER = os.getenv("FIRST_USER", "jinx_user1")

TOKEN = None
CORE_ID = None
GIDS = {}         # group ids, shared by the watcher and the owner card

try:
    import signal as _signal; _signal.signal(_signal.SIGPIPE, _signal.SIG_IGN)
except Exception: pass
def log(*a):
    try: print("[bootstrap]", *a, flush=True)
    except (BrokenPipeError, OSError, ValueError):
        try:
            _dn = os.open(os.devnull, os.O_WRONLY); os.dup2(_dn, sys.stdout.fileno())
        except Exception: pass

# setup progress for the welcome page on the bare domain (GET /jinx/ready)
BOOT_T = time.time()
READY = {"panel": False, "core": False, "configs": False, "ready": False}
def _ready_once(): return os.path.exists(f"{os.getenv('JINX_DATA', '/var/lib/pasarguard')}/.setup_done")

# ---------------- domain: env first, otherwise learned live from real visits (works in every region) ----------------
DOMAIN_FILE = f"{DATA}/domain.txt"
HOST_LOG = f"{RUN}/host.log"
_DOM_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_SKIP_HOSTS = ("healthcheck.railway.app", "localhost")

def _valid_domain(d):
    d = (d or "").strip().lower().rstrip(".")
    return d if _DOM_RE.match(d) and d not in _SKIP_HOSTS and not d.endswith(".railway.internal") else ""

def _learn_domain():
    """nginx writes the Host of every panel/sub visit to host.log; keep the newest public one."""
    try:
        if not os.path.exists(HOST_LOG) or os.path.getsize(HOST_LOG) == 0: return ""
        with open(HOST_LOG, "r+") as f:
            lines = f.read().split()
            f.seek(0); f.truncate()                      # keep the log tiny
        for h in reversed(lines):
            d = _valid_domain(h.split(":")[0])
            if d: return d
    except Exception as e: log("domain learn:", e)
    return ""

def _env_domain():
    for k in ("PUBLIC_DOMAIN", "PUBLIC_URL", "APP_URL", "SITE_URL", "RAILWAY_PUBLIC_DOMAIN",
              "RENDER_EXTERNAL_HOSTNAME", "RENDER_EXTERNAL_URL", "KOYEB_PUBLIC_DOMAIN", "FLY_PUBLIC_DOMAIN",
              "INSTABOX_DOMAIN", "HOST_DOMAIN", "DOMAIN"):
        v = (os.getenv(k) or "").strip()
        if not v: continue
        if "://" in v: v = urllib.parse.urlparse(v).hostname or ""
        d = _valid_domain(v.split("/")[0].split(":")[0])
        if d: return d
    if os.getenv("FLY_APP_NAME"): return _valid_domain(os.getenv("FLY_APP_NAME") + ".fly.dev")
    return ""

def get_domain():
    env = _env_domain()
    if env: return env
    saved = ""
    try: saved = _valid_domain(open(DOMAIN_FILE).read())
    except Exception: pass
    learned = _learn_domain()
    _tmp = (".instabox.tech", ".trycloudflare.com", ".loca.lt", ".ngrok-free.app", ".ngrok.io")
    if saved and not (learned and learned != saved and saved.endswith(_tmp) and learned.endswith(_tmp)):
        return saved                  # learned never replaces a real saved domain (Host-header guard)
    if saved and learned == saved: return saved
    if learned:
        try: open(DOMAIN_FILE, "w").write(learned); log("domain learned from first visits:", learned)
        except Exception: pass
        return learned
    return ""

# ---------------- locations (Railway regions) ----------------
REGIONS = [  # (match, flag, name)
    ("europe-west4", "🇳🇱", "هلند"), ("us-west", "🇺🇸", "آمریکا غرب"), ("us-east", "🇺🇸", "آمریکا شرق"),
    ("asia-southeast", "🇸🇬", "سنگاپور"), ("europe", "🇪🇺", "اروپا"), ("asia", "🌏", "آسیا"), ("us-", "🇺🇸", "آمریکا"),
]

def location(region, override=""):
    """(flag, name). JINX_LOCATION like '🇩🇪 آلمان' wins over the auto detected region."""
    o = (override or "").strip()
    if o:
        parts = o.split(None, 1)
        if len(parts) == 2 and not parts[0].isalnum(): return parts[0], parts[1]
        return "🌐", o
    r = (region or "").lower()
    for key, flag, name in REGIONS:
        if key in r: return flag, name
    return "🌐", "سرور"

MY_LOC = location((os.getenv("RAILWAY_REPLICA_REGION") or os.getenv("FLY_REGION") or os.getenv("RENDER_REGION") or os.getenv("KOYEB_REGION")), os.getenv("JINX_LOCATION"))

_GLOBAL = object()

# persistent connections to the local panel API (pool of 4): the watcher and
# key service reuse sockets instead of a fresh TCP handshake per request
_CONN_POOL = queue.Queue(maxsize=4)

def _conn():
    try: return _CONN_POOL.get_nowait()
    except queue.Empty: return http.client.HTTPConnection("127.0.0.1", 8000, timeout=30)

def req(method, path, body=None, form=False, ok=(200, 201, 204), token=_GLOBAL):
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode(); headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    tok = TOKEN if token is _GLOBAL else token
    if tok: headers["Authorization"] = f"Bearer {tok}"
    last = None
    for attempt in range(2):
        conn = _conn()
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode(errors="ignore")
            status = resp.status
            if resp.will_close: conn.close()
            else:
                try: _CONN_POOL.put_nowait(conn)
                except queue.Full: conn.close()
            try: return status, json.loads(raw) if raw.strip() else None
            except ValueError: return status, raw
        except Exception as e:
            last = e
            try: conn.close()
            except Exception: pass
            # stale pooled socket: retry once on a fresh one, but only for
            # idempotent methods (a POST may already have been processed)
            if attempt == 0 and (method in ("GET", "PUT", "DELETE") or isinstance(e, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, http.client.RemoteDisconnected))): continue
            raise
    raise last

def must(method, path, body=None):
    code, res = req(method, path, body)
    if code == 401:
        login(); code, res = req(method, path, body)
    if code not in (200, 201, 204):
        raise RuntimeError(f"{method} {path} -> {code}: {res}")
    return res

def as_list(res, key):
    if isinstance(res, list): return res
    if isinstance(res, dict): return res.get(key) or []
    return []

def wait_panel():
    for _ in range(720):
        try:
            code, _ = req("GET", "/api/system")
            if code in (200, 401, 403): return
        except Exception: pass
        time.sleep(0.25)
    raise RuntimeError("panel did not come up")

TEMP_KEY_PY = """
import asyncio
from app.db.base import GetDB
from app.db.crud.temp_key import create_temp_key
async def main():
    async with GetDB() as db:
        k = await create_temp_key(db)
        print("KEY=" + k.key)
asyncio.run(main())
"""

def temp_key():
    out = subprocess.run([sys.executable, "-c", TEMP_KEY_PY], cwd="/code", capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    for line in out.stdout.splitlines():
        if line.startswith("KEY="): return line[4:].strip()
    raise RuntimeError(f"temp key failed: {out.stderr[-500:]}")

ADMIN_PW_PY = """
import asyncio, sys
from app.db.base import GetDB
from app.db.crud.admin import get_owner, get_admin
from app.models.admin import _hash_password_sync
async def main():
    mode, user, pw = sys.argv[1], sys.argv[2], sys.argv[3]
    async with GetDB() as db:
        if mode == "owner":
            o = await get_owner(db)
        else:
            o = await get_admin(db, user, load_users=False, load_usage_logs=False)
        if o is None:
            print("MISSING"); return
        o.username = user
        o.hashed_password = _hash_password_sync(pw)
        await db.commit()
        print("OK")
asyncio.run(main())
"""

def write_password(mode, user, pw):
  try:
    out = subprocess.run([sys.executable, "-c", ADMIN_PW_PY, mode, user, pw], cwd="/code",
                         capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL)
    ok = out.stdout.strip().splitlines()[-1:] == ["OK"]
    if not ok: log(f"password write ({mode} {user}) failed:", (out.stdout + out.stderr)[-400:])
    return ok
  except Exception as e:
    log("password write error:", e); return False

def strong_tmp():
    return "Jx" + secrets.token_hex(8) + "Aa9!Zz7"

TOKEN_PY = """
import asyncio
from app.db.base import GetDB
from app.db.crud.admin import get_owner
from app.utils.jwt import create_admin_token
async def main():
    async with GetDB() as db:
        o = await get_owner(db)
        if o is None:
            print("NOOWNER"); return
        try:   # new PasarGuard: DB admin tokens are bound to the password hash
            tok = await create_admin_token(o.id, o.username, o.hashed_password)
        except TypeError:   # older panel versions take only (id, username)
            tok = await create_admin_token(o.id, o.username)
        print("TOKEN=" + tok)
asyncio.run(main())
"""

def owner_token():
    out = subprocess.run([sys.executable, "-c", TOKEN_PY], cwd="/code", capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    for line in out.stdout.splitlines():
        if line.startswith("TOKEN="): return line[6:].strip()
        if line.strip() == "NOOWNER": return None
    log("token failed:", (out.stdout + out.stderr)[-400:]); return None


OWNER_USER_PY = """
import asyncio
from app.db.base import GetDB
from app.db.crud.admin import get_owner
async def main():
    async with GetDB() as db:
        o = await get_owner(db)
        print("USER=" + (o.username if o else ""))
asyncio.run(main())
"""

def owner_username():
    try:
        out = subprocess.run([sys.executable, "-c", OWNER_USER_PY], cwd="/code",
                             capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        for line in out.stdout.splitlines():
            if line.startswith("USER="): return line[5:].strip()
    except Exception as e:
        log("owner username check failed:", e)
    return ""

MARKER = f"{DATA}/.owner_initialized"
RESELLER_MARKER = f"{DATA}/.reseller_initialized"

def ensure_owner():
    """First boot: owner = Admin/Admin. After that the password is YOURS: change it in the panel
    or with the owner key (API Keys page). Bootstrap never touches it again."""
    fresh = False
    try: _has_owner = owner_token() is not None
    except Exception as e: log("owner token check:", e); _has_owner = True
    if not _has_owner:
        try: code, res = req("POST", "/api/setup/owner", {"key": temp_key(), "username": "jinxowner", "password": strong_tmp()}, token=None)
        except Exception as e: log("owner create error:", e); code, res = 0, str(e)
        if code not in (200, 201, 409): log(f"owner create failed {code}: {res}")
        fresh = code in (200, 201)     # owner created right now = truly first boot
        if fresh and os.path.exists(MARKER): os.remove(MARKER)
    # jinxowner = bootstrap temp account: init never finished, even if an
    # older boot already wrote the marker. Always finish it to Admin/Admin.
    # Existing DB: marker may exist and username may already be Admin while
    # the password is still the unknown bootstrap temp (or init died midway),
    # so Admin/Admin fails forever. If owner is still a default name
    # (jinxowner/Admin) and Admin/Admin does not actually log in, force-reset
    # it every boot until verified. Renamed owner = user's own, untouched.
    _uname0 = owner_username()
    _default_broken = _uname0 in ("jinxowner", USER) and not _login_works(USER, PASS)
    if not os.path.exists(MARKER) or _default_broken:
        # Init never completed (fresh owner, or an earlier boot created the
        # owner with the temporary strong password and died before writing
        # Admin/Admin — then Admin/Admin login failed forever). Only reset
        # when the owner is still the bootstrap account (jinxowner/Admin);
        # a renamed owner is the user's own and is never touched.
        uname = owner_username()
        if fresh or uname in ("jinxowner", USER):
            for _ in range(3):
                if write_password("owner", USER, PASS) and _login_works(USER, PASS):
                    open(MARKER, "w").write(str(int(time.time())))
                    log("owner ready:", USER, "/", PASS, "(first boot only - change it now)")
                    break
                time.sleep(2)
            else:
                log("owner Admin/Admin write NOT verified; will retry next boot")
        else:
            open(MARKER, "w").write(str(int(time.time())))
            log("existing owner kept as-is (password untouched)")

def print_owner_key():
    # security: the owner key is NEVER printed to logs (anyone with log access could take the panel).
    # The owner issues a fresh 5-minute key inside the panel (API Keys > Owner security) when needed.
    log("owner key: issue it inside the panel (API Keys > Owner security); keys are never written to logs")

def login():
    global TOKEN
    for _round in range(20):
        try: ensure_owner()
        except Exception as e: log("ensure_owner retry:", e)
        for _ in range(10):
            try: tok = owner_token()
            except Exception as e: log("owner token retry:", e); tok = None
            if tok:
                TOKEN = tok; return
            time.sleep(2)
    raise RuntimeError("could not get an owner token")

def inbound(tag, proto, port, net, path):
    path = "/" + (path or "").lstrip("/")
    # tcpNoDelay: no Nagle batching between nginx and the core (lower first-byte delay)
    stream = {"network": net, "security": "none", "sockopt": {"tcpNoDelay": True}}
    if net == "ws": stream["wsSettings"] = {"path": path, "heartbeatPeriod": 30}   # keeps mobile connections alive
    elif net == "httpupgrade": stream["httpupgradeSettings"] = {"path": path}
    elif net == "xhttp": stream["xhttpSettings"] = {"path": path, "mode": "auto"}
    settings = {"clients": []}
    if proto == "vless": settings["decryption"] = "none"
    return {"tag": tag, "listen": "127.0.0.1", "port": port, "protocol": proto,
            "settings": settings, "streamSettings": stream,
            "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"], "routeOnly": True}}

# speed-test addresses that apps use for "ping" (real delay). They are answered right here on the server
# (local nginx, port 8099) instead of going out to Google/Cloudflare, so the delay shown is only phone <-> server.
PING_DOMAINS = ["full:www.gstatic.com", "full:connectivitycheck.gstatic.com", "full:www.google.com",
                "full:clients3.google.com", "full:connectivitycheck.android.com", "full:cp.cloudflare.com"]

CORE_CONFIG = {
    "log": {"loglevel": "warning"},
    # plain UDP DNS (no TLS handshake on the first lookup), IPv4 only, answers are cached by the core
    "dns": {"servers": ["1.1.1.1", "8.8.8.8", "localhost"], "queryStrategy": "UseIPv4"},
    "inbounds": [inbound(*i[:5]) for i in INBOUNDS + IP_INBOUNDS],
    "outbounds": [
        {"protocol": "freedom", "tag": "DIRECT", "settings": {"domainStrategy": "UseIPv4"},
         "streamSettings": {"sockopt": {"tcpNoDelay": True, "tcpKeepAliveIdle": 30, "tcpKeepAliveInterval": 15}}},
        {"protocol": "blackhole", "tag": "BLOCK"},
        {"protocol": "freedom", "tag": "PING", "settings": {"redirect": "127.0.0.1:8099"}},
    ],
    # AsIs: no extra DNS lookup per connection just to check the rules (faster first byte)
    "routing": {"domainStrategy": "AsIs", "rules": [
        {"type": "field", "domain": PING_DOMAINS, "port": "80", "outboundTag": "PING"},
        {"type": "field", "ip": ["geoip:private"], "outboundTag": "BLOCK"},
        {"type": "field", "protocol": ["bittorrent"], "outboundTag": "BLOCK"},
        # QUIC (UDP 443) is slow inside a WebSocket tunnel: blocking it makes YouTube/Instagram/browsers
        # switch to normal TCP right away, which is much faster here
        {"type": "field", "network": "udp", "port": "443", "outboundTag": "BLOCK"},
    ]},
    # patient on weak mobile networks, but closes dead connections so memory stays free
    "policy": {"levels": {"0": {"handshake": 4, "connIdle": 300, "uplinkOnly": 2, "downlinkOnly": 5, "bufferSize": 512}}},
}

def ensure_core():
    cores = as_list(must("GET", "/api/cores"), "cores")
    for c in cores:
        if c.get("name") in (CORE_NAME, "jinx-core"):
            if c.get("name") == CORE_NAME and c.get("config") == CORE_CONFIG:
                log("core ok (unchanged)", c["id"]); return c["id"]
            body = {"name": CORE_NAME, "config": CORE_CONFIG, "exclude_inbound_tags": [], "fallbacks_inbound_tags": []}
            code, res = req("PUT", f"/api/core/{c['id']}?restart_nodes=true", body)
            if code not in (200, 201):  # node may still be starting: save config without restart
                code, res = req("PUT", f"/api/core/{c['id']}?restart_nodes=false", body)
            log("core updated" if code in (200, 201) else f"core update failed {code}: {res}", c["id"])
            return c["id"]
    c = must("POST", "/api/core", {"name": CORE_NAME, "config": CORE_CONFIG,
                                    "exclude_inbound_tags": [], "fallbacks_inbound_tags": []})
    log("core created", c["id"]); return c["id"]

def _node_body(name, address, port, core_id):
    return {"name": name, "address": address, "port": int(port), "usage_coefficient": 1,
            "connection_type": "grpc", "server_ca": open(f"{DATA}/node-certs/cert.pem").read().strip(),
            "keep_alive": 60, "core_config_id": core_id, "api_key": open(f"{DATA}/node_api_key").read().strip()}

def _upsert_node(name, body, aliases=()):
    for n in as_list(must("GET", "/api/nodes"), "nodes"):
        if n.get("name") in (name,) + tuple(aliases):
            same = all(n.get(k) == body[k] for k in ("name", "address", "port", "core_config_id"))
            if not same or n.get("server_ca", body["server_ca"]) != body["server_ca"]:
                must("PUT", f"/api/node/{n['id']}", body); return "updated"
            return "ok"
    must("POST", "/api/node", body); return "created"

def ensure_node(core_id):
    log("node", _upsert_node(NODE_NAME, _node_body(NODE_NAME, "127.0.0.1", 62050, core_id), ("jinx-local",)))

def clean_ip_on():
    try:
        import cleanip
        g = cleanip.load("global") or {}
        return bool(g.get("ips")) and bool(IP_INBOUNDS)
    except Exception: return False

def ensure_groups():
    """♛ Royal and ◆ Prime both carry ALL 14 inbounds, so every subscription (either plan)
    shows the same 30 configs (20 main + 10 Shield); the plans differ by template volume/days, not configs.
    ◈ Phantom -> the 7 clean IP twins (created by itself as soon as the owner saves a clean IP list).
    Old names are renamed in place and tags are widened in place, so existing users keep their group
    and simply gain the new configs on upgrade."""
    all_tags = [i[0] for i in INBOUNDS]
    want = {"pro": (PRO_GROUP, all_tags),
            "std": (STD_GROUP, all_tags)}
    groups = as_list(must("GET", "/api/groups"), "groups")
    by_name = {g.get("name"): g for g in groups}
    if IP_GROUP in by_name or clean_ip_on():
        want["ip"] = (IP_GROUP, [i[0] for i in IP_INBOUNDS])
    ids = {}
    for key, (name, tags) in want.items():
        g = by_name.get(name)
        if not g:
            for old in OLD_NAMES.get(key, ()):
                if old in by_name: g = by_name[old]; break
        if g:
            if g.get("name") != name or sorted(g.get("inbound_tags") or []) != sorted(tags):
                must("PUT", f"/api/group/{g['id']}", {"name": name, "inbound_tags": tags})
                log("group ready:", name if g.get("name") == name else f"{g.get('name')} -> {name}")
            ids[key] = g["id"]
        else:
            if not tags: continue
            g = must("POST", "/api/group", {"name": name, "inbound_tags": tags}); ids[key] = g["id"]
            log("group created:", name, f"({len(tags)} config)")
    return ids

# ---------------- extra locations (other Railway regions running this repo with JINX_MODE=node) ----------------
NODES_FILE = f"{DATA}/locations.json"
SECRET_FILE = f"{DATA}/node_join_secret"
STALE = 3 * DAY       # a location that has not checked in for 3 days is hidden from subscriptions

def join_secret():
    if not os.path.exists(SECRET_FILE):
        open(SECRET_FILE, "w").write(secrets.token_urlsafe(24))
        try: os.chmod(SECRET_FILE, 0o600)
        except Exception: pass
    return open(SECRET_FILE).read().strip()

def rotate_join_secret():
    """new join secret: every previously copied join code stops working at once.
    Locations must be given the fresh code (their check-ins are refused until then)."""
    open(SECRET_FILE + ".tmp", "w").write(secrets.token_urlsafe(24))
    os.replace(SECRET_FILE + ".tmp", SECRET_FILE)
    try: os.chmod(SECRET_FILE, 0o600)
    except Exception: pass

def load_locations():
    try:
        with open(NODES_FILE, encoding="utf-8") as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception: return {}

def save_locations(d):
    tmp = NODES_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, NODES_FILE)

def node_code():
    """one string that turns a new Railway service in any region into a location of this panel"""
    dom = get_domain()
    if not dom: raise ValueError("اول برای پنل دامنه بساز (Generate Domain)")
    payload = {"v": 1, "panel": dom, "iat": int(time.time()), "secret": join_secret(),
               "api_key": open(f"{DATA}/node_api_key").read().strip(),
               "cert": open(f"{DATA}/node-certs/cert.pem").read().strip(),
               "key": open(f"{DATA}/node-certs/key.pem").read().strip(),
               "paths": json.load(open(f"{DATA}/paths.json"))}
    return "JX1." + base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")

def node_name(nid):
    return "JinX-Loc-" + hashlib.sha1(nid.encode()).hexdigest()[:6]

def ensure_locations():
    if not CORE_ID: return
    locs = load_locations(); now = time.time()
    for nid, n in locs.items():
        if now - n.get("last", 0) > STALE: continue
        try:
            st = _upsert_node(node_name(nid), _node_body(node_name(nid), n["tcp_host"], n["tcp_port"], CORE_ID))
            if st != "ok": log(f"location {n.get('flag','')} {n.get('loc','')} node {st}")
        except Exception as e: log("location node:", e)

QUIET = {}

def _norm(v):
    """compare host fields the same way whether the API returns a string, a list or an enum"""
    if isinstance(v, list): return [str(x).lower() for x in v]
    if v is None: return None
    if isinstance(v, bool): return v
    return [str(v).lower()] if isinstance(v, str) and "," not in v else str(v).lower()

def _addr(h):
    a = h.get("address")
    if isinstance(a, list): a = a[0] if a else ""
    return str(a or "").lower()

SHIELD_OFF = {}   # set when this panel version does not accept fragment settings: then only normal configs

def _differs(cur, want):
    """dicts (fragment settings): only the keys we set count, extra keys the panel adds are fine"""
    if isinstance(want, dict):
        if not isinstance(cur, dict): return True
        return any(_differs(cur.get(k), v) for k, v in want.items())
    return _norm(cur) != _norm(want)

def _is_shield(h):
    return SHIELD_MARK in str(h.get("remark") or "")

def _put_shield(existing, tag, d, body):
    """create/update one Shield host; if the panel refuses the fragment field, switch Shield off (no errors, no loop)"""
    mine = [h for h in existing if h.get("inbound_tag") == tag and _addr(h) == d and _is_shield(h)]
    for extra in mine[1:]: req("DELETE", f"/api/host/{extra['id']}")
    if mine:
        cur = mine[0]
        if not any(_differs(cur.get(k), v) for k, v in body.items()): return 0
        code, res = req("PUT", f"/api/host/{cur['id']}", {**body, "id": cur["id"]})
    else:
        code, res = req("POST", "/api/host/", body)
    if code in (200, 201): return 1
    if code not in (400, 422): return 0          # panel busy / restarting: try again next round
    SHIELD_OFF["v"] = True
    log("Shield configs skipped: this panel version does not take fragment settings", code)
    if mine: req("DELETE", f"/api/host/{mine[0]['id']}")
    return 0

def ensure_hosts():
    """one host per config per location. Never skipped forever: as soon as a domain is known, configs appear."""
    dom = get_domain()
    places = []                                    # (domain, flag, name, enabled)
    if dom: places.append((dom, MY_LOC[0], MY_LOC[1], True))
    now = time.time()
    for nid, n in sorted(load_locations().items(), key=lambda x: x[1].get("added", 0)):
        d = _valid_domain(n.get("domain"))
        if d and d != dom: places.append((d, n.get("flag", "🌐"), n.get("loc", "سرور"), now - n.get("last", 0) <= STALE))
    if not places:
        if not QUIET.get("nodom"):
            log("WAITING for a domain: Settings > Networking > Generate Domain (port 8080), or just open the panel once")
            QUIET["nodom"] = True
        return
    QUIET["nodom"] = False
    multi = len(places) > 1
    title = get_title()
    existing = as_list(must("GET", "/api/hosts"), "hosts")
    wanted, changed, prio = set(), 0, 0
    for li, (d, flag, loc, on) in enumerate(places):
        for idx, (tag, proto, port, net, path, fp, name, grp) in enumerate(INBOUNDS):
            prio += 1
            wanted.add((tag, d))
            remark = f"{flag} {name} · {loc} | {title}" if multi or flag != "🌐" else f"{name} | {title}"
            body = {"remark": remark, "allowinsecure": False, "address": [d], "inbound_tag": tag,
                    "port": 443, "sni": [d], "host": [d], "path": path + EARLY_DATA, "security": "tls",
                    "alpn": ["http/1.1"], "fingerprint": fp, "priority": prio, "is_disabled": not on}
            mine = [h for h in existing if h.get("inbound_tag") == tag and _addr(h) == d and not _is_shield(h)]
            if mine:
                cur = mine[0]
                if any(_norm(cur.get(k)) != _norm(v) for k, v in body.items()):
                    must("PUT", f"/api/host/{cur['id']}", {**body, "id": cur["id"]}); changed += 1
                for extra in mine[1:]:
                    req("DELETE", f"/api/host/{extra['id']}")
            else:
                must("POST", "/api/host/", body); changed += 1
        for tag, proto, port, net, path, fp, name, grp in INBOUNDS:   # Shield twins (fragment), after the normal ones
            if tag not in SHIELD or SHIELD_OFF.get("v"): continue
            prio += 1
            sname = SHIELD[tag]
            remark = f"{flag} {sname} · {loc} | {title}" if multi or flag != "🌐" else f"{sname} | {title}"
            body = {"remark": remark, "allowinsecure": False, "address": [d], "inbound_tag": tag,
                    "port": 443, "sni": [d], "host": [d], "path": path + EARLY_DATA, "security": "tls",
                    "alpn": ["http/1.1"], "fingerprint": "chrome", "priority": prio, "is_disabled": not on,
                    "fragment_settings": FRAGMENT}
            changed += _put_shield(existing, tag, d, body)
    # clean IP group: the 7 twins, one host per IP (address = IP, SNI/Host = panel domain)
    try:
        import cleanip
        g = cleanip.load("global") or {}
    except Exception: g = {}
    if dom and g.get("ips") and IP_INBOUNDS:
        per = max(1, min(10, int(g.get("per") or 2)))
        alive = {p[0] for p in places}
        for n, x in enumerate(g["ips"][:per], 1):
            use = x.get("dom") if x.get("dom") in alive else dom          # IP in a country where we have a location -> that location
            fl = cleanip.flag(x.get("cc")); cname = x.get("fa") or ""
            for idx, (tag, proto, port, net, path, fp, name, grp) in enumerate(IP_INBOUNDS):
                prio += 1
                wanted.add((tag, x["ip"].lower()))
                remark = f"{fl + ' ' if fl else ''}◈ {name}{' · ' + cname if cname else ''} · IP{n} | {title}"
                body = {"remark": remark, "allowinsecure": False, "address": [x["ip"]], "inbound_tag": tag,
                        "port": int(x["port"]), "sni": [use], "host": [use], "path": path + EARLY_DATA, "security": "tls",
                        "alpn": ["http/1.1"], "fingerprint": fp, "priority": prio, "is_disabled": False}
                mine = [h for h in existing if h.get("inbound_tag") == tag and _addr(h) == x["ip"].lower()]
                if mine:
                    if any(_norm(mine[0].get(k)) != _norm(v) for k, v in body.items()):
                        must("PUT", f"/api/host/{mine[0]['id']}", {**body, "id": mine[0]["id"]}); changed += 1
                    for extra in mine[1:]: req("DELETE", f"/api/host/{extra['id']}")
                else:
                    must("POST", "/api/host/", body); changed += 1
    for h in existing:   # hosts of old domains / removed locations / auto-created ones: our tags only
        if str(h.get("inbound_tag") or "").startswith("JX-") and ((h.get("inbound_tag"), _addr(h)) not in wanted
                or (_is_shield(h) and (SHIELD_OFF.get("v") or h.get("inbound_tag") not in SHIELD))):
            req("DELETE", f"/api/host/{h['id']}"); changed += 1
    if changed or not QUIET.get("hosts"):
        log(f"{(len(INBOUNDS) + (0 if SHIELD_OFF.get('v') else len(SHIELD))) * len(places)} configs ready in {len(places)} location(s):", ", ".join(p[0] for p in places))
        QUIET["hosts"] = True
    if dom and QUIET.get("settings_for") != f"{dom}|{title}":
        ensure_settings(dom)

def ensure_settings(dom=None):
    dom = dom or get_domain()
    if not dom: return
    code, s = req("GET", "/api/settings")
    if code != 200 or not isinstance(s, dict) or "subscription" not in s:
        log("settings endpoint not as expected, skipped"); return
    sub = s["subscription"]
    title = get_title()
    want = {"url_prefix": f"https://{dom}", "profile_title": title, "update_interval": 12}
    # v1.0: so V2Ray apps show everything on the subscription (name, support,
    # channel, web page) next to the volume/expiry PasarGuard already sends in
    # Subscription-Userinfo. Only keys this PasarGuard version already exposes
    # are set, so an older panel never rejects the whole settings update.
    extra = {"support_url": "https://t.me/Super_Jinx",
             "profile_web_page_url": "https://t.me/Super_Jinx",
             "web_page_url": "https://t.me/Super_Jinx",
             "announce": "https://t.me/Super_Jinx"}   # Announcement in V2Ray apps: only the channel link
    want.update({k: v for k, v in extra.items() if k in sub})
    if all(sub.get(k) == v for k, v in want.items()):
        QUIET["settings_for"] = f"{dom}|{title}"; return
    sub.update(want)
    code, res = req("PUT", "/api/settings", {"subscription": sub})
    if code in (200, 201): QUIET["settings_for"] = f"{dom}|{title}"
    log("subscription settings", "ok" if code in (200, 201) else f"skipped ({code})")

RESELLER_ROLE = "نماینده"

def ensure_reseller_role(gids):
    """Reseller role: manages only its own users, must use the ready-made templates."""
    own = {"scope": 1}
    role = {
        "name": RESELLER_ROLE,
        "permissions": {
            "users": {"create": own, "read": own, "read_simple": own, "update": own, "delete": own,
                      "reset_usage": own, "revoke_sub": own, "activate_next_plan": own},
            "templates": {"read": True, "read_simple": True},
            "groups": {"read_simple": True},
            "system": {"read": True},
            "settings": {"read_general": True},
        },
        "access": {"require_template": True, "allowed_group_ids": sorted(gids.values())},
        "disabled_when_limited": True,
    }
    base = "/api/admin-role"
    code, res = req("GET", base + "s")
    if code != 200: log("reseller role endpoint not found, skipped"); return
    mine = [r for r in as_list(res, "roles") if r.get("name") == RESELLER_ROLE]
    if mine:
        acc = mine[0].get("access") or {}
        if sorted(acc.get("allowed_group_ids") or []) != role["access"]["allowed_group_ids"] \
                or acc.get("require_template") is not True:
            req("PUT", f"{base}/{mine[0]['id']}", {"access": role["access"]})
        log("reseller role ready"); return
    code, res = req("POST", base, role)
    log("reseller role created" if code in (200, 201) else f"reseller role failed {code}: {res}")

def role_id_by_name(name):
    code, res = req("GET", "/api/admin-roles")
    for r in as_list(res, "roles") if code == 200 else []:
        if r.get("name") == name: return r["id"]
    return None

def ensure_demo_reseller():
    """A ready reseller account (like the reseller panels): 50 GB quota, own users only."""
    if os.getenv("DEMO_RESELLER", "on").lower() in ("off", "false", "0", "no"):
        return
    if os.path.exists(RESELLER_MARKER): return      # created once; deleting it in the panel is respected
    rid = role_id_by_name(RESELLER_ROLE)
    if not rid: log("demo reseller skipped (no role)"); return
    code, _ = req("POST", "/api/admin/token", {"username": RESELLER_USER, "password": RESELLER_PASS}, form=True, token=None)
    if code == 200: open(RESELLER_MARKER, "w").write("1"); return
    code, res = req("POST", "/api/admin", {"username": RESELLER_USER, "password": strong_tmp(),
                                           "role_id": rid, "data_limit": RESELLER_GB * GB,
                                           "profile_title": get_title()})
    if code in (200, 201):
        if write_password("user", RESELLER_USER, RESELLER_PASS):
            open(RESELLER_MARKER, "w").write("1"); log("demo reseller ready:", RESELLER_USER)
    elif code == 409:
        open(RESELLER_MARKER, "w").write("1")   # already exists with its own password
    else:
        log(f"demo reseller failed {code}: {res}")

def ensure_templates(gids):
    have = {t.get("name"): t for t in as_list(must("GET", "/api/user_templates"), "templates")}
    for name, gb, days, grps, old in TEMPLATES:
        if any(g not in gids for g in grps): continue          # Phantom templates wait for the clean IP group
        gid = [gids[g] for g in grps]
        body = {"name": name, "data_limit": gb * GB, "expire_duration": days * DAY, "group_ids": gid,
                "status": "active", "data_limit_reset_strategy": "no_reset"}
        cur = have.get(name) or (have.get(old) if old else None)
        if cur:
            if cur.get("name") != name or sorted(cur.get("group_ids") or []) != sorted(gid):
                req("PUT", f"/api/user_template/{cur['id']}", body)
        else:
            must("POST", "/api/user_template", body)
    log("user templates ready")

def remove_demo_user():
    """Users list starts EMPTY. Removes the old auto-created test user from earlier versions (only that one)."""
    code, u = req("GET", f"/api/user/{FIRST_USER}")
    if code == 200 and isinstance(u, dict) and (u.get("note") or "") == "auto-created":
        c, _ = req("DELETE", f"/api/user/{FIRST_USER}")
        log("removed old test user", FIRST_USER) if c in (200, 204) else log(f"could not remove {FIRST_USER}: {c}")

def attach_orphans(gids):
    """Users created in the panel without a group get the 30 configs automatically."""
    code, res = req("GET", "/api/users?no_group=true&limit=200")
    if code == 401:
        login(); code, res = req("GET", "/api/users?no_group=true&limit=200")
    if code != 200: return
    for u in as_list(res, "users"):
        if u.get("group_ids"): continue
        c, r = req("PUT", f"/api/user/{u['username']}", {"group_ids": [gids["std"]]})
        log(f"no group picked for {u['username']} -> {STD_GROUP}" if c == 200 else f"attach {u['username']} failed {c}: {r}")

def heal_node(state):
    """Self-healing: if a core (local or a location) is not connected twice in a row, reconnect it."""
    code, res = req("GET", "/api/nodes")
    if code == 401: login(); code, res = req("GET", "/api/nodes")
    if code != 200: return
    for n in as_list(res, "nodes"):
        name = n.get("name") or ""
        if name != NODE_NAME and not name.startswith("JinX-Loc-"): continue
        st = str(n.get("status") or "")
        if st in ("connected", "disabled"):
            state[name] = 0; continue
        state[name] = state.get(name, 0) + 1
        if state[name] >= 2:
            log(f"{name} status '{st}' -> auto-reconnect")
            c, _ = req("POST", f"/api/node/{n['id']}/reconnect")
            if c not in (200, 204):
                if name == NODE_NAME:
                    c, _ = req("POST", f"/api/core/{n.get('core_config_id')}/restart")
                if c not in (200, 204):   # re-saving the node makes the panel connect again
                    try:
                        if name == NODE_NAME: body = _node_body(NODE_NAME, "127.0.0.1", 62050, n.get("core_config_id"))
                        else: body = _node_body(name, n.get("address"), n.get("port"), n.get("core_config_id"))
                        must("PUT", f"/api/node/{n['id']}", body)
                    except Exception as e: log("node reconnect failed:", e)
            state[name] = 0

def ip_places():
    """other live locations for the clean IP matcher: [(domain, country code, flag, name)]"""
    out, now, dom = [], time.time(), get_domain()
    for nid, n in load_locations().items():
        d = _valid_domain(n.get("domain"))
        if d and d != dom and now - n.get("last", 0) <= STALE:
            out.append((d, cleanip.cc_of_flag(n.get("flag")), n.get("flag", ""), n.get("loc", "")))
    return out

def apply_clean_ip():
    """owner saved / removed the clean IP list: group, templates, reseller access and hosts follow right away"""
    with SETUP_LOCK:
      try:
        new = ensure_groups()
        fresh = set(new) - set(GIDS); GIDS.update(new)
        if fresh: ensure_templates(GIDS); ensure_reseller_role(GIDS)
        ensure_hosts()
      except Exception as e: log("clean IP apply:", e)

def apply_title():
    """owner saved/reset the subscription group name: hosts + settings follow right away, no restart"""
    with SETUP_LOCK:
        try: ensure_hosts(); ensure_settings()
        except Exception as e: log("title apply:", e)

def watch(gids):
    log("watcher on: auto-attach users, self-heal cores, live domain, locations, settings")
    state, i = {}, 0
    def regroup():
        new = ensure_groups()
        if new:
            fresh = set(new) - set(gids)
            gids.update(new)
            if fresh:     # the clean IP group just appeared: templates + reseller access follow
                step("templates", ensure_templates, gids); step("reseller role", ensure_reseller_role, gids)
    while True:
        for job, every in ((lambda: attach_orphans(gids), 1), (ensure_locations, 2), (ensure_hosts, 1),
                           (lambda: heal_node(state), 4), (regroup, 4), (tune_db, 240)):
            if i % every == 0:
                try:
                    with SETUP_LOCK: job()
                except Exception as e: log("self-heal:", e)
        i += 1
        time.sleep(15)

# ---------------- owner key service (used by the golden owner card on the "API Keys" page) ----------------
# POST /jinx/key        -> 5-minute one-use key              {key, ttl, recent}
# POST /jinx/password   -> change owner password directly    {ok, recent}
# POST /jinx/history    -> last owner-access events          {recent}
# POST /jinx/locations  -> locations + join code (owner)     {code, here, locations}
# POST /jinx/title      -> subscription group name (owner)    {title, default, custom}
# POST /jinx/node-join  -> called by location services (secret, no owner login)
# POST /jinx/ip/{get,test,job,save,clear} -> clean IP lists (token = personal, owner = for everyone)
# GET  /jinx-sub/<token> -> /sub/<token>/jx-ip : the subscription with clean IP configs
# auth: the panel login token (Bearer) or {"username","password"} of the owner
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
SETUP_LOCK = threading.RLock()   # watcher and "owner saved IPs" never build groups / configs at the same time
_attempts = {}
def _prune_attempts(now):
    if len(_attempts) > 2000:      # many IPs guessing: keep memory bounded
        for k in [k for k, v in _attempts.items() if not v or now - v[-1] >= 600]:
            _attempts.pop(k, None)
_HIST_LOCK = threading.Lock()
_LOC_LOCK = threading.Lock()
HIST_FILE = f"{DATA}/owner_access.json"

def _history():
    try:
        with open(HIST_FILE, encoding="utf-8") as f: return json.load(f)[-8:]
    except Exception: return []

def _remember(kind, ip, by):
    with _HIST_LOCK:
        h = _history() + [{"t": int(time.time()), "kind": kind, "ip": ip, "by": by}]
        try:
            with open(HIST_FILE + ".tmp", "w", encoding="utf-8") as f: f.write(json.dumps(h[-8:], ensure_ascii=False))
            os.replace(HIST_FILE + ".tmp", HIST_FILE)
        except Exception as e: log("history save failed:", e)
        return h[-8:]

def _client_ip(h, fallback):
    # behind Cloudflare the real visitor IP arrives in CF-Connecting-IP (set by Cloudflare itself)
    cf = (h.get("CF-Connecting-IP") or "").strip()
    if cf: return cf[:45]
    # chain = [what the phone sent..., real phone IP (added by Railway's edge), edge IP (added by our nginx)]
    # the entry before the last one cannot be faked by the phone, so limits cannot be dodged with a fake header
    xff = [x.strip() for x in (h.get("X-Forwarded-For") or "").split(",") if x.strip()]
    real = xff[-2] if len(xff) >= 2 else (xff[0] if xff else "")
    return (real or h.get("X-Real-IP") or fallback or "?")[:45]

def _fa(n): return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def _hide_ip(ip):
    if ":" in ip: return ip.split(":")[0] + ":…"
    p = ip.split("."); return ".".join(p[:2] + ["*", "*"]) if len(p) == 4 else ip

def _node_status():
    code, res = req("GET", "/api/nodes")
    return {n.get("name"): str(n.get("status") or "") for n in as_list(res, "nodes")} if code == 200 else {}


# ---------------- FineVPN-parity owner tools: activity log, live stats, backup/restore ----------------
ACT_FILE = f"{DATA}/activity.json"
_ACT_LOCK = threading.Lock()
def _activity(kind, msg, by="owner", ip=""):
    with _ACT_LOCK:
        try: items = json.load(open(ACT_FILE, encoding="utf-8"))
        except Exception: items = []
        items = (items + [{"t": int(time.time()), "kind": kind, "msg": str(msg)[:200], "by": by, "ip": _hide_ip(ip) if ip else ""}])[-200:]
        try:
            with open(ACT_FILE + ".tmp", "w", encoding="utf-8") as f: f.write(json.dumps(items, ensure_ascii=False))
            os.replace(ACT_FILE + ".tmp", ACT_FILE)
        except Exception as e: log("activity save failed:", e)
        return items

def _guard_status():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8101/jx-status", timeout=3) as r:
            return json.loads(r.read().decode())
    except Exception:
        return {}

_STATS_CACHE = {"t": 0, "v": None}
def _live_stats():
    if _STATS_CACHE["v"] is not None and time.time() - _STATS_CACHE["t"] < 4:
        return _STATS_CACHE["v"]
    out = _live_stats_fresh()
    _STATS_CACHE.update(t=time.time(), v=out)
    return out

def _live_stats_fresh():
    out = {"uptime_s": int(time.time() - BOOT_T), "domain": get_domain(), "title": get_title(),
           "locations": len(load_locations()), "guard": _guard_status()}
    try:
        code, sysinfo = req("GET", "/api/system")
        if code == 200 and isinstance(sysinfo, dict):
            out["system"] = {k: sysinfo.get(k) for k in ("version", "mem_total", "mem_used", "cpu_cores", "cpu_usage",
                             "total_user", "users_active", "incoming_bandwidth", "outgoing_bandwidth",
                             "incoming_bandwidth_speed", "outgoing_bandwidth_speed") if k in sysinfo}
    except Exception as e: log("stats system:", e)
    users = []
    try:
        code, res = req("GET", "/api/users?limit=1000&offset=0")
        if code == 401: login(); code, res = req("GET", "/api/users?limit=1000&offset=0")
        users = as_list(res, "users") if code == 200 else []
    except Exception as e: log("stats users:", e)
    now = time.time()
    def _ts(v):
        try:
            if isinstance(v, (int, float)): return float(v)
            return time.mktime(time.strptime(str(v)[:19], "%Y-%m-%dT%H:%M:%S"))
        except Exception: return 0
    out["users"] = {
        "total": len(users),
        "active": sum(1 for u in users if str(u.get("status") or "").lower() == "active"),
        "online": sum(1 for u in users if now - _ts(u.get("online_at")) < 180),
        "used_traffic": sum(int(u.get("used_traffic") or 0) for u in users),
        "data_limit": sum(int(u.get("data_limit") or 0) for u in users),
    }
    try:
        du = shutil.disk_usage(DATA)
        out["disk"] = {"total": du.total, "used": du.used, "free": du.free}
    except Exception: pass
    try: out["load"] = [round(x, 2) for x in os.getloadavg()]
    except Exception: pass
    try:
        g = cleanip.load("global") or {}
        out["clean_ips"] = len(g.get("ips") or [])
    except Exception: out["clean_ips"] = 0
    out["nodes"] = _node_status()
    return out

BACKUP_DIR = f"{DATA}/backups"
_BK_RE = re.compile(r"^jinx-[0-9]{8}-[0-9]{6}\.tar\.gz$")
def _backup_list():
    try: names = sorted(os.listdir(BACKUP_DIR), reverse=True)
    except Exception: names = []
    out = []
    for n in names:
        if _BK_RE.match(n) or re.match(r"^db-[0-9]{8}-[0-9]{4}\.sqlite3$", n):
            p = os.path.join(BACKUP_DIR, n)
            try: out.append({"name": n, "size": os.path.getsize(p), "t": int(os.path.getmtime(p))})
            except Exception: pass
    return out[:20]

def _make_backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    try: os.chmod(BACKUP_DIR, 0o700)   # archives hold the db + keys
    except Exception: pass
    try:  # fold the WAL into the db file so the archive is consistent
        import sqlite3
        con = sqlite3.connect(f"{DATA}/db.sqlite3", timeout=30)
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)"); con.close()
    except Exception as e: log("backup checkpoint:", e)
    name = "jinx-" + time.strftime("%Y%m%d-%H%M%S") + ".tar.gz"
    path = os.path.join(BACKUP_DIR, name)
    with tarfile.open(path + ".tmp", "w:gz") as tar:
        for root, dirs, files in os.walk(DATA):
            dirs[:] = [d for d in dirs if os.path.join(root, d) != BACKUP_DIR]
            for f in files:
                if f.endswith((".tmp", "-wal", "-shm")): continue
                full = os.path.join(root, f)
                tar.add(full, arcname=os.path.relpath(full, DATA))
    os.replace(path + ".tmp", path)
    try: os.chmod(path, 0o600)
    except Exception: pass
    for old in [b["name"] for b in _backup_list() if _BK_RE.match(b["name"])][10:]:
        try: os.remove(os.path.join(BACKUP_DIR, old))
        except Exception: pass
    return {"name": name, "size": os.path.getsize(path)}

def _restore_backup(raw):
    """Validate then restore a JinX backup archive over DATA. Returns file count."""
    stage = f"{DATA}/.restore-stage"
    shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
    try:
        try: tar = tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz")
        except Exception: raise ValueError("not a gzip archive")
        with tar:
            members = tar.getmembers()
            if not members or len(members) > 5000: raise ValueError("bad archive")
            if sum(max(0, m.size) for m in members) > 1024 ** 3:
                raise ValueError("archive too large when unpacked")
            for m in members:
                parts = m.name.replace("\\", "/").split("/")
                if m.name.startswith("/") or ".." in parts or m.issym() or m.islnk() or m.isdev():
                    raise ValueError("unsafe path in archive")
            if not any(m.name.lstrip("./") == "db.sqlite3" for m in members):
                raise ValueError("not a JinX backup (db.sqlite3 missing)")
            try: tar.extractall(stage, filter="data")
            except TypeError: tar.extractall(stage)   # very old Python: paths already validated above
        _make_backup()  # safety snapshot of the current state first
        count = 0
        for root, dirs, files in os.walk(stage):
            for f in files:
                src = os.path.join(root, f); rel = os.path.relpath(src, stage)
                dst = os.path.join(DATA, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst); count += 1
        return count
    finally:
        shutil.rmtree(stage, ignore_errors=True)

class KeyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"   # keep-alive with nginx
    def log_message(self, *a): pass
    def _send(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        try: self.end_headers(); self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, OSError): pass
    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/jinx-sub/"):
            token = urllib.parse.unquote(path[len("/jinx-sub/"):].strip("/"))
            try: code, hdr, body = cleanip.build_sub(token, self.headers.get("User-Agent", ""))
            except Exception as e: log("clean IP sub:", e); code, hdr, body = 502, {}, b"try again"
            self.send_response(code)
            for k, v in hdr.items(): self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            try: self.end_headers(); self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, OSError): pass
            return
        if path == "/jinx/ready":
            r = dict(READY); r["configs"] = bool(r["configs"] or get_domain())
            if _ready_once() and r["panel"]: r["ready"] = True     # set up before: usable as soon as the panel answers
            r["since"] = int(time.time() - BOOT_T); self._send(200, r); return
        self._send(405, {"detail": "use POST"})

    def _ip(self, path, body, ip):
        """clean IP: personal list (auth = subscription token) or the owner's list for everyone"""
        act = path.rsplit("/", 1)[-1]
        token = str(body.get("token") or "")
        if token:
            if not cleanip.valid_token(token): return self._send(404, {"detail": "لینک اشتراک معتبر نیست"})
            scope = cleanip.scope_of(token)
        else:
            me, bad = self._owner(body, ip)
            if bad: return self._send(bad[0], {"detail": bad[1], **bad[2]})
            scope = "global"
        if act == "get":
            g = cleanip.load("global") or {}
            out = {"mine": cleanip.summary(scope), "domain": get_domain(), "group": IP_GROUP, "title": get_title(),
                   "sample": INBOUNDS[0][6] if INBOUNDS else "Pro", "places": [{"flag": p[2], "loc": p[3], "cc": p[1]} for p in ip_places()],
                   "global": len(g.get("ips") or []) if (scope == "global" or g.get("share", True)) else 0}
            return self._send(200, out)
        if act == "test":
            now = time.time(); hist = [t for t in _attempts.get("ip" + ip, []) if now - t < 600]
            if len(hist) >= 8: return self._send(429, {"detail": "زیاد تست گرفتی، چند دقیقه صبر کن"})
            hist.append(now); _attempts["ip" + ip] = hist
            jid, err = cleanip.start_job(scope, str(body.get("text") or ""))
            if err: return self._send(400, {"detail": err})
            return self._send(200, {"job": jid, "total": cleanip.JOBS[jid]["total"]})
        if act == "job":
            st = cleanip.job_status(scope, str(body.get("job") or ""))
            return self._send(200, st) if st else self._send(404, {"detail": "تست پیدا نشد، دوباره فایل رو بده"})
        if act == "save":
            # only IPs this server really tested OK (latest test of this list, or already in the list) can be saved
            ok = {}
            for j in list(cleanip.JOBS.values()):
                if j["scope"] == scope and j["done"]:
                    for x in j["results"]: ok[(x["ip"], int(x["port"]))] = x
            for x in (cleanip.load(scope) or {}).get("ips", []): ok.setdefault((x["ip"], int(x["port"])), x)
            want = []
            for x in body.get("ips") or []:
                try: k = (str(x.get("ip")), int(x.get("port") or 443))
                except Exception: continue
                if k in ok and ok[k] not in want: want.append(ok[k])
            if not want: return self._send(400, {"detail": "اول آی‌پی‌ها رو تست کن، فقط آی‌پی‌های سالم ذخیره میشن"})
            d = cleanip.save(scope, want, str(body.get("mode") or "both"), body.get("per") or 2,
                             body.get("share") if scope == "global" else None)
            log(f"clean IP list saved ({'owner, for everyone' if scope == 'global' else 'personal'}): {len(d['ips'])} IPs")
            if scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "mine": cleanip.summary(scope), "group": IP_GROUP if scope == "global" else None})
        if act == "remove":
            try: m = cleanip.remove_one(scope, str(body.get("ip") or ""), int(body.get("port") or 443))
            except Exception: return self._send(400, {"detail": "آی‌پی درست نیست"})
            if scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "mine": m})
        if act == "retest":
            now = time.time(); hist = [t for t in _attempts.get("rt" + ip, []) if now - t < 300]
            if len(hist) >= 6: return self._send(429, {"detail": "چند دقیقه صبر کن و دوباره بررسی کن"})
            hist.append(now); _attempts["rt" + ip] = hist
            changed = cleanip.retest(scope, True)
            if changed and scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "changed": changed, "mine": cleanip.summary(scope)})
        if act == "clear":
            cleanip.clear(scope)
            if scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "mine": {"count": 0}})
        return self._send(404, {"detail": "not found"})

    def _owner(self, body, ip):
        """returns (owner_dict, None) or (None, (code, message, extra))"""
        now = time.time(); _prune_attempts(now)
        hist = [t for t in _attempts.get(ip, []) if now - t < 600]; _attempts[ip] = hist
        allf = [t for t in _attempts.get("*", []) if now - t < 600]; _attempts["*"] = allf
        if len(allf) >= 40 and not (self.headers.get("Authorization", "").lower().startswith("bearer ") and not body.get("username")):
            return None, (429, "تلاش اشتباه زیاد بود، ۱۰ دقیقه دیگه امتحان کن", {"wait_min": 10})   # many IPs guessing together
        if len(hist) >= 5:
            wait = int(600 - (now - hist[0])) // 60 + 1
            return None, (429, f"تلاش زیاد بود، {_fa(wait)} دقیقه دیگه امتحان کن", {"wait_min": wait})
        auth = self.headers.get("Authorization", "")
        if auth.lower().startswith("bearer ") and not body.get("username"):
            token = auth[7:].strip()                     # already logged in to the panel
        else:
            u, p = str(body.get("username", ""))[:64], str(body.get("password", ""))[:128]
            if not u or not p: return None, (401, "یوزر و رمز مالک رو وارد کن", {"need_login": True})
            code, res = req_anon("POST", "/api/admin/token", {"username": u, "password": p}, form=True)
            if code != 200:
                hist.append(now); allf.append(now)
                left = max(0, 5 - len(hist))
                return None, (401, "یوزر یا رمز اشتباهه" + (f" ({_fa(left)} تلاش دیگه)" if left else ""), {"left": left, "need_login": True})
            token = res["access_token"]
        code, me = req_anon("GET", "/api/admin", token=token)
        if code != 200: return None, (401, "دوباره وارد پنل شو", {"need_login": True})
        if not ((me or {}).get("role") or {}).get("is_owner"):
            return None, (403, "فقط مالک پنل به این بخش دسترسی داره", {})
        return me, None

    def _title(self, body, who):
        """subscription group name: {} reads it, {title} saves it, {reset} returns to CONFIG_TITLE/default"""
        if body.get("reset"):
            try: os.remove(TITLE_FILE)
            except Exception: pass
            _TITLE_CACHE.clear()
            log("subscription group name reset to default by", who); _activity("title", "اسم گروه ساب به پیش‌فرض برگشت", who)
            threading.Thread(target=apply_title, daemon=True).start()
            return self._send(200, {"ok": True, "title": get_title(), "default": TITLE_DEFAULT, "custom": False})
        if "title" in body:
            name = clean_title(body.get("title"))
            if not 1 <= len(name) <= 64:
                return self._send(400, {"detail": "اسم گروه ساب باید ۱ تا ۶۴ کاراکتر باشه"})
            try:
                with open(TITLE_FILE + ".tmp", "w", encoding="utf-8") as f: f.write(name)
                os.replace(TITLE_FILE + ".tmp", TITLE_FILE)
            except Exception as e:
                log("title save failed:", e)
                return self._send(500, {"detail": "ذخیره نشد، دوباره امتحان کن"})
            _TITLE_CACHE.clear()
            log("subscription group name saved by", who); _activity("title", "اسم گروه ساب عوض شد: " + name, who)
            threading.Thread(target=apply_title, daemon=True).start()
            return self._send(200, {"ok": True, "title": name, "default": TITLE_DEFAULT, "custom": True})
        get_title()
        return self._send(200, {"title": get_title(), "default": TITLE_DEFAULT, "custom": bool(_TITLE_CACHE.get("custom"))})

    def _join(self, body, ip):
        """a location service checks in (every minute). Auth: the secret inside the join code."""
        now = time.time(); hist = [t for t in _attempts.get("j" + ip, []) if now - t < 600]; _attempts["j" + ip] = hist
        if len(hist) >= 10: return self._send(429, {"detail": "too many tries"})
        if not hmac.compare_digest(str(body.get("secret", "")), join_secret()):
            hist.append(now); return self._send(403, {"detail": "wrong code"})
        nid = re.sub(r"[^A-Za-z0-9_.-]", "", str(body.get("id", "")))[:64]
        dom = _valid_domain(body.get("domain"))
        th = _valid_domain(body.get("tcp_host"))
        try: tp = int(body.get("tcp_port"))
        except Exception: tp = 0
        if not nid or not dom or not th or not (0 < tp < 65536):
            return self._send(400, {"detail": "domain (8080) and TCP proxy (62050) are both needed"})
        flag, loc = location(str(body.get("region", ""))[:64], str(body.get("loc", ""))[:40])
        with _LOC_LOCK:
            locs = load_locations(); old = locs.get(nid, {})
            locs[nid] = {"domain": dom, "tcp_host": th, "tcp_port": tp, "flag": flag, "loc": loc,
                         "region": str(body.get("region", ""))[:64], "added": old.get("added", int(now)), "last": int(now)}
            save_locations(locs)
        if not old: log(f"new location joined: {flag} {loc} ({dom})")
        return self._send(200, {"ok": True, "name": f"{flag} {loc}"})

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        is_ip = path.startswith("/jinx/ip/")
        if not is_ip and path not in ("/jinx/key", "/jinx/password", "/jinx/history", "/jinx/locations", "/jinx/title", "/jinx/node-join", "/jinx/stats", "/jinx/activity", "/jinx/backup"):
            return self._send(404, {"detail": "not found"})
        try: body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 100000000 if path == "/jinx/backup" else 700000 if is_ip else 8192)) or b"{}") or {}
        except Exception: body = {}
        if not isinstance(body, dict): body = {}
        ip = _client_ip(self.headers, self.client_address[0])
        if path == "/jinx/node-join": return self._join(body, ip)
        if is_ip: return self._ip(path, body, ip)
        me, bad = self._owner(body, ip)
        if bad: return self._send(bad[0], {"detail": bad[1], **bad[2]})
        who = me.get("username") or "owner"
        pub = lambda h: [{"t": x["t"], "kind": x["kind"], "ip": _hide_ip(x.get("ip", "?")), "by": x.get("by")} for x in h]


        if path == "/jinx/stats":
            return self._send(200, _live_stats())

        if path == "/jinx/activity":
            try: items = json.load(open(ACT_FILE, encoding="utf-8"))
            except Exception: items = []
            return self._send(200, {"items": list(reversed(items[-100:]))})

        if path == "/jinx/backup":
            act = str(body.get("action") or "list")
            try:
                if act == "create":
                    made = _make_backup(); _activity("backup", "پشتیبان ساخته شد: " + made["name"], who, ip)
                    return self._send(200, {"ok": True, "made": made, "backups": _backup_list()})
                if act == "download":
                    name = os.path.basename(str(body.get("name") or ""))
                    p = os.path.join(BACKUP_DIR, name)
                    if not (_BK_RE.match(name) or name.endswith(".sqlite3")) or not os.path.exists(p):
                        return self._send(404, {"detail": "پشتیبان پیدا نشد"})
                    if os.path.getsize(p) > 67108864:
                        return self._send(413, {"detail": "فایل پشتیبان خیلی بزرگه؛ از روی سرور برش دار"})
                    _activity("backup", "پشتیبان دانلود شد: " + name, who, ip)
                    return self._send(200, {"name": name, "data": base64.b64encode(open(p, "rb").read()).decode()})
                if act == "restore":
                    if body.get("confirm") is not True:
                        return self._send(400, {"detail": "برای بازیابی اول تأیید کن"})
                    if body.get("data"):
                        raw = base64.b64decode(str(body["data"]), validate=False)
                    else:
                        name = os.path.basename(str(body.get("name") or ""))
                        p = os.path.join(BACKUP_DIR, name)
                        if not _BK_RE.match(name) or not os.path.exists(p):
                            return self._send(404, {"detail": "پشتیبان پیدا نشد"})
                        raw = open(p, "rb").read()
                    if len(raw) > 67108864:
                        return self._send(413, {"detail": "فایل پشتیبان خیلی بزرگه"})
                    count = _restore_backup(raw)
                    _activity("restore", f"بازیابی انجام شد ({count} فایل) — سرویس رو ری‌استارت کن", who, ip)
                    return self._send(200, {"ok": True, "files": count, "restart": True, "backups": _backup_list()})
                return self._send(200, {"backups": _backup_list()})
            except ValueError as e:
                return self._send(400, {"detail": "فایل پشتیبان معتبر نیست: " + str(e)})
            except Exception as e:
                log("backup endpoint:", e)
                return self._send(500, {"detail": "عملیات پشتیبان انجام نشد، دوباره امتحان کن"})

        if path == "/jinx/title":
            return self._title(body, who)

        if path == "/jinx/history":
            return self._send(200, {"recent": pub(_history())})

        if path == "/jinx/locations":
            if body.get("rotate"):
                rotate_join_secret()
                log("join code rotated by", who, "- old codes no longer work")
                _activity("location", "کد اتصال لوکیشن عوض شد (کدهای قبلی باطل شدن)", who, ip)
            if body.get("remove"):
                with _LOC_LOCK:
                    locs = load_locations(); gone = locs.pop(str(body["remove"]), None); save_locations(locs)
                if gone:
                    try:
                        for n in as_list(must("GET", "/api/nodes"), "nodes"):
                            if n.get("name") == node_name(str(body["remove"])): req("DELETE", f"/api/node/{n['id']}")
                    except Exception as e: log("location node remove:", e)
                    log("location removed:", gone.get("domain")); _activity("location", "لوکیشن حذف شد: " + str(gone.get("domain")), who, ip)
            try: code = node_code()
            except Exception as e: code = ""; log("join code:", e)
            st = _node_status(); now = time.time()
            out = [{"id": nid, "flag": n.get("flag"), "loc": n.get("loc"), "domain": n.get("domain"),
                    "last": n.get("last"), "stale": now - n.get("last", 0) > STALE,
                    "status": st.get(node_name(nid), "")} for nid, n in load_locations().items()]
            return self._send(200, {"code": code, "here": {"flag": MY_LOC[0], "loc": MY_LOC[1], "domain": get_domain(),
                                    "status": st.get(NODE_NAME, "")}, "locations": out})

        if path == "/jinx/password":
            new = str(body.get("new_password", ""))
            if len(new) < 8 or new.isdigit() or new.isalpha():
                return self._send(400, {"detail": "رمز جدید حداقل ۸ کاراکتر و ترکیب حرف و عدد باشه"})
            if len(new) > 128 or any(ord(c) < 33 for c in new):
                return self._send(400, {"detail": "رمز نباید فاصله یا کاراکتر عجیب داشته باشه"})
            # write it, then prove it: log in to the panel with the new password before saying "done"
            ok = False
            for _ in range(2):
                if write_password("owner", who, new) and _login_works(who, new): ok = True; break
                time.sleep(1)
            if not ok:
                return self._send(500, {"detail": "تغییر رمز تأیید نشد، دوباره امتحان کن"})
            log("owner password changed (verified by a real login) for", who); _activity("password", "رمز مالک تغییر کرد", who, ip)
            return self._send(200, {"ok": True, "verified": True, "username": who, "recent": pub(_remember("password", ip, who))})

        try: key = temp_key()
        except Exception as e:
            log("owner key failed:", e); return self._send(500, {"detail": "ساخت کلید ممکن نشد، چند ثانیه دیگه دوباره بزن"})
        log("owner key issued from API Keys page for", who); _activity("key", "کلید موقت مالک صادر شد", who, ip)
        self._send(200, {"key": key, "ttl": 300, "issued": int(time.time()), "recent": pub(_remember("key", ip, who))})

def _login_works(user, pw):
    """the panel's own login: 200 means the new password really works"""
    try:
        code, res = req_anon("POST", "/api/admin/token", {"username": user, "password": pw}, form=True)
        return code == 200 and bool((res or {}).get("access_token"))
    except Exception as e:
        log("password check:", e); return False

def req_anon(method, path, body=None, form=False, token=None):
    return req(method, path, body, form=form, token=token)  # thread-safe: never touches the global token

import cleanip

def start_key_service():
    cleanip.init(get_domain, log, get_places=ip_places, on_change=lambda: threading.Thread(target=apply_clean_ip, daemon=True).start())
    ThreadingHTTPServer.daemon_threads = True
    srv = ThreadingHTTPServer(("127.0.0.1", 8100), KeyHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    log("owner tools ready: Advanced > Owner security / Locations / Clean IP")

def tune_db():
    """WAL mode: the panel can read while it writes (many users at once, no 'database is locked')"""
    import sqlite3
    db = f"{DATA}/db.sqlite3"
    if not os.path.exists(db): return
    try:
        con = sqlite3.connect(db, timeout=30)
        mode = con.execute("PRAGMA journal_mode").fetchone()[0]
        if mode.lower() != "wal":
            con.execute("PRAGMA journal_mode=WAL"); log("database: WAL mode on")
        con.execute("PRAGMA wal_checkpoint(PASSIVE)")
        con.close()
    except Exception as e: log("database tune:", e)

def step(name, fn, *a):
    try: return fn(*a)
    except Exception as e: log(f"{name} failed: {e}")

def main():
    global CORE_ID
    log(f"this service runs in: {MY_LOC[0]} {MY_LOC[1]} ({os.getenv('RAILWAY_REPLICA_REGION') or 'region unknown'})")
    wait_panel(); login(); print_owner_key()
    READY["panel"] = True
    step("key service", start_key_service)
    CORE_ID = ensure_core()
    time.sleep(0.5)
    step("node", ensure_node, CORE_ID)
    READY["core"] = True
    gid = None
    for _ in range(60):  # inbounds appear after the core is saved (slower regions need longer)
        gid = step("groups", ensure_groups)
        if gid: break
        time.sleep(1)
    if not gid: raise RuntimeError("groups could not be created")
    GIDS.update(gid); gid = GIDS
    step("database", tune_db)
    step("locations", ensure_locations)
    step("hosts", ensure_hosts)
    step("templates", ensure_templates, gid)
    step("reseller role", ensure_reseller_role, gid)
    step("demo reseller", ensure_demo_reseller)
    step("clean users", remove_demo_user)
    dom = get_domain()
    READY["configs"] = bool(dom); READY["ready"] = True
    try: open(f"{DATA}/.setup_done", "w").write(str(int(time.time())))
    except Exception: pass
    log("DONE ->", f"https://{dom}/dashboard/" if dom else "generate a Railway domain (port 8080), configs appear by themselves")
    watch(gid)

if __name__ == "__main__":
    while True:
        try: main(); break
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError) as e:
            log("transient pipe error, retrying in 5s:", e); time.sleep(5)
        except Exception as e:
            log("bootstrap error, retrying in 10s (panel/node stay up):", e); time.sleep(10)

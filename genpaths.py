"""Super JinX: per-install secret paths.
Every fork / every deploy gets its own random config paths on first boot (saved on the volume),
so no two panels share the same paths. Old installs keep their paths so existing configs never break.
Location services (JINX_MODE=node) get the panel's paths from JINX_CODE, so the same configs work there too."""
import json, os, secrets, uuid

DATA = os.getenv("JINX_DATA", "/var/lib/pasarguard")
OUT_JSON = f"{DATA}/paths.json"
OUT_INC = f"{DATA}/inbounds.inc"
# tag -> (local port, path prefix)
SLOTS = {"JX-VLESS-WS-1": (10001, "/ws/"), "JX-VLESS-WS-2": (10002, "/stream/"),
         "JX-TROJAN-WS": (10003, "/live/"), "JX-VMESS-WS": (10004, "/gw/"), "JX-VLESS-HU": (10005, "/cdn/"),
         "JX-VLESS-WS-3": (10006, "/nova/"), "JX-TROJAN-HU": (10007, "/titan/"),
         # 30 configs per subscription: 20 main + 10 Shield; new tags get fresh random paths on upgrade
         "JX-VLESS-WS-4": (10021, "/bolt/"), "JX-TROJAN-WS-2": (10022, "/storm/"),
         "JX-VMESS-HU": (10023, "/crown/"), "JX-VLESS-HU-2": (10024, "/ghost/"),
         "JX-TROJAN-HU-2": (10025, "/orbit/"), "JX-VLESS-WS-5": (10026, "/blaze/"),
         "JX-VMESS-WS-2": (10027, "/wave/"),
         "JX-VLESS-WS-6": (10028, "/peak/"), "JX-TROJAN-WS-3": (10029, "/river/"),
         "JX-VMESS-WS-3": (10030, "/star/"), "JX-VLESS-HU-3": (10031, "/sky/"),
         "JX-TROJAN-HU-3": (10032, "/moon/"), "JX-VLESS-WS-7": (10033, "/king/"),
         # clean IP twins (group "◈ JinX Phantom"): same configs, reached through a clean IP
         "JX-VLESS-WS-1-IP": (10011, "/edge/"), "JX-VLESS-WS-2-IP": (10012, "/flow/"),
         "JX-TROJAN-WS-IP": (10013, "/pulse/"), "JX-VMESS-WS-IP": (10014, "/node/"), "JX-VLESS-HU-IP": (10015, "/up/"),
         "JX-VLESS-WS-3-IP": (10016, "/beam/"), "JX-TROJAN-HU-IP": (10017, "/volt/")}
BASE_TAGS = ("JX-VLESS-WS-1", "JX-VLESS-WS-2", "JX-TROJAN-WS", "JX-VMESS-WS", "JX-VLESS-HU")
# paths used by v6.0 and older: kept for panels that were already running before this version
LEGACY = {"JX-VLESS-WS-1": "/ws/7a5a21d9-60f9-4542-943e-7838b90169e1",
          "JX-VLESS-WS-2": "/stream/4868e537-9fd8-46e9-b63a-f36459d18a81",
          "JX-TROJAN-WS": "/live/b1dfa4cc-0ed6-4956-b330-8ccb51dc0828",
          "JX-VMESS-WS": "/gw/3d801b12-a333-452c-b9d5-90ece1a8d68c",
          "JX-VLESS-HU": "/cdn/cc046fa3-78ec-4619-ac8f-9d6c7a5d0755"}

def _rand(pre): return pre + str(uuid.UUID(bytes=secrets.token_bytes(16), version=4))

def load():
    """existing paths are NEVER changed; tags added in newer versions get their own new random path"""
    try:
        with open(OUT_JSON) as f: p = json.load(f)
        if not all(isinstance(p.get(t), str) and p[t].startswith("/") for t in BASE_TAGS): return None
        if os.getenv("JINX_MODE", "panel").lower() == "node":
            # locations must use the panel's exact paths: never invent new ones here.
            # Missing tags (old JINX_CODE) stay unrouted until a fresh code is copied from the panel.
            missing = [t for t in SLOTS if t not in p]
            if missing: print(f"[paths] location code is older than this version, {len(missing)} new config(s) "
                              "need a fresh JINX_CODE copied from the panel")
            return p
        added = [t for t in SLOTS if not (isinstance(p.get(t), str) and p[t].startswith("/"))]
        for t in added: p[t] = _rand(SLOTS[t][1])
        if added:
            tmp = OUT_JSON + ".tmp"
            with open(tmp, "w") as f: json.dump(p, f, indent=1)
            os.replace(tmp, OUT_JSON); print(f"[paths] {len(added)} new config path(s) added, old ones kept")
        return p
    except Exception: pass
    return None

def main():
    os.makedirs(DATA, exist_ok=True)
    p = load()
    if p is None:
        if os.getenv("JINX_MODE", "panel").lower() == "node":
            print("[paths] location mode: paths missing in JINX_CODE, copy a fresh code from the panel"); raise SystemExit(1)
        if os.path.exists(f"{DATA}/.owner_initialized") or os.path.exists(f"{DATA}/db.sqlite3"):
            p = dict(LEGACY); print("[paths] existing panel detected, keeping old config paths")
            for t, (_, pre) in SLOTS.items(): p.setdefault(t, _rand(pre))
        else:
            p = {t: _rand(pre) for t, (_, pre) in SLOTS.items()}
            print("[paths] new install: unique config paths generated")
        tmp = OUT_JSON + ".tmp"
        with open(tmp, "w") as f: json.dump(p, f, indent=1)
        os.replace(tmp, OUT_JSON)
    lines = [f"location = {p[t]} {{ proxy_pass http://127.0.0.1:{port}; include /etc/nginx/ws.inc; }}"
             for t, (port, _) in SLOTS.items() if t in p]
    with open(OUT_INC, "w") as f: f.write(chr(10).join(lines) + chr(10))

if __name__ == "__main__":
    main()

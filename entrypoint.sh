#!/usr/bin/env bash
set -uo pipefail
ulimit -n 65535 2>/dev/null || ulimit -n 16384 2>/dev/null || true   # many users at once
DATA=/var/lib/pasarguard
RUN=/run/jinx
MODE="$(echo "${JINX_MODE:-panel}" | tr 'A-Z' 'a-z')"
mkdir -p "$DATA/node-certs" /var/lib/pg-node "$RUN"
rm -f "$RUN"/*.pid "$RUN/fatal"
: > "$RUN/host.log"; chmod 666 "$RUN/host.log"
# Railway may inject its own PORT and health-checks that port: nginx answers on it too, the domain stays on 8080
RPORT="${PORT:-8080}"; case "$RPORT" in ''|*[!0-9]*) RPORT=8080;; esac
# never take a port the parts inside use (panel 8000, fast ping 8099, owner service 8100/8101, core 62050, configs 10001-10099)
if [ "$RPORT" -eq 8000 ] || [ "$RPORT" -eq 8099 ] || [ "$RPORT" -eq 8100 ] || [ "$RPORT" -eq 8101 ] || [ "$RPORT" -eq 62050 ] \
   || { [ "$RPORT" -ge 10001 ] && [ "$RPORT" -le 10099 ]; } || [ "$RPORT" -lt 1 ] || [ "$RPORT" -gt 65535 ]; then RPORT=8080; fi
export PORT=8080   # nginx always listens on 8080, and also on the platform $PORT (Render/Koyeb/Northflank/Fly) via EXTRA below
export JINX_RPORT="$RPORT"
export JINX_DATA="$DATA" JINX_RUN="$RUN" JINX_MODE="$MODE"
echo "[jinx] mode: $MODE | region: ${RAILWAY_REPLICA_REGION:-${FLY_REGION:-${RENDER_REGION:-unknown}}} | domain: ${PUBLIC_DOMAIN:-${RAILWAY_PUBLIC_DOMAIN:-${RENDER_EXTERNAL_HOSTNAME:-${KOYEB_PUBLIC_DOMAIN:-not set yet}}}}"

# owner admin/admin is written by bootstrap.py on FIRST boot only
unset SUDO_USERNAME SUDO_PASSWORD

if [ "$MODE" = "node" ]; then
  # ---- location mode: only core + nginx, files come from JINX_CODE ----
  python /code/jinxnode.py setup 2>&1 || exit 1
  NODE_LISTEN=0.0.0.0          # the panel reaches this core through Railway's TCP proxy (port 62050)
else
  # ---- node secrets: generated once, kept on the volume ----
  [ -f "$DATA/node_api_key" ] || python -c "import uuid;print(uuid.uuid4())" > "$DATA/node_api_key"
  chmod 600 "$DATA/node_api_key" 2>/dev/null || true
  # cert also valid for Railway TCP proxy hosts, so other regions can join as locations
  if [ ! -f "$DATA/node-certs/cert.pem" ] || [ ! -f "$DATA/node-certs/.san2" ]; then
    ( umask 077; openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 3650 \
      -keyout "$DATA/node-certs/key.pem" -out "$DATA/node-certs/cert.pem" -subj "/CN=jinx-node" \
      -addext "subjectAltName=IP:127.0.0.1,DNS:localhost,DNS:*.proxy.rlwy.net,DNS:*.up.railway.app" >/dev/null 2>&1 \
      && touch "$DATA/node-certs/.san2" )
  fi
  chmod 600 "$DATA/node-certs/key.pem" 2>/dev/null || true
  NODE_LISTEN=127.0.0.1
  EXTRA=""; [ "$RPORT" != "$PORT" ] && EXTRA="listen ${RPORT}; listen [::]:${RPORT} ipv6only=on;"
  sed -e "s/__PORT__/${PORT}/g" -e "s/#__EXTRA_LISTEN__/${EXTRA}/" /etc/nginx/nginx.conf.template > /etc/nginx/nginx.conf
fi

# ---- unique config paths for this install (kept on the volume / taken from the code) ----
python /code/genpaths.py 2>&1 || exit 1
# IPv6 listeners (Railway private network / metal edge); dropped if this container has no IPv6
[ -s /proc/net/if_inet6 ] || sed -i 's/listen \[::\]:[0-9]* [^;]*;//g' /etc/nginx/nginx.conf
nginx -t 2>&1 || { sed -i 's/listen \[::\]:[0-9]* [^;]*;//g' /etc/nginx/nginx.conf; nginx -t 2>&1 || exit 1; }

# ---- supervisor: keeps ONE part alive; guard.py restarts a broken part by stopping it ----
supervise() {   # supervise <name> <command...>
  local name="$1"; shift
  while [ ! -f "$RUN/fatal" ]; do
    "$@" &
    echo $! > "$RUN/$name.pid"
    wait $!
    echo "[jinx] $name stopped, starting again in 1s"
    sleep 1
  done
}

run_node()  { cd /opt/pg-node && SERVICE_PORT=62050 NODE_HOST=$NODE_LISTEN SERVICE_PROTOCOL=grpc \
                API_KEY="$(cat $DATA/node_api_key)" \
                SSL_CERT_FILE="$DATA/node-certs/cert.pem" SSL_KEY_FILE="$DATA/node-certs/key.pem" \
                exec ./main 2>&1; }
run_panel() { cd /code && exec python main.py 2>&1; }
run_nginx() { exec nginx -g 'daemon off;' 2>&1; }
run_boot()  { cd /code && exec python -u bootstrap.py 2>&1; }
run_join()  { cd /code && exec python jinxnode.py join 2>&1; }
run_guard() { cd /code && exec python guard.py 2>&1; }
run_pages() { cd /code && exec python jinxpages.py 2>&1; }

# graceful stop: docker/Railway SIGTERM -> stop every part cleanly, exit 0
trap 'touch "$RUN/fatal"; for f in "$RUN"/*.pid; do kill "$(cat "$f")" 2>/dev/null; done; sleep 3; exit 0' TERM INT
# pages first (from Python): subscription template for PasarGuard + home/wait/ui server,
# so nginx can serve the "getting ready" page within seconds
if [ "$MODE" != "node" ]; then
  ( python /code/jinxpages.py --write-sub-template 2>&1 || echo "[jinx] subscription template warning" ) &
  supervise pages run_pages &
fi
# nginx next: health check and the "getting ready" page answer within seconds
supervise nginx run_nginx &
# panel/node start NOW; DB migration runs alongside (supervisor restarts the
# panel in 1s if it raced the migration) instead of blocking the whole boot
if [ "$MODE" != "node" ]; then
  ( cd /code && python -m alembic upgrade head 2>&1 || echo "[jinx] migration warning, panel will retry" ) &
fi
supervise node  run_node  &
if [ "$MODE" = "node" ]; then
  supervise join run_join &   # checks in with the panel every minute
else
  supervise panel run_panel &
  supervise boot  run_boot  &   # auto setup + owner key + locations
fi
supervise guard run_guard &   # guard bots + /jx-status

# ---- last line of defence: full service restart only if guard asks for it,
#      or the whole service does not answer for ~3 minutes ----
sleep 120; fails=0
while true; do
  if [ -f "$RUN/fatal" ]; then echo "[jinx] guard asked for a full restart ($(cat $RUN/fatal))"; break; fi
  if /usr/local/bin/jinx-healthcheck; then fails=0; else fails=$((fails+1)); fi
  if [ "$fails" -ge 6 ]; then echo "[jinx] watchdog: service not answering, restarting"; break; fi
  sleep 30
done
touch "$RUN/fatal"
for f in "$RUN"/*.pid; do kill "$(cat "$f")" 2>/dev/null; done
exit 1

# Super JinX Panel: PasarGuard + Xray core + nginx in one Railway service (port 8080)
# Pin after a successful test deploy: --build-arg PASARGUARD_TAG=<version> (see SECURITY.md).
# Default stays "latest" so fresh installs always get current PasarGuard fixes.
ARG PASARGUARD_TAG=latest
FROM pasarguard/node:${PASARGUARD_TAG} AS node

FROM pasarguard/panel:${PASARGUARD_TAG}

RUN apt-get update && apt-get install -y --no-install-recommends nginx openssl ca-certificates curl \
 && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default

# node binary + xray core + geo files (static Go binaries, run fine on debian)
COPY --from=node /app/main /opt/pg-node/main
COPY --from=node /usr/local/bin/xray /usr/local/bin/xray
COPY --from=node /usr/local/share/xray /usr/local/share/xray

COPY nginx.conf.template /etc/nginx/nginx.conf.template
COPY ws.inc /etc/nginx/ws.inc
COPY jinx-logo-small.jpg /etc/nginx/jinx/jinx-logo.jpg
COPY entrypoint.sh /entrypoint.sh
COPY bootstrap.py /code/bootstrap.py
COPY genpaths.py /code/genpaths.py
COPY guard.py /code/guard.py
COPY jinxnode.py /code/jinxnode.py
COPY cleanip.py /code/cleanip.py
# pages live in Python (jinxpages.py): no separate .html/.js page files in this project
COPY jinxpages.py /code/jinxpages.py
COPY healthcheck.sh /usr/local/bin/jinx-healthcheck
# strip Windows line endings (safe if files were edited on a phone/PC), then make executable
RUN sed -i "s/\r$//" /entrypoint.sh /usr/local/bin/jinx-healthcheck /code/bootstrap.py /code/genpaths.py /code/guard.py /code/jinxnode.py /code/cleanip.py /etc/nginx/nginx.conf.template /etc/nginx/ws.inc /code/jinxpages.py \
 && chmod 755 /etc/nginx/jinx && chmod 644 /etc/nginx/jinx/jinx-logo.jpg && chmod +x /entrypoint.sh /opt/pg-node/main /usr/local/bin/xray /usr/local/bin/jinx-healthcheck

ENV PORT=8080 \
    UVICORN_HOST=127.0.0.1 \
    UVICORN_PORT=8000 \
    UVICORN_PROXY_HEADERS=True \
    UVICORN_FORWARDED_ALLOW_IPS=127.0.0.1 \
    SQLALCHEMY_DATABASE_URL=sqlite+aiosqlite:////var/lib/pasarguard/db.sqlite3 \
    CUSTOM_TEMPLATES_DIRECTORY=/code/custom_templates/ \
    SUBSCRIPTION_PAGE_TEMPLATE=subscription/index.html \
    SUBSCRIPTION_PATH=sub \
    XRAY_EXECUTABLE_PATH=/usr/local/bin/xray \
    XRAY_ASSETS_PATH=/usr/local/share/xray \
    JINX_DATA=/var/lib/pasarguard \
    JINX_RUN=/run/jinx

EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s CMD jinx-healthcheck || exit 1
ENTRYPOINT ["/entrypoint.sh"]

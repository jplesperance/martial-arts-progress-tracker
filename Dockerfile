FROM docker.io/library/node:24.24.0-alpine3.25@sha256:315dfd2667ee8871f17e3ff68ceb3712a85c42f50356853103d1d341e7b5fb70 AS frontend-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/node.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --include=dev --include=optional --include=peer --audit=false --ignore-scripts
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ src/
RUN npm run build

FROM docker.io/library/python:3.13.18-alpine3.25@sha256:8f4d8ec8d5b2dfa4e337d6d8daf296a1f71203635ba2a1986873e3f617ec8391 AS python-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/python.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /app
# uv installs the locked graph; the system pip and its vendored modules are unnecessary.
RUN python -m pip uninstall --yes pip \
    && python -c 'import importlib.util; assert importlib.util.find_spec("pip") is None'
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:5e83ebcb04b0fe28e3107164df56ad3aac19530f4bc9cb95a60ab5ccf82a929e /uv /bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-default-groups --no-build --no-install-project --no-python-downloads

FROM docker.io/library/alpine:3.25.1@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1 AS proxy-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/node.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /build
COPY deploy/caddy/ ./
RUN wget -q -O go1.27.5.linux-amd64.tar.gz https://go.dev/dl/go1.27.5.linux-amd64.tar.gz \
    && sha256sum -c go-toolchain.sha256 \
    && mkdir -p /opt \
    && tar -xzf go1.27.5.linux-amd64.tar.gz -C /opt \
    && rm go1.27.5.linux-amd64.tar.gz
ENV PATH="/opt/go/bin:$PATH" \
    GOTOOLCHAIN=local \
    GOPROXY=https://proxy.golang.org \
    GOSUMDB=sum.golang.org \
    GOMODCACHE=/go/pkg/mod \
    CGO_ENABLED=0
RUN --mount=type=cache,target=/go/pkg/mod,sharing=locked \
    sha256sum go.mod go.sum > module-lock.sha256 \
    && go mod download \
    && go mod verify \
    && go list -mod=readonly -m all > modules.txt \
    && GOPROXY=off go build -p=2 -mod=readonly -trimpath -o /usr/local/bin/caddy . \
    && go version -m /usr/local/bin/caddy > binary-modules.txt \
    && sha256sum -c module-lock.sha256 \
    && mkdir -p /usr/share/licenses/caddy \
    && cp /go/pkg/mod/github.com/caddyserver/caddy/v2@v2.11.9/LICENSE /usr/share/licenses/caddy/LICENSE \
    && rm -rf /root/.cache/go-build

FROM docker.io/library/alpine:3.25.1@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1 AS proxy
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/node.sha256 https://cdn.alpinelinux.org/v3.25/main
ENV CADDY_VERSION=v2.11.9 XDG_CONFIG_HOME=/config XDG_DATA_HOME=/data
COPY --from=proxy-build /usr/local/bin/caddy /usr/bin/caddy
COPY --from=proxy-build /usr/share/licenses/caddy/LICENSE /usr/share/licenses/caddy/LICENSE
RUN mkdir -p /etc/caddy /data /config
WORKDIR /srv
EXPOSE 8443/tcp
USER 10002:10002
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]

FROM docker.io/library/python:3.13.18-alpine3.25@sha256:8f4d8ec8d5b2dfa4e337d6d8daf296a1f71203635ba2a1986873e3f617ec8391 AS runtime
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/python.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /app
# The runtime uses only the locked virtual environment.
RUN python -m pip uninstall --yes pip \
    && python -c 'import importlib.util; assert importlib.util.find_spec("pip") is None'
ARG R001_BUILD_VERSION
RUN python -c 'import os,re; assert re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,79}", os.environ.get("R001_BUILD_VERSION", ""))'
ENV R001_BUILD_VERSION=$R001_BUILD_VERSION \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=python-build /app/.venv /app/.venv
COPY --from=frontend-build /build/dist /app/frontend/dist
COPY src/ /app/src/
COPY migrations/ /app/migrations/
COPY alembic.ini /app/alembic.ini
USER 10001:10001
ENTRYPOINT ["python", "-m", "martial_arts_tracker"]
CMD ["serve"]

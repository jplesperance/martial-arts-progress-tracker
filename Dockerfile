FROM docker.io/library/alpine:3.25.1@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1 AS uv-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/node.sha256 https://cdn.alpinelinux.org/v3.25/main \
    && sh /patches/install.sh /patches/rust-build.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /build
COPY deploy/uv/ /build/inputs/
RUN sh /build/inputs/install-rust.sh /build/inputs/rust-toolchain.sha256
ENV PATH="/opt/rust/bin:$PATH" \
    CARGO_HOME=/cargo \
    SOURCE_DATE_EPOCH=1797545931 \
    CARGO_PROFILE_DEV_DEBUG=0 \
    CARGO_PROFILE_DEV_INCREMENTAL=false
RUN --mount=type=cache,target=/cargo/registry/cache,sharing=locked \
    --mount=type=cache,target=/cargo/registry/index,sharing=locked \
    sh /build/inputs/build.sh && rm -rf /cargo/registry/src

FROM docker.io/library/alpine:3.25.1@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1 AS frontend-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/node.sha256 https://cdn.alpinelinux.org/v3.25/main \
    && sh /patches/install.sh /patches/node-runtime.sha256 https://cdn.alpinelinux.org/v3.25/main
RUN wget -q -O /tmp/pnpm.tar.gz https://github.com/pnpm/pnpm/releases/download/v12.30.1/pnpm-linux-x64-musl.tar.gz \
    && echo 'c59267a416546864ad3a7b9497c3d5b012114a7e944570524b15f71a407bd6ff  /tmp/pnpm.tar.gz' | sha256sum -c - \
    && mkdir /opt/pnpm \
    && tar -xzf /tmp/pnpm.tar.gz -C /opt/pnpm \
    && rm /tmp/pnpm.tar.gz
ENV PATH="/opt/pnpm:$PATH"
WORKDIR /build
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN test "$(node --version)" = v26.15.1 \
    && test "$(pnpm --version)" = 12.30.1 \
    && ! command -v npm \
    && pnpm install --frozen-lockfile --ignore-scripts \
    && rm -rf /root/.cache/pnpm
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ src/
COPY frontend/scripts/ scripts/
RUN pnpm run build

FROM docker.io/library/python:3.13.18-alpine3.25@sha256:8f4d8ec8d5b2dfa4e337d6d8daf296a1f71203635ba2a1986873e3f617ec8391 AS python-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/python.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /app
# uv installs the locked graph; the system pip and its vendored modules are unnecessary.
RUN --network=none python -m pip --disable-pip-version-check uninstall --yes pip \
    && python -c 'import importlib.util; assert importlib.util.find_spec("pip") is None'
COPY --from=uv-build /usr/local/bin/uv /bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-default-groups --no-build --no-install-project --no-python-downloads

FROM docker.io/library/alpine:3.25.1@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1 AS proxy-build
RUN --mount=type=bind,source=deploy/alpine-patches,target=/patches \
    sh /patches/install.sh /patches/node.sha256 https://cdn.alpinelinux.org/v3.25/main
WORKDIR /build
COPY deploy/caddy/ ./
# Exclude the public Go Windows/macOS-only platform verifier test key pair.
RUN wget -q -O go1.27.5.linux-amd64.tar.gz https://go.dev/dl/go1.27.5.linux-amd64.tar.gz \
    && sha256sum -c go-toolchain.sha256 \
    && mkdir -p /opt \
    && tar -xzf go1.27.5.linux-amd64.tar.gz -C /opt \
    && rm /opt/go/src/crypto/x509/platform_root_key.pem /opt/go/src/crypto/x509/platform_root_cert.pem \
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
RUN --network=none python -m pip --disable-pip-version-check uninstall --yes pip \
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
COPY deploy/password-policy/lookup.sha256 deploy/password-policy/LICENSE deploy/password-policy/README.md /app/deploy/password-policy/
USER 10001:10001
HEALTHCHECK --interval=10s --timeout=5s --retries=4 --start-period=5s CMD ["python", "-m", "martial_arts_tracker", "check"]
ENTRYPOINT ["python", "-m", "martial_arts_tracker"]
CMD ["serve"]

FROM docker.io/library/node:24.24.0-bookworm-slim@sha256:987aaf3d2df4ec9686fff519d7a4f88b30843b1eed8576c14a045db49fcced96 AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --include=dev --include=optional --include=peer --audit=false --ignore-scripts
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ src/
RUN npm run build

FROM docker.io/library/python:3.13.18-slim-trixie@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d AS python-build
WORKDIR /app
# uv installs the locked graph; the system pip and its vendored modules are unnecessary.
RUN python -m pip uninstall --yes pip \
    && python -c 'import importlib.util; assert importlib.util.find_spec("pip") is None'
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:5e83ebcb04b0fe28e3107164df56ad3aac19530f4bc9cb95a60ab5ccf82a929e /uv /bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-default-groups --no-build --no-install-project --no-python-downloads

FROM docker.io/library/python:3.13.18-slim-trixie@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d AS runtime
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

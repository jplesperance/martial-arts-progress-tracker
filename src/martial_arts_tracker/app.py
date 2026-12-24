"""Minimal local status API and manifest-constrained browser interface."""

import json
import re
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException

from martial_arts_tracker.auth_http import register_auth_routes
from martial_arts_tracker.config import APPLICATION, Config
from martial_arts_tracker.db import AccountIntegrityError, StorageError, validate_store
from martial_arts_tracker.diagnostics import Event, emit
from martial_arts_tracker.security import ErrorCode, HttpBoundary, error_response

MIME_TYPES = {
    ".js": "text/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
}
NO_STORE = {"schema": {"type": "string", "const": "no-store"}}


class ReadyStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application: Literal["Black Tiger Martial Arts Tracker"]
    version: str = Field(min_length=1, max_length=80)
    status: Literal["ready"]


class Error(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: ErrorCode
    message: str = Field(max_length=120)


def _error_spec(description: str, *, plain: bool = False, allow: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {"description": description, "headers": {"Cache-Control": NO_STORE}}
    if plain:
        result["content"] = {"text/plain": {"schema": {"type": "string", "maxLength": 120}}}
    if not plain or allow:
        result["model"] = Error
    if allow:
        result["headers"]["Allow"] = {"schema": {"type": "string", "const": "GET"}}
    return result


def _asset_manifest(directory: Path) -> frozenset[str]:
    manifest = directory / ".vite" / "manifest.json"
    try:
        contents = json.loads(manifest.read_text(encoding="utf-8"))
        paths = set()
        for entry in contents.values():
            for value in [entry.get("file", ""), *entry.get("css", []), *entry.get("assets", [])]:
                if (
                    isinstance(value, str)
                    and re.fullmatch(r"assets/[A-Za-z0-9_-]+\.[A-Za-z0-9]+", value)
                    and Path(value).suffix in MIME_TYPES
                ):
                    paths.add(value.removeprefix("assets/"))
        return frozenset(paths)
    except (OSError, ValueError, AttributeError, TypeError):
        return frozenset()


def _read_asset(path: Path, directory: Path) -> bytes:
    if (
        path.resolve(strict=True) != path
        or not path.is_relative_to(directory)
        or not path.is_file()
    ):
        raise OSError("invalid static asset")
    return path.read_bytes()


def _content_response(
    request: Request, data: bytes, mime: str, cache: str, *, status_code: int = 200
) -> Response:
    return Response(
        b"" if request.method == "HEAD" else data,
        media_type=mime,
        status_code=status_code,
        headers={"Cache-Control": cache, "Content-Length": str(len(data))},
    )


def create_app(config: Config, assets: Path) -> FastAPI:
    app = FastAPI(
        title=f"{APPLICATION} Foundation API",
        version="1.0.0",
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
    )
    app.add_middleware(HttpBoundary, config=config)
    register_auth_routes(app, config)
    allowed_assets = _asset_manifest(assets)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> Response:
        if exc.status_code == 404:
            return error_response(request.scope, 404)
        return error_response(request.scope, 400, "bad_request")

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> Response:
        emit(Event.INTERNAL_FAILURE)
        return error_response(request.scope, 500, "internal_error")

    @app.get(
        "/api/v1/status",
        operation_id="getFoundationStatus",
        response_model=ReadyStatus,
        responses={
            200: {"headers": {"Cache-Control": NO_STORE}},
            400: {**_error_spec("Invalid request", plain=True), "model": Error},
            405: _error_spec("Unsupported method", allow=True),
            413: {**_error_spec("Request too large", plain=True), "model": Error},
            417: {"description": "Unsupported expectation (ingress parser only)"},
            431: _error_spec("Headers too large", plain=True),
            501: _error_spec("Unsupported transfer encoding (ingress parser only)", plain=True),
            505: _error_spec("Unsupported HTTP version (ingress parser only)", plain=True),
            503: _error_spec("Unavailable"),
            500: _error_spec("Unexpected error"),
        },
    )
    def status(request: Request) -> ReadyStatus | Response:
        try:
            validate_store(config)
        except StorageError as exc:
            if isinstance(exc, AccountIntegrityError):
                emit(Event.INTEGRITY_FAILED)
            emit(Event.STORAGE_UNAVAILABLE)
            return error_response(request.scope, 503, "unavailable")
        return ReadyStatus(application=APPLICATION, version=config.version, status="ready")

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    def shell(request: Request) -> Response:
        try:
            validate_store(config)
            data = _read_asset(assets / "index.html", assets)
        except (StorageError, OSError) as exc:
            if isinstance(exc, AccountIntegrityError):
                emit(Event.INTEGRITY_FAILED)
            emit(Event.STORAGE_UNAVAILABLE)
            return _content_response(
                request,
                b"<!doctype html><title>Unavailable</title><h1>Service unavailable</h1>",
                "text/html",
                "no-store",
                status_code=503,
            )
        return _content_response(request, data, "text/html", "no-store")

    @app.api_route("/assets/{filename}", methods=["GET", "HEAD"], include_in_schema=False)
    def asset(request: Request, filename: str) -> Response:
        if filename not in allowed_assets:
            return error_response(request.scope, 404)
        try:
            path = assets / "assets" / filename
            data = _read_asset(path, assets)
        except OSError:
            return error_response(request.scope, 404)
        return _content_response(request, data, MIME_TYPES[path.suffix], "max-age=86400")

    return app

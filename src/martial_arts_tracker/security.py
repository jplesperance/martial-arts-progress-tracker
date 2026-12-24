"""Read-only HTTP boundary for the mutually authenticated service listener."""

import asyncio
from ipaddress import ip_address
from typing import Literal

from starlette.responses import JSONResponse, PlainTextResponse, Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from martial_arts_tracker.config import AUTHORITY, Config
from martial_arts_tracker.diagnostics import Event, emit
from martial_arts_tracker.sessions import SESSION_COOKIE

LIMIT = 16 * 1024
SESSION_PREFIX = "/api/v1/session"
JSON_AUTH_PATHS = {SESSION_PREFIX + "/login", SESSION_PREFIX + "/password"}
AUTH_PATHS = {
    SESSION_PREFIX: "GET",
    **dict.fromkeys(JSON_AUTH_PATHS, "POST"),
    SESSION_PREFIX + "/logout": "POST",
    SESSION_PREFIX + "/activity": "POST",
}
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
    "img-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
)
ErrorCode = Literal[
    "bad_request", "method_not_allowed", "request_too_large", "unavailable", "internal_error"
]


def response_headers() -> dict[str, str]:
    return {
        "Content-Security-Policy": CSP,
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Cache-Control": "no-store",
    }


def error_response(
    scope: Scope, status: int, code: ErrorCode | None = None, allow: str | None = None
) -> Response:
    headers = response_headers()
    if allow:
        headers["Allow"] = allow
    messages = {
        400: "Invalid request",
        404: "Resource unavailable",
        405: "Method not allowed",
        413: "Request too large",
        431: "Headers too large",
        503: "Service unavailable",
        500: "Internal error",
    }
    message = messages[status]
    if (scope.get("path") == "/api/v1/status" or scope.get("path") in AUTH_PATHS) and code:
        response: Response = JSONResponse({"code": code, "message": message}, status, headers)
    else:
        response = PlainTextResponse(message, status, headers)
    if scope.get("method") == "HEAD":
        response.body = b""
    return response


class HttpBoundary:
    def __init__(self, app: ASGIApp, config: Config) -> None:
        self.app = app
        self.config = config

    def _peer_allowed(self, scope: Scope) -> bool:
        client = scope.get("client")
        if not client:
            return False
        try:
            peer = ip_address(client[0])
            if peer.is_loopback:
                return scope.get("path") == "/api/v1/status"
            return peer == ip_address(self.config.proxy_peer)
        except ValueError:
            return False

    @staticmethod
    def _validate_headers(scope: Scope) -> int | None:
        headers = scope["headers"]
        if sum(len(k) + len(v) + 4 for k, v in headers) > LIMIT:
            return 431
        hosts = [v.lower() for k, v in headers if k == b"host"]
        if hosts not in [[AUTHORITY.encode()], [f"{AUTHORITY}:443".encode()]]:
            return 400
        origins = [v for k, v in headers if k == b"origin"]
        if origins and origins != [f"https://{AUTHORITY}".encode()]:
            return 400
        if any(k == b"forwarded" or k.startswith(b"x-forwarded-") for k, _ in headers):
            return 400
        lengths = [v for k, v in headers if k == b"content-length"]
        if len(lengths) > 1 or any(k == b"transfer-encoding" for k, _ in headers):
            return 400
        if lengths:
            if not lengths[0].isdigit() or len(lengths[0]) > 12:
                return 400
            if int(lengths[0]) > LIMIT:
                return 413
        return None

    @staticmethod
    def _validate_auth_headers(scope: Scope) -> int | None:
        path = scope["path"]
        headers = scope["headers"]
        if path not in AUTH_PATHS:
            return None
        names = {b"cookie", b"x-r002-request", b"x-csrf-token", b"content-type"}
        for name in names:
            if sum(key == name for key, _ in headers) > 1:
                return 400
        for field, value in headers:
            if field == b"cookie":
                pairs = value.split(b";")
                matching = [
                    item
                    for item in pairs
                    if item.split(b"=", 1)[0].strip() == SESSION_COOKIE.encode()
                ]
                if len(matching) > 1:
                    return 400
        if scope["method"] != "POST":
            return None
        if [v for k, v in headers if k == b"origin"] != [f"https://{AUTHORITY}".encode()]:
            return 400
        if [v for k, v in headers if k == b"x-r002-request"] != [b"1"]:
            return 400
        if any(k == b"content-encoding" for k, _ in headers):
            return 400
        if path in JSON_AUTH_PATHS:
            content = [v.lower() for k, v in headers if k == b"content-type"]
            if content not in ([b"application/json"], [b"application/json; charset=utf-8"]):
                return 400
        return None

    async def _consume_body(
        self, receive: Receive, *, allow_body: bool
    ) -> tuple[int | None, bytes | None]:
        body = bytearray()
        try:
            async with asyncio.timeout(5):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return None, None
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > LIMIT:
                        return 413, b""
                    body.extend(chunk)
                    if not message.get("more_body", False):
                        return (400 if body and not allow_body else None), bytes(body)
        except TimeoutError:
            return 400, b""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope["path"]
        raw_path = scope.get("raw_path", path.encode())
        status = self._validate_headers(scope)
        if not self._peer_allowed(scope):
            status = 400
        if status is None and (
            scope.get("query_string")
            or b"%" in raw_path
            or b"\\" in raw_path
            or b".." in raw_path.split(b"/")
        ):
            status = 400
        if status is None:
            status = self._validate_auth_headers(scope)
        body: bytes | None = b""
        if status is None:
            status, body = await self._consume_body(
                receive, allow_body=path in JSON_AUTH_PATHS and scope["method"] == "POST"
            )
            if body is None:
                return
        if status is not None:
            emit(Event.HTTP_DENIED)
            code: ErrorCode | None = (
                "request_too_large" if status == 413 else (None if status == 431 else "bad_request")
            )
            await error_response(scope, status, code)(scope, receive, send)
            return

        allowed = AUTH_PATHS.get(path, "GET" if path == "/api/v1/status" else "GET, HEAD")
        if scope["method"] not in allowed.split(", "):
            emit(Event.HTTP_DENIED)
            await error_response(scope, 405, "method_not_allowed", allowed)(scope, receive, send)
            return

        replayed = False

        async def bounded_body() -> Message:
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": body or b"", "more_body": False}

        started = False

        async def secured_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                original = list(message["headers"])
                for key, value in response_headers().items():
                    name = key.lower().encode()
                    if (
                        name != b"cache-control"
                        or message["status"] >= 400
                        or not any(header == name for header, _ in original)
                    ):
                        original = [(header, val) for header, val in original if header != name]
                        original.append((name, value.encode()))
                message["headers"] = original
            await send(message)

        try:
            await self.app(scope, bounded_body, secured_send)
        except Exception:
            emit(Event.INTERNAL_FAILURE)
            if not started:
                await error_response(scope, 500, "internal_error")(scope, receive, send)

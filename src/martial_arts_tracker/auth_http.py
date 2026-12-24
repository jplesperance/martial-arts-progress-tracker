"""Exact HTTP session operations and their exported request/response schemas."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, Request
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.responses import JSONResponse, Response

from martial_arts_tracker.accounts import PasswordError
from martial_arts_tracker.authorization import Action
from martial_arts_tracker.config import AUTHORITY, Config
from martial_arts_tracker.db import AccountIntegrityError, StorageError
from martial_arts_tracker.diagnostics import Event, emit
from martial_arts_tracker.security import AUTH_PATHS, SESSION_PREFIX, response_headers
from martial_arts_tracker.sessions import MAX_AGE, SESSION_COOKIE, SessionError, Sessions

Cookie = Annotated[
    str | None,
    Depends(APIKeyCookie(name=SESSION_COOKIE, scheme_name="SessionCookie", auto_error=False)),
]
_NO_STORE = {"schema": {"type": "string", "const": "no-store"}}
_PLAIN = {"text/plain": {"schema": {"type": "string", "maxLength": 120}}}
_MARKER = {
    "name": "X-R002-Request",
    "in": "header",
    "required": True,
    "schema": {"type": "string", "const": "1"},
}
_ORIGIN = {
    "name": "Origin",
    "in": "header",
    "required": True,
    "schema": {"type": "string", "const": f"https://{AUTHORITY}"},
}
_CSRF_PATTERN = r"^[A-Za-z0-9_-]{43}$"
_PROOF = {
    "name": "X-CSRF-Token",
    "in": "header",
    "required": True,
    "schema": {"type": "string", "pattern": _CSRF_PATTERN},
}


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{2,31}$")
    password: str = Field(min_length=1, max_length=128, json_schema_extra={"writeOnly": True})


class PasswordChangeInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    current_password: str = Field(
        min_length=1, max_length=128, json_schema_extra={"writeOnly": True}
    )
    new_password: str = Field(min_length=15, max_length=128, json_schema_extra={"writeOnly": True})


class SessionView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_id: UUID
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-z0-9][a-z0-9._-]{2,31}$")
    role: Literal["student", "instructor"]
    csrf_token: str = Field(pattern=_CSRF_PATTERN)


class AuthError(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Literal[
        "bad_request",
        "method_not_allowed",
        "request_too_large",
        "unauthenticated",
        "invalid_credentials",
        "password_policy",
        "forbidden",
        "conflict",
        "too_many_requests",
        "unavailable",
        "internal_error",
    ]
    message: str = Field(max_length=120)


_MESSAGES = {
    "bad_request": "Invalid request",
    "unauthenticated": "Sign-in required",
    "invalid_credentials": "Invalid credentials",
    "forbidden": "Access denied",
    "password_policy": "Password does not meet requirements",
    "conflict": "Session or account state conflict",
    "too_many_requests": "Try again later",
    "unavailable": "Service unavailable",
}


def _failure(error: SessionError) -> Response:
    headers = response_headers()
    if error.retry_after is not None:
        headers["Retry-After"] = str(error.retry_after)
    return JSONResponse(
        {"code": error.code, "message": _MESSAGES[error.code]}, error.status, headers
    )


def _object(items: list[tuple[str, Any]]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for name, value in items:
        if name in fields:
            raise ValueError("ambiguous JSON")
        fields[name] = value
    return fields


async def _input(request: Request) -> Any:
    return json.loads(
        (await request.body()).decode("utf-8", errors="strict"), object_pairs_hook=_object
    )


def _body(schema: type[BaseModel], *, csrf: bool) -> dict[str, Any]:
    return {
        "parameters": [_ORIGIN, _MARKER, _PROOF] if csrf else [_ORIGIN, _MARKER],
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": schema.model_json_schema()}},
        },
    }


def _headers(*, cookie: bool = False) -> dict[str, Any]:
    headers: dict[str, Any] = {"Cache-Control": _NO_STORE}
    if cookie:
        headers["Set-Cookie"] = {"required": True, "schema": {"type": "string"}}
    return headers


def _responses(
    path: str, *, code: int, view: bool, cookie: bool = False, extra: tuple[int, ...] = ()
) -> dict[int | str, dict[str, Any]]:
    responses: dict[int | str, dict[str, Any]] = {}
    common = (400, 401, 405, 413, 500, 503, *extra)
    for status in common:
        headers = _headers()
        content = {"application/json": {"schema": AuthError.model_json_schema()}}
        if status == 400 and path != SESSION_PREFIX + "/password" or status == 413:
            content.update(_PLAIN)
        if status == 405:
            headers["Allow"] = {"schema": {"type": "string", "const": AUTH_PATHS[path]}}
        if status == 429:
            headers["Retry-After"] = {
                "required": True,
                "schema": {"type": "integer", "minimum": 1, "maximum": 60},
            }
        responses[status] = {
            "description": "Bounded authentication response",
            "headers": headers,
            "content": content,
        }
    responses[417] = {"description": "Unsupported expectation (ingress parser only)"}
    responses[431] = {"description": "Headers too large", "headers": _headers(), "content": _PLAIN}
    for status in (501, 505):
        responses[status] = {
            "description": "Ingress parser rejection",
            "headers": _headers(),
            "content": _PLAIN,
        }
    success: dict[str, Any] = {"description": "Success", "headers": _headers(cookie=cookie)}
    if view:
        success["content"] = {"application/json": {"schema": SessionView.model_json_schema()}}
    responses[code] = success
    return responses


def _cookie(response: Response, value: str, *, max_age: int) -> None:
    response.set_cookie(
        SESSION_COOKIE, value, max_age=max_age, secure=True, httponly=True, samesite="strict"
    )


def register_auth_routes(app: FastAPI, config: Config) -> None:
    sessions = Sessions(config)

    @app.exception_handler(SessionError)
    async def session_failure(_request: Request, error: SessionError) -> Response:
        return _failure(error)

    @app.exception_handler(sqlite3.Error)
    @app.exception_handler(StorageError)
    async def storage_failure(_request: Request, error: StorageError | sqlite3.Error) -> Response:
        emit(
            Event.INTEGRITY_FAILED
            if isinstance(error, AccountIntegrityError)
            else Event.STORAGE_UNAVAILABLE
        )
        return _failure(SessionError(503, "unavailable"))

    @app.get(
        SESSION_PREFIX,
        operation_id="getSession",
        response_class=Response,
        responses=_responses(SESSION_PREFIX, code=200, view=True),
    )
    def session_view(cookie: Cookie) -> Response:
        return JSONResponse(asdict(sessions.use(cookie, None, Action.SESSION_VIEW)))

    @app.post(
        SESSION_PREFIX + "/login",
        operation_id="loginSession",
        response_class=Response,
        openapi_extra=_body(LoginInput, csrf=False),
        responses=_responses(
            SESSION_PREFIX + "/login", code=200, view=True, cookie=True, extra=(409, 429)
        ),
    )
    async def login(request: Request) -> Response:
        try:
            fields = LoginInput.model_validate(await _input(request))
            from starlette.concurrency import run_in_threadpool

            auth, account = await run_in_threadpool(
                sessions.login,
                fields.username,
                fields.password,
                request.cookies.get(SESSION_COOKIE),
            )
        except (ValidationError, UnicodeError, RecursionError) as exc:
            raise SessionError(400, "bad_request") from exc
        except ValueError as exc:
            if isinstance(exc, SessionError):
                raise
            raise SessionError(400, "bad_request") from exc
        response = JSONResponse(asdict(account))
        _cookie(response, auth, max_age=MAX_AGE)
        return response

    @app.post(
        SESSION_PREFIX + "/logout",
        operation_id="logoutSession",
        status_code=204,
        response_class=Response,
        openapi_extra={"parameters": [_ORIGIN, _MARKER, _PROOF]},
        responses=_responses(
            SESSION_PREFIX + "/logout", code=204, view=False, cookie=True, extra=(403,)
        ),
    )
    def logout(request: Request, cookie: Cookie) -> Response:
        sessions.use(cookie, request.headers.get("x-csrf-token"), Action.SESSION_LOGOUT)
        response = Response(status_code=204)
        _cookie(response, "", max_age=0)
        return response

    @app.post(
        SESSION_PREFIX + "/password",
        operation_id="changeSessionPassword",
        status_code=204,
        response_class=Response,
        openapi_extra=_body(PasswordChangeInput, csrf=True),
        responses=_responses(
            SESSION_PREFIX + "/password", code=204, view=False, cookie=True, extra=(403, 409, 429)
        ),
    )
    async def password(request: Request, cookie: Cookie) -> Response:
        try:
            fields = PasswordChangeInput.model_validate(await _input(request))
        except (ValueError, RecursionError) as exc:
            raise SessionError(400, "bad_request") from exc
        try:
            from starlette.concurrency import run_in_threadpool

            await run_in_threadpool(
                sessions.change_password,
                cookie,
                request.headers.get("x-csrf-token"),
                fields.current_password,
                fields.new_password,
            )
        except PasswordError as exc:
            raise SessionError(400, "password_policy") from exc
        response = Response(status_code=204)
        _cookie(response, "", max_age=0)
        return response

    @app.post(
        SESSION_PREFIX + "/activity",
        operation_id="recordSessionActivity",
        status_code=204,
        response_class=Response,
        openapi_extra={"parameters": [_ORIGIN, _MARKER, _PROOF]},
        responses=_responses(SESSION_PREFIX + "/activity", code=204, view=False, extra=(403,)),
    )
    def activity(request: Request, cookie: Cookie) -> Response:
        sessions.use(cookie, request.headers.get("x-csrf-token"), Action.SESSION_ACTIVITY)
        return Response(status_code=204)

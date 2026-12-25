"""One process owns the bounded session and credential-attempt registries."""

from __future__ import annotations

import hashlib
import hmac
import math
import secrets
import time
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from threading import Lock

from martial_arts_tracker.accounts import (
    MAX_REVISION,
    SCHEME,
    AccountStateError,
    Credential,
    LocalAccount,
    Manifest,
    Role,
    canonical_username,
    decode_opaque,
    derive_credential,
    encode_opaque,
    login_password_bytes,
    validate_password,
    verify_password,
)
from martial_arts_tracker.authorization import Action, PermissionRequest, Principal, decide
from martial_arts_tracker.config import Config
from martial_arts_tracker.db import (
    ConflictError,
    kdf_lock,
    maintenance_lock,
    open_existing,
    read_manifest,
    write_manifest,
)
from martial_arts_tracker.diagnostics import Actor, Event, emit
from martial_arts_tracker.password_policy import load_blocklist

SESSION_COOKIE = "__Host-r002-session"
IDLE = 7200
MAX_AGE = 86400
CAPACITY = 16
_DUMMY = Credential(SCHEME, encode_opaque(b"\0" * 16), encode_opaque(b"\0" * 32))


class SessionError(ValueError):
    def __init__(self, status: int, code: str, retry_after: int | None = None) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.retry_after = retry_after


class FailureWindow:
    def __init__(self) -> None:
        self.failed_at: list[float] = []
        self.blocked_until: float | None = None

    def retry_after(self, now: float) -> int | None:
        if self.blocked_until is None:
            return None
        if now >= self.blocked_until:
            self.blocked_until = None
            self.failed_at.clear()
            return None
        return math.ceil(self.blocked_until - now)

    def fail(self, now: float) -> bool:
        if self.retry_after(now) is not None:
            return False
        self.failed_at = [when for when in self.failed_at if now - when < 60]
        self.failed_at.append(now)
        if len(self.failed_at) == 5:
            self.blocked_until = now + 60
            return True
        return False


@dataclass(slots=True)
class Session:
    token_digest: bytes
    account_id: str
    role: Role
    auth_revision: int
    issued_mono: float
    last_activity_mono: float
    csrf_token: str

    def valid_at(self, now: float) -> bool:
        return now - self.issued_mono < MAX_AGE and now - self.last_activity_mono < IDLE


@dataclass(frozen=True, slots=True)
class IdentityView:
    account_id: str
    username: str
    role: Role
    csrf_token: str


def _digest(token: str | None) -> bytes:
    if token is None:
        return b""
    try:
        return hashlib.sha256(decode_opaque(token, 32)).digest()
    except AccountStateError:
        return b""


def _account(state: Manifest, session: Session) -> LocalAccount | None:
    account = state.student if session.role == Role.STUDENT else state.instructor
    if (
        account is None
        or not account.active
        or account.account_id != session.account_id
        or account.auth_revision != session.auth_revision
        or state.recovery_pending_roles
    ):
        return None
    return account


def _actor(role: Role) -> Actor:
    return Actor.STUDENT if role == Role.STUDENT else Actor.INSTRUCTOR


class Sessions:
    def __init__(self, config: Config, *, clock: Callable[[], float] = time.monotonic) -> None:
        self.config = config
        self.clock = clock
        self.lock = Lock()
        self.entries: dict[bytes, Session] = {}
        self.failures = FailureWindow()
        self.blocklist = load_blocklist()

    def _lookup(
        self, state: Manifest, digest: bytes, now: float
    ) -> tuple[Session, LocalAccount] | None:
        session = self.entries.get(digest)
        if session is None:
            return None
        account = _account(state, session)
        if account is None:
            del self.entries[digest]
            return None
        if not session.valid_at(now):
            del self.entries[digest]
            emit(Event.SESSION_EXPIRED, actor=_actor(account.role), account_id=account.account_id)
            return None
        return session, account

    def _proof(self, password: bytes, account: LocalAccount | None, failure_code: str) -> None:
        try:
            with kdf_lock(self.config.data_dir):
                with self.lock:
                    retry = self.failures.retry_after(self.clock())
                if retry is not None:
                    raise SessionError(429, "too_many_requests", retry)
                valid = verify_password(
                    password, account.credential if account and account.active else _DUMMY
                )
                if not (valid and account and account.active):
                    with self.lock:
                        triggered = self.failures.fail(self.clock())
                    emit(Event.LOGIN_FAILED)
                    if triggered:
                        emit(Event.LOGIN_THROTTLED)
                    raise SessionError(
                        401 if failure_code == "invalid_credentials" else 400, failure_code
                    )
        except ConflictError as exc:
            raise SessionError(429, "too_many_requests", 1) from exc

    def login(self, username: str, password: str, prior: str | None) -> tuple[str, IdentityView]:
        username = canonical_username(username)
        raw = login_password_bytes(password)
        presented = _digest(prior)
        with closing(open_existing(self.config.database, read_only=True)) as conn:
            conn.execute("BEGIN")
            observed = read_manifest(conn, self.config)
            if observed.recovery_pending_roles:
                raise SessionError(503, "unavailable")
            with self.lock:
                if self._lookup(observed, presented, self.clock()):
                    raise SessionError(409, "conflict")
        matched = next(
            (
                account
                for account in (observed.student, observed.instructor)
                if account is not None and account.username == username
            ),
            None,
        )
        self._proof(raw, matched, "invalid_credentials")
        if matched is None:
            raise SessionError(401, "invalid_credentials")
        with closing(open_existing(self.config.database, read_only=True)) as conn:
            conn.execute("BEGIN")
            current = read_manifest(conn, self.config)
            if observed != current:
                raise SessionError(409, "conflict")
            with self.lock:
                now = self.clock()
                if self._lookup(current, presented, now):
                    raise SessionError(409, "conflict")
                for digest in list(self.entries):
                    self._lookup(current, digest, now)
                if (
                    sum(
                        session.account_id == matched.account_id
                        for session in self.entries.values()
                    )
                    >= CAPACITY
                ):
                    raise SessionError(429, "too_many_requests", 60)
                auth = secrets.token_bytes(32)
                digest = hashlib.sha256(auth).digest()
                if digest in self.entries:
                    raise SessionError(503, "unavailable")
                csrf = secrets.token_urlsafe(32)
                self.entries[digest] = Session(
                    digest, matched.account_id, matched.role, matched.auth_revision, now, now, csrf
                )
        emit(Event.LOGIN_SUCCEEDED, actor=_actor(matched.role), account_id=matched.account_id)
        return encode_opaque(auth), IdentityView(
            matched.account_id, matched.username, matched.role, csrf
        )

    def _authorized(
        self, state: Manifest, digest: bytes, proof: str | None, action: Action
    ) -> tuple[Session, LocalAccount]:
        found = self._lookup(state, digest, self.clock())
        if found is None:
            emit(Event.AUTHORIZATION_DENIED)
            raise SessionError(401, "unauthenticated")
        session, account = found
        principal = Principal(account.account_id, account.role, account.auth_revision)
        if not decide(principal, PermissionRequest(action)).allowed or (
            action != Action.SESSION_VIEW
            and (proof is None or not _csrf_matches(proof, session.csrf_token))
        ):
            emit(
                Event.AUTHORIZATION_DENIED,
                actor=_actor(account.role),
                account_id=account.account_id,
            )
            raise SessionError(403, "forbidden")
        return found

    def use(self, token: str | None, proof: str | None, action: Action) -> IdentityView:
        digest = _digest(token)
        with closing(open_existing(self.config.database, read_only=True)) as conn:
            conn.execute("BEGIN")
            state = read_manifest(conn, self.config)
            with self.lock:
                session, account = self._authorized(state, digest, proof, action)
                if action == Action.SESSION_LOGOUT:
                    del self.entries[digest]
                    emit(
                        Event.LOGOUT_SUCCEEDED,
                        actor=_actor(account.role),
                        account_id=account.account_id,
                    )
                if action == Action.SESSION_ACTIVITY:
                    session.last_activity_mono = self.clock()
                return IdentityView(
                    account.account_id, account.username, account.role, session.csrf_token
                )

    def change_password(self, token: str | None, proof: str | None, current: str, new: str) -> None:
        digest = _digest(token)
        with maintenance_lock(self.config.data_dir, shared=True):
            with closing(open_existing(self.config.database, read_only=True)) as conn:
                conn.execute("BEGIN")
                observed = read_manifest(conn, self.config)
                with self.lock:
                    _, account = self._authorized(observed, digest, proof, Action.CHANGE_CREDENTIAL)
            self._proof(login_password_bytes(current), account, "bad_request")
            raw = validate_password(new, account.username, self.blocklist)
            try:
                with kdf_lock(self.config.data_dir):
                    credential = derive_credential(raw)
            except ConflictError as exc:
                raise SessionError(429, "too_many_requests", 1) from exc
            if account.auth_revision == MAX_REVISION:
                raise SessionError(409, "conflict")
            updated = replace(
                account,
                credential=credential,
                auth_revision=account.auth_revision + 1,
                updated_at=datetime.now(UTC).isoformat(),
            )
            with closing(open_existing(self.config.database)) as conn, conn:
                conn.execute("BEGIN IMMEDIATE")
                latest = read_manifest(conn, self.config)
                if latest != observed:
                    raise SessionError(409, "conflict")
                with self.lock:
                    self._authorized(latest, digest, proof, Action.CHANGE_CREDENTIAL)
                replacement = (
                    replace(latest, student=updated)
                    if account.role == Role.STUDENT
                    else replace(latest, instructor=updated)
                )
                write_manifest(conn, self.config, replacement)
            with self.lock:
                for key, session in list(self.entries.items()):
                    if (
                        session.account_id == account.account_id
                        and session.auth_revision <= account.auth_revision
                    ):
                        del self.entries[key]
            emit(Event.PASSWORD_CHANGED, actor=_actor(account.role), account_id=account.account_id)


def _csrf_matches(provided: str, expected: str) -> bool:
    try:
        return hmac.compare_digest(decode_opaque(provided, 32), decode_opaque(expected, 32))
    except AccountStateError:
        return False

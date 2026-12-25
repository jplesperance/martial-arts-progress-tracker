"""Guarded server-local account state transitions."""

from collections.abc import Callable
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from martial_arts_tracker.accounts import (
    MAX_REVISION,
    LocalAccount,
    Manifest,
    Role,
    canonical_username,
    derive_credential,
    validate_password,
)
from martial_arts_tracker.config import Config
from martial_arts_tracker.db import (
    ConflictError,
    kdf_lock,
    maintenance_lock,
    open_existing,
    read_manifest,
    write_manifest,
)
from martial_arts_tracker.password_policy import load_blocklist


def _target(state: Manifest, role: Role) -> LocalAccount | None:
    return state.student if role == Role.STUDENT else state.instructor


def admin_account(
    config: Config,
    action: str,
    role: Role,
    *,
    username: str | None = None,
    activate: bool | None = None,
    prompt: Callable[[], str] | None = None,
) -> LocalAccount:
    if action not in {"create", "reset-password", "disable", "enable", "reconcile"}:
        raise ValueError("unknown account operation")
    if action == "create":
        if username is None:
            raise ValueError("username required")
        username = canonical_username(username)
    if action == "reconcile" and activate is None:
        raise ValueError("recovery status required")

    with maintenance_lock(config.data_dir, shared=True):
        with closing(open_existing(config.database, read_only=True)) as conn:
            observed = read_manifest(conn, config)
        prior = _target(observed, role)
        if action == "reconcile":
            if role not in observed.recovery_pending_roles:
                raise ConflictError("account does not require reconciliation")
        elif observed.recovery_pending_roles:
            raise ConflictError("account reconciliation required")
        if (action == "create") != (prior is None):
            raise ConflictError("account slot conflicts with operation")
        other = _target(observed, Role.INSTRUCTOR if role == Role.STUDENT else Role.STUDENT)
        if action == "create" and other is not None and username == other.username:
            raise ConflictError("username unavailable")

        now = datetime.now(UTC).isoformat()
        if action in {"create", "reset-password", "reconcile"}:
            account_name = prior.username if prior is not None else username
            if account_name is None or prompt is None:
                raise ValueError("password input required")
            raw = validate_password(prompt(), account_name, load_blocklist())
            with kdf_lock(config.data_dir):
                credential = derive_credential(raw)
        elif prior is not None:
            credential = prior.credential
        else:
            raise ConflictError("account not found")

        if prior is None and username is not None:
            account = LocalAccount(str(uuid4()), username, role, True, 1, now, now, credential)
        elif prior is not None:
            if prior.auth_revision == MAX_REVISION:
                raise ConflictError("account revision exhausted")
            active = {"enable": True, "disable": False}.get(action, prior.active)
            if action in {"enable", "disable"} and active == prior.active:
                raise ConflictError("account already has the requested status")
            if action == "reconcile" and activate is not None:
                active = activate
            account = replace(
                prior,
                credential=credential,
                active=active,
                auth_revision=prior.auth_revision + 1,
                updated_at=now,
            )
        else:
            raise ConflictError("account not found")
        pending = tuple(item for item in observed.recovery_pending_roles if item != role)
        replacement = (
            replace(observed, student=account, recovery_pending_roles=pending)
            if role == Role.STUDENT
            else replace(observed, instructor=account, recovery_pending_roles=pending)
        )
        with closing(open_existing(config.database)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if read_manifest(conn, config) != observed:
                raise ConflictError("account state changed")
            write_manifest(conn, config, replacement)
        return account

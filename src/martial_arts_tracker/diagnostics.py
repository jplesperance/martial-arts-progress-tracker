"""Bounded, structured operator diagnostics with fixed event data."""

import json
import sys
from datetime import UTC, datetime
from enum import Enum, StrEnum
from uuid import UUID


class Actor(StrEnum):
    OPERATOR = "local_operator"
    STUDENT = "authenticated_student"
    INSTRUCTOR = "authenticated_instructor"
    UNVERIFIED = "unverified"
    MONITOR = "local_monitor"


class Event(Enum):
    CONFIG_INVALID = ("error", "configure", "failure", "service")
    STORAGE_UNAVAILABLE = ("error", "readiness", "failure", "storage")
    INIT_SUCCEEDED = ("info", "init", "success", "installation")
    INIT_CONFLICT = ("warning", "init", "failure", "installation")
    INIT_FAILED = ("error", "init", "failure", "installation")
    MIGRATE_SUCCEEDED = ("info", "migrate", "success", "storage")
    MIGRATE_FAILED = ("error", "migrate", "failure", "storage")
    START_REQUESTED = ("info", "start", "requested", "service")
    START_FAILED = ("error", "start", "failure", "service")
    HTTP_DENIED = ("warning", "request", "denied", "service")
    INTERNAL_FAILURE = ("error", "request", "failure", "service")

    LOGIN_SUCCEEDED = ("info", "login", "success", "account")
    LOGIN_FAILED = ("warning", "login", "denied", "account")
    LOGIN_THROTTLED = ("warning", "login", "throttled", "account")
    LOGOUT_SUCCEEDED = ("info", "logout", "revoked", "session")
    SESSION_EXPIRED = ("info", "session", "expired", "session")
    AUTHORIZATION_DENIED = ("warning", "authorize", "denied", "protected")
    PASSWORD_CHANGED = ("info", "password_change", "success", "account")
    ACCOUNT_CREATED = ("info", "account_create", "success", "account")
    ACCOUNT_RESET = ("info", "account_reset", "success", "account")
    ACCOUNT_DISABLED = ("info", "account_disable", "success", "account")
    ACCOUNT_ENABLED = ("info", "account_enable", "success", "account")
    ACCOUNT_RECONCILED = ("info", "account_reconcile", "success", "account")
    INTEGRITY_FAILED = ("error", "account_integrity", "failure", "storage")


def emit(
    event: Event,
    *,
    operator: bool = False,
    actor: Actor = Actor.UNVERIFIED,
    account_id: str | None = None,
    target_role: str | None = None,
) -> None:
    if not isinstance(event, Event) or not isinstance(actor, Actor):
        raise ValueError("invalid diagnostic event")
    actor = Actor.OPERATOR if operator else actor
    severity, operation, outcome, target = event.value
    fields = {
        "timestamp": datetime.now(UTC).isoformat(),
        "severity": severity,
        "event_code": event.name.lower(),
        "operation": operation,
        "outcome": outcome,
        "actor_attribution": actor.value,
        "target_attribution": target,
    }
    if account_id is not None:
        if actor not in {Actor.STUDENT, Actor.INSTRUCTOR}:
            raise ValueError("invalid diagnostic identity attribution")
        identity = UUID(account_id)
        if str(identity) != account_id or identity.version != 4:
            raise ValueError("invalid diagnostic identity")
        fields["account_id"] = account_id
    if target_role is not None:
        if actor != Actor.OPERATOR or target_role not in {"student", "instructor"}:
            raise ValueError("invalid diagnostic target")
        fields["target_role"] = target_role
    print(json.dumps(fields, separators=(",", ":")), file=sys.stderr, flush=True)

"""Bounded, structured operator diagnostics with fixed event data."""

import json
import sys
from datetime import UTC, datetime
from enum import Enum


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


def emit(event: Event, *, operator: bool = False) -> None:
    if not isinstance(event, Event):
        raise ValueError("invalid diagnostic event")
    severity, operation, outcome, target = event.value
    print(
        json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "severity": severity,
                "event_code": event.name.lower(),
                "operation": operation,
                "outcome": outcome,
                "actor_attribution": "local_operator" if operator else "unverified",
                "target_attribution": target,
            },
            separators=(",", ":"),
        ),
        file=sys.stderr,
        flush=True,
    )

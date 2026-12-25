"""Bounded host-only R002 journal review and protected status."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

_STATE = Path("/var/lib/r002-security-review/status.json")
_FLAG_NAMES = {"credential-throttle", "account-integrity", "account-administration", "journal-loss"}
_ADMIN = {"create", "reset-password", "disable", "enable", "reconcile"}
_CURSOR = re.compile(r"[A-Za-z0-9_=;:-]{1,1024}")
_MAX_LINES = 1000
_MAX_STATE_BYTES = 4096


class MonitorError(ValueError):
    """Local review status or journal collection failed."""


@dataclass(frozen=True, slots=True)
class MonitorState:
    journal_cursor: str | None = None
    last_success_at: str | None = None
    flags: frozenset[str] = field(default_factory=frozenset)


def is_stale(state: MonitorState, now: datetime) -> bool:
    if state.last_success_at is None:
        return True
    try:
        when = datetime.fromisoformat(state.last_success_at)
        return when.tzinfo is None or not timedelta(0) <= now - when <= timedelta(minutes=6)
    except ValueError:
        return True


def _cursor(value: object) -> str | None:
    return value if isinstance(value, str) and _CURSOR.fullmatch(value) else None


def _fields(message: object) -> dict[str, object]:
    if not isinstance(message, str) or len(message) > 4096:
        return {}
    try:
        data = json.loads(message)
        return data if isinstance(data, dict) else {}
    except (ValueError, RecursionError):
        return {}


def detect(lines: list[str], *, unavailable_cursor: bool = False) -> MonitorState:
    flags = {"journal-loss"} if unavailable_cursor or len(lines) > _MAX_LINES else set()
    cursor = None
    for line in lines[-_MAX_LINES:]:
        event = _fields(line)
        cursor = _cursor(event.get("__CURSOR")) or cursor
        message = event.get("MESSAGE")
        if (
            event.get("_UID") == "0"
            and event.get("_COMM") == "systemd-journal"
            and isinstance(message, str)
            and re.match(r"^Suppressed [0-9]+ messages from docker(?:\.service)?\b", message)
        ):
            flags.add("journal-loss")
        fields = _fields(message)
        code = fields.get("event_code")
        if (
            event.get("CONTAINER_TAG") == "r001-app"
            and event.get("_SYSTEMD_UNIT") == "docker.service"
            and event.get("_UID") == "0"
        ):
            if code == "login_throttled":
                flags.add("credential-throttle")
            if code == "integrity_failed":
                flags.add("account-integrity")
        if (
            event.get("SYSLOG_IDENTIFIER") == "r002-operator"
            and event.get("_UID") == "0"
            and code == "integrity_failed"
            and fields.get("operation") in ("key_check", "account_check")
            and fields.get("outcome") == "failure"
        ):
            flags.add("account-integrity")
        if (
            event.get("SYSLOG_IDENTIFIER") == "r002-operator"
            and event.get("_UID") == "0"
            and code == "operator_account_result"
            and fields.get("outcome") == "success"
            and isinstance(operation := fields.get("operation"), str)
            and operation in _ADMIN
            and fields.get("target_role") in ("student", "instructor")
        ):
            flags.add("account-administration")
    return MonitorState(cursor, flags=frozenset(flags))


def load(path: Path) -> MonitorState:
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return MonitorState()
    except OSError as exc:
        raise MonitorError("protected review state unavailable") from exc
    try:
        with os.fdopen(descriptor, "rb") as source:
            info = os.fstat(source.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_nlink != 1
            ):
                raise MonitorError("unsafe review state")
            data = source.read(_MAX_STATE_BYTES + 1)
        if len(data) > _MAX_STATE_BYTES:
            raise MonitorError("unexpected review state size")
        value = json.loads(data)
        if not isinstance(value, dict) or value.keys() != {
            "journal_cursor",
            "last_success_at",
            "flags",
        }:
            raise MonitorError("invalid review state")
        cursor, when, flags = value["journal_cursor"], value["last_success_at"], value["flags"]
        if (
            (cursor is not None and _cursor(cursor) is None)
            or (when is not None and not isinstance(when, str))
            or not isinstance(flags, list)
            or len(flags) > len(_FLAG_NAMES)
            or any(not isinstance(flag, str) or flag not in _FLAG_NAMES for flag in flags)
        ):
            raise MonitorError("invalid review state fields")
        return MonitorState(cursor, when, frozenset(flags))
    except (OSError, ValueError, RecursionError) as exc:
        raise MonitorError("invalid protected review state") from exc


def save(path: Path, state: MonitorState) -> None:
    staged: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as out:
            staged = Path(out.name)
            json.dump(
                {
                    "journal_cursor": state.journal_cursor,
                    "last_success_at": state.last_success_at,
                    "flags": sorted(state.flags),
                },
                out,
                separators=(",", ":"),
            )
            out.flush()
            os.fsync(out.fileno())
        os.replace(staged, path)
        staged = None
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def _journal(position: str | None) -> subprocess.CompletedProcess[str]:
    selection = (
        [f"--cursor={position}", f"--lines=+{_MAX_LINES + 2}"]
        if position
        else ["--since=10 minutes ago", f"--lines={_MAX_LINES + 1}"]
    )
    return subprocess.run(  # noqa: S603 - fixed local reader, protected cursor is validated
        [
            "/usr/bin/journalctl",
            "--no-pager",
            "--quiet",
            "--output=json",
            "--output-fields=MESSAGE,_UID,_COMM,_SYSTEMD_UNIT,SYSLOG_IDENTIFIER,CONTAINER_TAG",
            *selection,
            "CONTAINER_TAG=r001-app",
            "_SYSTEMD_UNIT=docker.service",
            "_UID=0",
            "+",
            "SYSLOG_IDENTIFIER=r002-operator",
            "_UID=0",
            "+",
            "_COMM=systemd-journal",
            "_UID=0",
        ],
        text=True,
        errors="replace",
        capture_output=True,
        timeout=30,
        check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("review", "status"))
    args = parser.parse_args()
    try:
        previous = load(_STATE)
        now = datetime.now(UTC)
        if args.operation == "status":
            stale = is_stale(previous, now)
            print(json.dumps({"stale": stale, "flags": sorted(previous.flags)}))
            return 1 if stale else 0
        scan = _journal(previous.journal_cursor)
        lines = scan.stdout.splitlines()
        unavailable = False
        if previous.journal_cursor is not None:
            if (
                not scan.returncode
                and lines
                and _fields(lines[0]).get("__CURSOR") == previous.journal_cursor
            ):
                lines = lines[1:]
            else:
                unavailable = True
                scan = _journal(None)
                lines = scan.stdout.splitlines()
        if scan.returncode:
            raise MonitorError("journal unavailable")
        found = detect(lines, unavailable_cursor=unavailable)
        save(
            _STATE,
            MonitorState(
                found.journal_cursor or (None if unavailable else previous.journal_cursor),
                datetime.now(UTC).isoformat(),
                found.flags,
            ),
        )
        if found.flags:
            print(json.dumps({"r002_security_alerts": sorted(found.flags)}))
        return 0
    except (OSError, MonitorError, subprocess.SubprocessError):
        print("R002 security review unavailable")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

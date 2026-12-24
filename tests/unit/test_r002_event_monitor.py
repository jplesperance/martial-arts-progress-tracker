"""Host detector checks only fixed trusted event categories."""

import json
from datetime import UTC, datetime, timedelta

from scripts.review_security_events import MonitorState, detect, is_stale


def entry(tag: str, code: str, **fields: str) -> str:
    return json.dumps(
        {
            "CONTAINER_TAG": tag,
            "_UID": "0",
            "_SYSTEMD_UNIT": "docker.service",
            "__CURSOR": "s=test;i=12",
            "MESSAGE": json.dumps({"event_code": code, **fields}),
        }
    )


def test_alerts_reject_untrusted_and_unrelated_events() -> None:
    result = detect(
        [
            entry("untrusted", "integrity_failed"),
            entry("r001-app", "http_denied"),
            entry("r001-app", "login_throttled"),
            entry("r001-app", "integrity_failed"),
            json.dumps(
                {
                    "__CURSOR": "s=test;i=13",
                    "_UID": "0",
                    "SYSLOG_IDENTIFIER": "r002-operator",
                    "MESSAGE": json.dumps(
                        {
                            "event_code": "operator_account_result",
                            "outcome": "success",
                            "operation": "disable",
                            "target_role": "student",
                        }
                    ),
                }
            ),
        ]
    )
    assert result.flags == {"credential-throttle", "account-integrity", "account-administration"}
    assert result.journal_cursor == "s=test;i=13"


def test_missing_or_stale_status_has_exact_boundary() -> None:
    now = datetime(2026, 12, 24, tzinfo=UTC)
    assert is_stale(MonitorState(), now)
    assert not is_stale(MonitorState(last_success_at=(now - timedelta(minutes=6)).isoformat()), now)
    assert is_stale(MonitorState(last_success_at=(now - timedelta(seconds=361)).isoformat()), now)


def test_review_status_and_cursor_fallback(tmp_path, monkeypatch, capsys) -> None:
    import sys
    from subprocess import CompletedProcess

    from scripts import review_security_events as monitor

    path = tmp_path / "status.json"
    monkeypatch.setattr(monitor, "_STATE", path)
    monkeypatch.setattr(sys, "argv", ["review-security-events", "status"])
    assert monitor.main() == 1
    assert json.loads(capsys.readouterr().out) == {"stale": True, "flags": []}
    monitor.save(path, MonitorState(journal_cursor="s=old;i=1"))
    attempted = []

    def collect(cursor):
        attempted.append(cursor)
        return (
            CompletedProcess([], 0, entry("r001-app", "http_denied"), "")
            if cursor
            else CompletedProcess([], 0, entry("r001-app", "integrity_failed"), "")
        )

    monkeypatch.setattr(monitor, "_journal", collect)
    monkeypatch.setattr(sys, "argv", ["review-security-events", "review"])
    assert monitor.main() == 0
    assert attempted == ["s=old;i=1", None]
    assert monitor.load(path).flags == {"account-integrity", "journal-loss"}
    assert "r002_security_alerts" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["review-security-events", "status"])
    assert monitor.main() == 0
    assert json.loads(capsys.readouterr().out)["stale"] is False
    path.write_bytes(b"invalid state")
    assert monitor.main() == 1
    assert capsys.readouterr().out == "R002 security review unavailable\n"


def test_journal_subprocess_uses_the_cursor_and_fixed_scope(monkeypatch) -> None:
    from subprocess import CompletedProcess

    from scripts import review_security_events as monitor

    def capture(args, **kwargs):
        assert args[0] == "/usr/bin/journalctl"
        assert "--cursor=s=test;i=1" in args
        assert "--lines=+1002" in args
        assert "_SYSTEMD_UNIT=docker.service" in args
        assert "CONTAINER_TAG=r001-app" in args
        assert kwargs["timeout"] == 30
        return CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(monitor.subprocess, "run", capture)
    assert monitor._journal("s=test;i=1").returncode == 0


def test_untrusted_metadata_cannot_set_app_alert() -> None:
    fake = json.loads(entry("r001-app", "integrity_failed"))
    fake["_UID"] = "1000"
    fake["_SYSTEMD_UNIT"] = "user@1000.service"
    assert not detect([json.dumps(fake)]).flags


def test_saved_cursor_is_not_reprocessed_when_there_are_no_new_events(
    tmp_path, monkeypatch
) -> None:
    import sys
    from subprocess import CompletedProcess

    from scripts import review_security_events as monitor

    path = tmp_path / "status.json"
    monkeypatch.setattr(monitor, "_STATE", path)
    prior = "s=test;i=12"
    monitor.save(path, MonitorState(journal_cursor=prior))
    monkeypatch.setattr(sys, "argv", ["review-security-events", "review"])
    monkeypatch.setattr(
        monitor,
        "_journal",
        lambda _: CompletedProcess([], 0, entry("r001-app", "integrity_failed"), ""),
    )
    assert monitor.main() == 0
    current = monitor.load(path)
    assert current.journal_cursor == prior and not current.flags


def test_only_trusted_operator_key_failure_triggers_integrity_alert() -> None:
    event = {
        "SYSLOG_IDENTIFIER": "r002-operator",
        "_UID": "0",
        "MESSAGE": json.dumps(
            {"event_code": "integrity_failed", "operation": "key_check", "outcome": "failure"}
        ),
    }
    assert detect([json.dumps(event)]).flags == {"account-integrity"}
    event["MESSAGE"] = json.dumps(
        {"event_code": "integrity_failed", "operation": "account_check", "outcome": "failure"}
    )
    assert detect([json.dumps(event)]).flags == {"account-integrity"}
    assert not detect([json.dumps({**event, "_UID": "1000"})]).flags
    assert not detect([json.dumps({**event, "MESSAGE": '{"event_code":"integrity_failed"}'})]).flags

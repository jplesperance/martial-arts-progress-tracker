"""Host reviewer sanitizes and bounds evidence in the private status file."""

import json
from pathlib import Path

import pytest

from scripts.review_security_events import MonitorError, MonitorState, detect, load, save


def test_detector_reports_bounded_observed_loss() -> None:
    entry = json.dumps(
        {
            "__CURSOR": "s=test;i=1",
            "_UID": "0",
            "_COMM": "systemd-journal",
            "MESSAGE": "Suppressed 123 messages from docker.service",
        }
    )
    found = detect([entry, "not valid json"], unavailable_cursor=True)
    assert found.flags == {"journal-loss"}
    assert found.journal_cursor == "s=test;i=1"


def test_host_state_refuses_unprotected_file(tmp_path: Path) -> None:
    path = tmp_path / "status.json"
    save(path, MonitorState())
    assert path.stat().st_mode & 0o777 == 0o600
    assert load(path) == MonitorState()
    path.chmod(0o644)
    with pytest.raises(MonitorError):
        load(path)


def test_host_state_fails_closed_on_extra_fields_or_malformed_cursor(tmp_path: Path) -> None:
    path = tmp_path / "status.json"
    save(path, MonitorState())
    path.write_text('{"journal_cursor":"--option=bad/path","last_success_at":null,"flags":[]}')
    with pytest.raises(MonitorError):
        load(path)
    path.write_text('{"journal_cursor":null,"last_success_at":null,"flags":[],"extra":42}')
    with pytest.raises(MonitorError):
        load(path)

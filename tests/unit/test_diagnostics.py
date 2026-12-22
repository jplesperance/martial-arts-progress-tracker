import json

from martial_arts_tracker.diagnostics import Event, emit


def test_structured_diagnostic(capsys) -> None:
    emit(Event.STORAGE_UNAVAILABLE)
    item = json.loads(capsys.readouterr().err)
    assert item["event_code"] == "storage_unavailable"
    assert item["actor_attribution"] == "unverified"
    assert item["target_attribution"] == "storage"
    assert item["outcome"] == "failure"
    assert item["timestamp"].endswith("+00:00")

"""The log schema admits only bounded trusted contextual fields."""

import json

import pytest

from martial_arts_tracker.diagnostics import Actor, Event, emit


def test_account_event_shape_and_redaction(capsys: pytest.CaptureFixture[str]) -> None:
    emit(
        Event.LOGIN_SUCCEEDED,
        actor=Actor.STUDENT,
        account_id="844702de-3ddd-40f1-b219-ea5cd72ded30",
    )
    event = json.loads(capsys.readouterr().err)
    assert event["actor_attribution"] == "authenticated_student"
    assert event["account_id"] == "844702de-3ddd-40f1-b219-ea5cd72ded30"
    assert event["event_code"] == "login_succeeded"
    with pytest.raises(ValueError):
        emit(Event.LOGIN_FAILED, account_id="untrusted input\n")
    assert not capsys.readouterr().err

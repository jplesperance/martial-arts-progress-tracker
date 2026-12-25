"""Allowlisted event attribution protects log consumers."""

import json

import pytest

from martial_arts_tracker.diagnostics import Actor, Event, emit


def test_fixed_operator_target(capsys: pytest.CaptureFixture[str]) -> None:
    emit(Event.ACCOUNT_DISABLED, actor=Actor.OPERATOR, target_role="student")
    item = json.loads(capsys.readouterr().err)
    assert item["target_role"] == "student"
    assert "account_id" not in item
    with pytest.raises(ValueError):
        emit(Event.LOGIN_FAILED, target_role="username\nsmuggled")
    assert not capsys.readouterr().err

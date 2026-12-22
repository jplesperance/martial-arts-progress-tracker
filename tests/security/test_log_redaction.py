import pytest

from martial_arts_tracker.diagnostics import emit


def test_reject_untrusted_event(capsys) -> None:
    with pytest.raises(ValueError):
        emit("secret=should-never-appear")  # type: ignore[arg-type]
    assert "should-never-appear" not in capsys.readouterr().err

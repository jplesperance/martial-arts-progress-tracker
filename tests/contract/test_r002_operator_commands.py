"""Guarded CLI contract uses fixed role/action and hidden prompt."""

from martial_arts_tracker import __main__ as cli
from martial_arts_tracker.config import Config


def test_cli_rejects_wrong_role_and_no_terminal(app_config: Config, monkeypatch) -> None:
    monkeypatch.setattr(Config, "from_environment", lambda: app_config)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False)
    assert cli.main(["account"]) == 2
    assert cli.main(["account", "remove", "student"]) == 2
    assert cli.main(["account", "create", "admin", "someone"]) == 2
    assert cli.main(["account", "reconcile", "student", "arbitrary"]) == 2
    assert cli.main(["account", "create", "student", "student-test"]) == 2


def test_cli_accounts_use_hidden_prompt_and_fixed_results(app_config: Config, monkeypatch) -> None:
    monkeypatch.setattr(Config, "from_environment", lambda: app_config)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: "A synthetic credential")
    assert cli.main(["account", "create", "student", "student-test"]) == 0
    assert cli.main(["account", "create", "student", "other"]) == 3
    assert cli.main(["account", "disable", "student"]) == 0
    assert cli.main(["account", "disable", "student"]) == 3
    values = iter(["First synthetic credential", "Different synthetic credential"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: next(values))
    assert cli.main(["account", "reset-password", "student"]) == 2

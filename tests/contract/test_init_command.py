from pathlib import Path

from martial_arts_tracker.__main__ import main


def test_init_exit_codes(tmp_path: Path, account_key_path: Path, monkeypatch) -> None:
    for key, value in {
        "R001_DATA_DIR": str(tmp_path),
        "R002_ACCOUNT_KEY_FILE": str(account_key_path),
        "R001_INSTALLATION_ID": "cdbd829b-2578-4fe4-8d30-1b3d26cb984b",
        "R001_PROXY_PEER": "172.31.80.2",
        "R001_BUILD_VERSION": "test",
    }.items():
        monkeypatch.setenv(key, value)
    assert main(["init"]) == 0
    assert main(["init"]) == 3
    monkeypatch.setenv("R001_INSTALLATION_ID", "invalid")
    assert main(["init"]) == 2
    assert main(["bad-command"]) == 2

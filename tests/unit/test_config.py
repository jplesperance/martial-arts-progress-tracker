from pathlib import Path

import pytest

from martial_arts_tracker.config import Config, ConfigError

IDENTITY = "cdbd829b-2578-4fe4-8d30-1b3d26cb984b"


def profile(directory: Path) -> dict[str, str]:
    return {
        "R001_DATA_DIR": str(directory),
        "R002_ACCOUNT_KEY_FILE": str(directory / "test-key"),
        "R001_INSTALLATION_ID": IDENTITY,
        "R001_PROXY_PEER": "172.31.80.2",
        "R001_BUILD_VERSION": "0.1.0-test",
    }


def test_valid_configuration(tmp_path: Path) -> None:
    cfg = Config.from_mapping(profile(tmp_path))
    assert cfg.database == tmp_path / "tracker.sqlite3"
    assert cfg.installation_id == IDENTITY
    assert str(cfg.proxy_peer) == "172.31.80.2"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("R001_DATA_DIR", "relative"),
        ("R001_DATA_DIR", "/not-present-r001"),
        ("R001_INSTALLATION_ID", "not-a-uuid"),
        ("R001_PROXY_PEER", "127.0.0.1"),
        ("R001_BUILD_VERSION", "\ninvalid"),
    ],
)
def test_invalid_configuration(tmp_path: Path, key: str, value: str) -> None:
    env = profile(tmp_path)
    env[key] = value
    with pytest.raises(ConfigError):
        Config.from_mapping(env)


def test_missing_field(tmp_path: Path) -> None:
    env = profile(tmp_path)
    del env["R001_INSTALLATION_ID"]
    with pytest.raises(ConfigError):
        Config.from_mapping(env)


def test_protected_directory(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir(mode=0o700)
    link = tmp_path / "link"
    link.symlink_to(target)
    with pytest.raises(ConfigError):
        Config.from_mapping(profile(link))
    target.chmod(0o777)
    with pytest.raises(ConfigError):
        Config.from_mapping(profile(target))

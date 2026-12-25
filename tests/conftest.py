"""Shared configuration for isolated synthetic test scenarios."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import initialize


@pytest.fixture
def account_key_path(tmp_path: Path) -> Path:
    path = tmp_path / "synthetic-account-key"
    path.write_bytes(b"k" * 32)
    path.chmod(0o400)
    return path


@pytest.fixture
def app_config(tmp_path: Path, account_key_path: Path) -> Config:
    cfg = Config(
        tmp_path,
        "cdbd829b-2578-4fe4-8d30-1b3d26cb984b",
        "172.31.80.2",
        "test-version",
        account_key_path,
    )
    initialize(cfg)
    return cfg


@pytest.fixture
def static_assets(tmp_path: Path) -> Path:
    path = tmp_path / "dist"
    path.mkdir()
    (path / "index.html").write_text("<html><body>Black Tiger Martial Arts Tracker</body></html>")
    (path / ".vite").mkdir()
    (path / "assets").mkdir()
    (path / "assets" / "index-12345678.js").write_text("console.log('fixture');")
    (path / ".vite" / "manifest.json").write_text(
        '{"index.html":{"file":"assets/index-12345678.js","isEntry":true}}'
    )
    return path


@pytest.fixture
def client(app_config: Config, static_assets: Path) -> TestClient:
    from martial_arts_tracker.app import create_app

    return TestClient(
        create_app(app_config, static_assets),
        base_url="https://tracker.home.arpa",
        client=("172.31.80.2", 12345),
    )


@pytest.fixture
def candidate_url() -> str:
    import os
    from urllib.parse import urlsplit

    value = os.environ.get("R001_TEST_URL")
    if not value or urlsplit(value) != urlsplit("https://tracker.home.arpa"):
        pytest.fail("authorized isolated HTTPS candidate fixture is required")
    return value

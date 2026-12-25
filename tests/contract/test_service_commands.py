import json
import sqlite3
import ssl
from contextlib import closing
from unittest.mock import Mock, patch

import pytest

from martial_arts_tracker.__main__ import check, main, serve
from martial_arts_tracker.config import APPLICATION


def test_failed_check_when_config_missing(monkeypatch) -> None:
    monkeypatch.delenv("R001_DATA_DIR", raising=False)
    assert main(["check"]) != 0
    assert main(["serve"]) != 0


def test_check_requires_verified_loopback_and_exact_version(app_config, tmp_path) -> None:
    with (
        patch("martial_arts_tracker.__main__.tls_file", return_value=tmp_path / "fixture"),
        patch("martial_arts_tracker.__main__.ssl.create_default_context") as trust,
        patch("martial_arts_tracker.__main__.http.client.HTTPSConnection") as https,
    ):
        context = trust.return_value
        response = https.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = (
            '{"application":"' + APPLICATION + '","version":"test-version","status":"ready"}'
        ).encode()
        assert check(app_config) == 0
        trust.assert_called_once_with(cafile=str(tmp_path / "fixture"))
        assert context.minimum_version == ssl.TLSVersion.TLSv1_2
        context.load_cert_chain.assert_called_once()
        https.assert_called_once_with("127.0.0.1", 8000, timeout=3, context=context)
        https.return_value.request.assert_called_once_with(
            "GET", "/api/v1/status", headers={"Host": "tracker.home.arpa"}
        )
        response.read.return_value = response.read.return_value.replace(b"test-version", b"other")
        assert check(app_config) == 1
        response.status = 503
        assert check(app_config) == 1


def test_serve_requires_client_certificate_and_disables_forwarding(app_config, tmp_path) -> None:
    with (
        patch("martial_arts_tracker.__main__.tls_file", return_value=tmp_path / "fixture"),
        patch("martial_arts_tracker.__main__.uvicorn.Config") as config,
        patch("martial_arts_tracker.__main__.uvicorn.Server") as server,
    ):
        server.return_value = Mock(started=True)
        assert serve(app_config) == 0
        settings = config.call_args.kwargs
        assert settings["ssl_cert_reqs"] == ssl.CERT_REQUIRED
        assert settings["proxy_headers"] is False
        assert settings["port"] == 8000
        assert settings["workers"] == 1
        server.return_value.run.assert_called_once()


def test_tls_files_require_private_owned_regular_files(tmp_path, monkeypatch) -> None:
    from martial_arts_tracker.__main__ import tls_file
    from martial_arts_tracker.config import ConfigError

    monkeypatch.setenv("R001_TLS_DIR", str(tmp_path))
    tmp_path.chmod(0o700)
    key = tmp_path / "probe.key"
    key.write_text("synthetic fixture")
    key.chmod(0o600)
    assert tls_file("probe.key", private=True) == key
    key.chmod(0o644)
    with pytest.raises(ConfigError):
        tls_file("probe.key", private=True)
    key.unlink()
    other = tmp_path / "other"
    other.touch()
    key.symlink_to(other)
    with pytest.raises(ConfigError):
        tls_file("probe.key", private=True)
    with pytest.raises(ConfigError):
        tls_file("missing")
    monkeypatch.setenv("R001_TLS_DIR", "relative")
    with pytest.raises(ConfigError):
        tls_file("probe.key", private=True)
    monkeypatch.setenv("R001_TLS_DIR", str(tmp_path))
    tmp_path.chmod(0o755)
    with pytest.raises(ConfigError):
        tls_file("probe.key", private=True)


def test_probe_rejects_oversized_invalid_and_unreachable_status(app_config, tmp_path) -> None:
    with (
        patch("martial_arts_tracker.__main__.tls_file", return_value=tmp_path / "fixture"),
        patch("martial_arts_tracker.__main__.ssl.create_default_context"),
        patch("martial_arts_tracker.__main__.http.client.HTTPSConnection") as https,
    ):
        response = https.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b"x" * 1024
        assert check(app_config) == 1
        response.read.return_value = b"not JSON"
        assert check(app_config) == 1
        https.return_value.request.side_effect = OSError("unreachable")
        assert check(app_config) == 1
        assert https.return_value.close.call_count == 3


def test_operator_service_and_migration_fail_closed_on_storage_error(
    app_config, monkeypatch
) -> None:
    from martial_arts_tracker.config import Config
    from martial_arts_tracker.db import StorageError

    monkeypatch.setattr(Config, "from_environment", lambda: app_config)
    with patch("martial_arts_tracker.__main__.serve", side_effect=StorageError("synthetic")):
        assert main(["serve"]) == 1
    with patch("martial_arts_tracker.__main__.migrate", side_effect=StorageError("synthetic")):
        assert main(["migrate"]) == 1


@pytest.mark.parametrize(
    "damage", ["manifest", "invalid_mac_length", "missing_row", "missing_table", "wrong_key"]
)
@pytest.mark.parametrize("command", ["serve", "migrate"])
def test_integrity_failure_is_detected_before_serving(
    app_config, monkeypatch, capsys, command, damage
):
    from scripts.review_security_events import detect

    if damage == "wrong_key":
        app_config.key_file.chmod(0o600)
        app_config.key_file.write_bytes(b"Z" * 32)
        app_config.key_file.chmod(0o400)
    else:
        with closing(sqlite3.connect(app_config.database)) as db, db:
            if damage == "manifest":
                db.execute("UPDATE account_state SET mac=zeroblob(32)")
            elif damage == "invalid_mac_length":
                db.execute("PRAGMA ignore_check_constraints=ON")
                db.execute("UPDATE account_state SET mac=zeroblob(1)")
            elif damage == "missing_table":
                db.execute("DROP TABLE account_state")
            else:
                db.execute("DELETE FROM account_state")
    monkeypatch.setattr("martial_arts_tracker.__main__.Config.from_environment", lambda: app_config)
    assert main([command]) == 1
    events = capsys.readouterr().err.splitlines()
    assert [json.loads(line)["event_code"] for line in events] == [
        "integrity_failed",
        "start_failed" if command == "serve" else "migrate_failed",
    ]
    rows = [
        json.dumps(
            {
                "_UID": "0",
                "_SYSTEMD_UNIT": "docker.service",
                "CONTAINER_TAG": "r001-app",
                "MESSAGE": line,
            }
        )
        for line in events
    ]
    assert detect(rows).flags == {"account-integrity"}
    assert str(app_config.key_file) not in "".join(events)


@pytest.mark.parametrize("path", ["/", "/api/v1/status"])
def test_readiness_and_shell_report_integrity_failure(client, app_config, capsys, path):
    with closing(sqlite3.connect(app_config.database)) as db, db:
        db.execute("UPDATE account_state SET mac=zeroblob(32)")
    assert client.get(path).status_code == 503
    assert "integrity_failed" in [
        json.loads(line)["event_code"] for line in capsys.readouterr().err.splitlines()
    ]


def test_storage_corruption_triggers_alert_but_lock_contention_does_not(app_config):
    from martial_arts_tracker.db import (
        AccountIntegrityError,
        StorageError,
        _validate_schema,
        read_manifest,
    )

    connection = Mock()
    connection.execute.return_value.fetchall.return_value = [("invalid database",)]
    with pytest.raises(AccountIntegrityError):
        _validate_schema(connection, app_config.installation_id)
    connection.execute.side_effect = sqlite3.OperationalError("database is locked")
    with pytest.raises(StorageError) as exc:
        read_manifest(connection, app_config)
    assert not isinstance(exc.value, AccountIntegrityError)

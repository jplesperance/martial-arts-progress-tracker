import ssl
from unittest.mock import Mock, patch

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
    import pytest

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

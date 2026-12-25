import json
import subprocess
from pathlib import Path

from martial_arts_tracker.__main__ import main


def test_migrate_current_head(app_config, monkeypatch) -> None:
    for key, value in {
        "R001_DATA_DIR": str(app_config.data_dir),
        "R002_ACCOUNT_KEY_FILE": str(app_config.key_file),
        "R001_INSTALLATION_ID": app_config.installation_id,
        "R001_PROXY_PEER": app_config.proxy_peer,
        "R001_BUILD_VERSION": app_config.version,
    }.items():
        monkeypatch.setenv(key, value)
    assert main(["migrate"]) == 0
    assert main(["migrate", "unsupported"]) == 2
    recovery = next(app_config.data_dir.glob(".pre-migrate-*"))
    app_config.database.unlink()
    assert main(["migrate", "--recover", recovery.name]) == 0
    assert app_config.database.is_file()
    assert main(["migrate", "--recover", "../invalid"]) == 2


def test_unmounted_maintenance_is_denied(tmp_path: Path) -> None:
    profile = tmp_path / "profile"
    profile.write_text(
        Path("deploy/profile.env.example")
        .read_text()
        .replace("sha256:replace-with-approved-local-image-id", "sha256:" + "a" * 64)
        .replace("example-interface", "fixture0")
    )
    profile.chmod(0o600)
    for operation in ("migrate", "replace"):
        result = subprocess.run(  # noqa: S603 - fixed local guard test
            [
                "/bin/bash",
                "deploy/guarded-compose",
                "--env-file",
                str(profile),
                "--project-name",
                "r001-verify",
                operation,
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 2
        assert "expected protected device unavailable" in result.stderr


def test_replace_stop_recreate_and_failure_stop_order() -> None:
    script = """
source deploy/guarded-compose
mock_compose() {
    printf '%s\\n' "$*"
    if [[ $1 == exec ]]; then return 1; fi
}
compose=(mock_compose)
operation=replace
maintenance_args=()
operate_guarded_service /bin/true
"""
    result = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True)  # noqa: S603
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "stop",
        "config --quiet",
        "up -d --no-build --pull never --wait --wait-timeout 60 --force-recreate",
        "exec -T app python -m martial_arts_tracker check",
        "stop",
    ]


def test_migrate_recovery_stops_before_fixed_offline_command() -> None:
    script = """
source deploy/guarded-compose
mock_compose() {
    if [[ $1 == ps ]]; then printf '%s\\n' "$*" >&2; else printf '%s\\n' "$*"; fi
}
compose=(mock_compose)
operation=migrate
maintenance_args=(--recover .pre-migrate-fixture)
operate_guarded_service /bin/false
"""
    result = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True)  # noqa: S603
    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "stop",
        "run --rm --no-deps --pull never app migrate --recover .pre-migrate-fixture",
    ]
    assert result.stderr.strip() == "ps --status running -q app"


def test_guard_reports_invalid_key_without_disclosing_path() -> None:
    script = """
source deploy/guarded-compose
logger() {
    [[ $1 == -t && $2 == r002-operator && $3 == -- ]] || return 1
    printf '%s\n' "$4"
}
reject_key 'invalid account key path'
"""
    result = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True)  # noqa: S603
    assert result.returncode == 2
    event = json.loads(result.stdout)
    assert event.pop("timestamp").endswith("Z")
    assert event == {
        "severity": "error",
        "event_code": "integrity_failed",
        "operation": "key_check",
        "outcome": "failure",
        "actor_attribution": "local_operator",
        "target_attribution": "storage",
    }

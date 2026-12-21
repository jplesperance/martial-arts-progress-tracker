import subprocess
from pathlib import Path


def test_guard_rejects_unknown_command(tmp_path: Path) -> None:
    result = subprocess.run(  # noqa: S603 - fixed argv for isolated wrapper denial tests
        [
            "/bin/bash",
            "deploy/guarded-compose",
            "--env-file",
            str(tmp_path / "missing"),
            "--project-name",
            "r001-verify",
            "unknown",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "unknown" not in result.stderr or "invalid" in result.stderr.lower()


def test_guard_rejects_missing_profile(tmp_path: Path) -> None:
    result = subprocess.run(  # noqa: S603 - fixed argv for isolated wrapper denial tests
        [
            "/bin/bash",
            "deploy/guarded-compose",
            "--env-file",
            str(tmp_path / "missing"),
            "--project-name",
            "r001-verify",
            "start",
        ],
        capture_output=True,
    )
    assert result.returncode == 2


def test_mocked_guard_stop_status_and_unmounted_start(tmp_path: Path, monkeypatch) -> None:
    profile = tmp_path / "profile"
    profile.write_text(
        Path("deploy/profile.env.example")
        .read_text()
        .replace("sha256:replace-with-approved-local-image-id", "sha256:" + "a" * 64)
        .replace("example-interface", "fixture0")
    )
    profile.chmod(0o600)
    tmp_path.chmod(0o700)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "docker-arguments"
    docker = bin_dir / "docker"
    docker.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$GUARD_TEST_LOG"\n')
    docker.chmod(0o700)
    import os

    monkeypatch.setenv("PATH", str(bin_dir) + ":" + os.environ["PATH"])
    monkeypatch.setenv("GUARD_TEST_LOG", str(log))
    command = [
        "/bin/bash",
        "deploy/guarded-compose",
        "--env-file",
        str(profile),
        "--project-name",
        "r001-verify",
    ]
    for operation in ("stop", "status"):
        result = subprocess.run(command + [operation], capture_output=True, text=True)  # noqa: S603
        assert result.returncode == 0, result.stderr
    calls = log.read_text().splitlines()
    assert [call.rsplit(" ", 1)[1] for call in calls] == ["stop", "ps", "100", "check"]
    result = subprocess.run(command + ["start"], capture_output=True, text=True)  # noqa: S603
    assert result.returncode == 2
    assert "expected protected device unavailable" in result.stderr
    assert log.read_text().splitlines() == calls
    profile.chmod(0o644)
    result = subprocess.run(command + ["stop"], capture_output=True, text=True)  # noqa: S603
    assert result.returncode == 2
    assert log.read_text().splitlines() == calls

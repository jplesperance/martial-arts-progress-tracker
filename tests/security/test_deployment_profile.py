import subprocess
from pathlib import Path


def test_guard_rejects_untrusted_project_name(tmp_path: Path) -> None:
    result = subprocess.run(  # noqa: S603 - fixed argv for isolated wrapper denial tests
        [
            "/bin/bash",
            "deploy/guarded-compose",
            "--env-file",
            str(tmp_path / "missing"),
            "--project-name",
            "../unsafe",
            "start",
        ],
        capture_output=True,
    )
    assert result.returncode == 2


def test_profile_rejects_shell_content_and_duplicate_fields(tmp_path: Path) -> None:
    tmp_path.chmod(0o700)
    profile = tmp_path / "profile"
    for entry in ("R001_INSTALLATION_ID=$(id)", "R001_HOST_IPV4=192.0.2.20", "R001_UNKNOWN=x"):
        profile.write_text(Path("deploy/profile.env.example").read_text() + entry + "\n")
        profile.chmod(0o600)
        result = subprocess.run(  # noqa: S603
            [
                "/bin/bash",
                "deploy/guarded-compose",
                "--env-file",
                str(profile),
                "--project-name",
                "r001-verify",
                "stop",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 2
        assert entry not in result.stderr

import hashlib
import re
import subprocess
from pathlib import Path

import pytest
import yaml


def test_ci_uses_immutable_actions_and_always_running_aggregate() -> None:
    ci = yaml.safe_load(Path(".github/workflows/ci.yml").read_text())
    jobs = ci["jobs"]
    required = {
        "python-quality",
        "python-tests",
        "frontend-quality",
        "security-static",
        "dependency-audit",
        "review-binding",
        "feature-verification",
    }
    assert set(jobs["integration-readiness"]["needs"]) == required
    assert jobs["integration-readiness"]["if"] == "always()"
    for path in Path(".github/workflows").glob("*.yml"):
        workflow = yaml.safe_load(path.read_text())
        assert workflow["permissions"] == {"contents": "read"}
        for action in re.findall(r"uses:\s*([^\s]+)", path.read_text()):
            assert re.search(r"@[0-9a-f]{40}$", action) or action.startswith("./.github/workflows/")
    assert (
        "release-verification"
        in yaml.safe_load(Path(".github/workflows/release.yml").read_text())["jobs"]
    )


def test_gate_workflows_use_candidate_events_and_fresh_release_gate() -> None:
    ci = yaml.safe_load(Path(".github/workflows/ci.yml").read_text())
    assert "pull_request" in ci["on"] and "merge_group" in ci["on"]
    binding = ci["jobs"]["review-binding"]
    assert set(binding["needs"]) == {
        "python-quality",
        "python-tests",
        "frontend-quality",
        "security-static",
        "dependency-audit",
    }
    assert set(ci["jobs"]["feature-verification"]["needs"]) == {
        "dependency-audit",
        "review-binding",
    }
    assert binding["if"] == ci["jobs"]["feature-verification"]["if"]
    assert "environment" not in binding
    assert binding["outputs"] == {
        "commit": "${{ steps.bind.outputs.commit }}",
        "sha256": "${{ steps.bind.outputs.sha256 }}",
    }
    assert "aggregate" in ci["jobs"]["feature-verification"]["steps"][-3]["run"]
    release = yaml.safe_load(Path(".github/workflows/release.yml").read_text())
    assert release["jobs"]["release-verification"]["with"]["gate"] == "G05"
    assert ci["on"]["workflow_call"]["secrets"] == {"R001_EVIDENCE_PRIVATE_KEY": {"required": True}}
    assert release["jobs"]["release-verification"]["secrets"] == {
        "R001_EVIDENCE_PRIVATE_KEY": "${{ secrets.R001_EVIDENCE_PRIVATE_KEY }}"
    }


def test_public_ci_uploads_only_encrypted_successful_candidate_evidence() -> None:
    ci = yaml.safe_load(Path(".github/workflows/ci.yml").read_text())
    for name in ("security-static", "dependency-audit"):
        steps = ci["jobs"][name]["steps"]
        uploads = [
            step for step in steps if step.get("uses", "").startswith("actions/upload-artifact@")
        ]
        assert len(uploads) == 1
        if name == "dependency-audit":
            assert "if" not in uploads[0]
        else:
            assert uploads[0]["if"] == "always() && steps.seal-static.outcome == 'success'"
        assert uploads[0]["with"]["path"].endswith(".tar.gpg")
        assert any("transport.sh seal" in step.get("run", "") for step in steps)
    review_job = ci["jobs"]["feature-verification"]
    assert "r001-isolated-review" in review_job["environment"]
    assert "r001-release-review" in review_job["environment"]
    assert "head.repo.full_name == github.repository" in review_job["if"]
    decrypt = next(
        step for step in review_job["steps"] if "R001_EVIDENCE_PRIVATE_KEY" in step.get("env", {})
    )
    assert "secrets.R001_EVIDENCE_PRIVATE_KEY" in decrypt["env"]["R001_EVIDENCE_PRIVATE_KEY"]
    assert decrypt["env"]["R001_REVIEW_COMMIT"] == "${{ needs.review-binding.outputs.commit }}"
    assert decrypt["env"]["R001_REVIEW_SHA256"] == "${{ needs.review-binding.outputs.sha256 }}"
    assert "sha256sum --check" in decrypt["run"] and "git show" in decrypt["run"]
    assert all(
        "R001_EVIDENCE_PRIVATE_KEY" not in step.get("env", {})
        for name, job in ci["jobs"].items()
        if name != "feature-verification"
        for step in job["steps"]
    )


@pytest.mark.parametrize("gate", ["G04", "G05"])
def test_review_binding_resolves_only_exact_run_attempt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gate: str
) -> None:
    script = Path("deploy/evidence/bind-review.sh").resolve()
    origin = tmp_path / "origin"
    origin.mkdir()
    checkout = tmp_path / "checkout"
    checkout.mkdir()

    def git(cwd: Path, *args: str) -> str:
        return subprocess.run(  # noqa: S603 - fixed test commands and disposable paths
            ["/usr/bin/git", *args], cwd=cwd, check=True, capture_output=True, text=True
        ).stdout.strip()

    git(origin, "init")
    git(origin, "config", "user.email", "test@example.invalid")
    git(origin, "config", "user.name", "R001 review test")
    ciphertext = b"synthetic encrypted evidence"
    (origin / "review.tar.gpg").write_bytes(ciphertext)
    git(origin, "add", "review.tar.gpg")
    git(origin, "commit", "-m", "Synthetic evidence")
    commit = git(origin, "rev-parse", "HEAD")
    git(origin, "branch", f"r001-evidence/{gate.lower()}-123-2")
    git(checkout, "init")
    git(checkout, "remote", "add", "origin", str(origin))
    output = tmp_path / "outputs"
    monkeypatch.setenv("R001_GATE", gate)
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    result = subprocess.run(  # noqa: S603 - fixed local script and disposable repository
        ["/bin/bash", str(script)], cwd=checkout, capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 0, result.stderr
    assert output.read_text() == (
        f"commit={commit}\nsha256={hashlib.sha256(ciphertext).hexdigest()}\n"
    )

    # An old-attempt ref cannot satisfy the current run; interrupt the first poll in this test.
    output.unlink()
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    sleep = fake_bin / "sleep"
    sleep.write_text("#!/bin/bash\nexit 17\n")
    sleep.chmod(0o700)
    monkeypatch.setenv("PATH", str(fake_bin), prepend=":")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "3")
    missing = subprocess.run(  # noqa: S603 - fixed local script and disposable repository
        ["/bin/bash", str(script)], cwd=checkout, capture_output=True, text=True, timeout=10
    )
    assert missing.returncode != 0
    assert not output.exists()

    # An exact ref containing more than the one ciphertext must fail closed.
    (origin / "unexpected.txt").write_text("synthetic unexpected file")
    git(origin, "add", "unexpected.txt")
    git(origin, "commit", "-m", "Invalid evidence tree")
    git(origin, "branch", f"r001-evidence/{gate.lower()}-123-3")
    malformed = subprocess.run(  # noqa: S603 - fixed local script and disposable repository
        ["/bin/bash", str(script)], cwd=checkout, capture_output=True, text=True, timeout=10
    )
    assert malformed.returncode != 0
    assert not output.exists()


def test_evidence_unseal_requires_key_before_openpgp_import(tmp_path: Path, monkeypatch) -> None:
    ciphertext = tmp_path / "candidate.tar.gpg"
    ciphertext.touch()
    destination = tmp_path / "candidate"
    gpg_invoked = tmp_path / "gpg-invoked"
    gpg = tmp_path / "gpg"
    gpg.write_text('#!/bin/bash\ntouch "$R001_TEST_GPG_MARKER"\nexit 1\n')
    gpg.chmod(0o700)
    monkeypatch.setenv("PATH", str(tmp_path), prepend=":")
    monkeypatch.setenv("R001_TEST_GPG_MARKER", str(gpg_invoked))
    monkeypatch.delenv("R001_EVIDENCE_KEY_DIR", raising=False)
    monkeypatch.delenv("R001_EVIDENCE_PRIVATE_KEY", raising=False)
    result = subprocess.run(  # noqa: S603 - fixed isolated evidence transport arguments
        ["/bin/bash", "deploy/evidence/transport.sh", "unseal", str(ciphertext), str(destination)],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "protected review key required" in result.stderr
    assert not gpg_invoked.exists()
    assert not destination.exists()


def test_hosted_docker_upgrade_quiesces_old_runtime_and_verifies_versions() -> None:
    script = Path("deploy/ci-docker.sh").read_text()
    assert "RUNNER_ENVIRONMENT:-} == github-hosted" in script
    stop = script.index("systemctl stop docker.service docker.socket")
    install = script.index("apt-get install")
    runtime = script.index("systemctl restart containerd.service")
    restart = script.index("systemctl restart docker.service")
    retry = script.index("systemctl start docker.service")
    verify = script.index("docker version --format")
    assert stop < install < runtime < restart < retry < verify

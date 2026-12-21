import re
from pathlib import Path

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
    assert ci["jobs"]["feature-verification"]["needs"] == "dependency-audit"
    assert "aggregate" in ci["jobs"]["feature-verification"]["steps"][-3]["run"]
    release = yaml.safe_load(Path(".github/workflows/release.yml").read_text())
    assert release["jobs"]["release-verification"]["with"]["gate"] == "G05"

import copy
import hashlib
from pathlib import Path

import pytest

from scripts.check_bandit import FINDING_FIELDS, verify_report


def fixture(tmp_path: Path):
    source = tmp_path / "src" / "sample.py"
    source.parent.mkdir()
    source.write_text("import subprocess\n")
    metrics = {
        "nosec": 0,
        "skipped_tests": 0,
        "SEVERITY.LOW": 1,
        "SEVERITY.MEDIUM": 0,
        "SEVERITY.HIGH": 0,
        "SEVERITY.UNDEFINED": 0,
        "CONFIDENCE.HIGH": 1,
        "CONFIDENCE.MEDIUM": 0,
        "CONFIDENCE.LOW": 0,
        "CONFIDENCE.UNDEFINED": 0,
    }
    finding = dict.fromkeys(FINDING_FIELDS, None)
    finding.update(
        test_id="B404",
        filename="src/sample.py",
        line_number=1,
        issue_severity="LOW",
        issue_confidence="HIGH",
        code="1 import subprocess\n",
    )
    report = {
        "errors": [],
        "metrics": {"src/sample.py": metrics.copy(), "_totals": metrics.copy()},
        "results": [finding],
    }
    approved = {
        "findings": [finding.copy()],
        "source_sha256": {"src/sample.py": hashlib.sha256(source.read_bytes()).hexdigest()},
    }
    return source, report, approved


def test_exact_approved_bandit_report_passes_and_changed_source_fails(tmp_path: Path) -> None:
    source, report, approved = fixture(tmp_path)
    verify_report(report, approved, tmp_path, 1)
    source.write_text("import subprocess\n# changed source\n")
    with pytest.raises(ValueError, match="source or compensating control changed"):
        verify_report(report, approved, tmp_path, 1)


@pytest.mark.parametrize(
    "mutation,match",
    [
        ("extra", "new, changed or missing"),
        ("changed", "new, changed or missing"),
        ("missing", "unexpected Bandit exit status"),
        ("scope", "incomplete Bandit"),
        ("errors", "incomplete Bandit"),
        ("skipped", "skipped source or findings"),
        ("totals", "inconsistent Bandit"),
        ("file-total", "inconsistent Bandit"),
        ("unknown", "unknown Bandit finding classification"),
    ],
)
def test_bandit_report_fail_closed(tmp_path: Path, mutation: str, match: str) -> None:
    _, report, approved = fixture(tmp_path)
    report = copy.deepcopy(report)
    if mutation == "extra":
        report["results"].append({**report["results"][0], "test_id": "B999"})
        for metric in report["metrics"].values():
            metric["SEVERITY.LOW"] = metric["CONFIDENCE.HIGH"] = 2
    elif mutation == "changed":
        report["results"][0]["line_number"] = 2
    elif mutation == "missing":
        report["results"] = []
        for metric in report["metrics"].values():
            metric["SEVERITY.LOW"] = metric["CONFIDENCE.HIGH"] = 0
    elif mutation == "scope":
        del report["metrics"]["src/sample.py"]
    elif mutation == "errors":
        report["errors"] = [{"reason": "parse error"}]
    elif mutation == "skipped":
        report["metrics"]["_totals"]["nosec"] = 1
    elif mutation == "totals":
        report["metrics"]["_totals"]["SEVERITY.LOW"] = 2
    elif mutation == "file-total":
        report["metrics"]["src/sample.py"]["SEVERITY.LOW"] = 0
    elif mutation == "unknown":
        report["metrics"]["_totals"]["SEVERITY.UNDEFINED"] = 1
    with pytest.raises(ValueError, match=match):
        verify_report(report, approved, tmp_path, 1)


def test_clean_complete_bandit_scan_passes(tmp_path: Path) -> None:
    _, report, approved = fixture(tmp_path)
    report["results"] = []
    for metric in report["metrics"].values():
        metric["SEVERITY.LOW"] = metric["CONFIDENCE.HIGH"] = 0
    with pytest.raises(ValueError, match="new, changed or missing"):
        verify_report(report, approved, tmp_path, 0)
    approved["findings"] = []
    verify_report(report, approved, tmp_path, 0)
    with pytest.raises(ValueError, match="unexpected Bandit exit status"):
        verify_report(report, approved, tmp_path, 2)


def test_command_verifies_version_and_report(tmp_path: Path, monkeypatch) -> None:
    import json

    from scripts import check_bandit

    _, report, approved = fixture(tmp_path)
    approved["bandit_version"] = "1.9.4"
    (tmp_path / "deploy").mkdir()
    (tmp_path / "deploy/bandit-reviewed-findings.json").write_text(json.dumps(approved))
    path = tmp_path / "bandit.json"
    path.write_text(json.dumps(report))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["check_bandit", "--report", str(path), "--exit-status", "1"])
    monkeypatch.setattr(check_bandit, "version", lambda _: "1.9.4")
    assert check_bandit.main() == 0
    monkeypatch.setattr(check_bandit, "version", lambda _: "unexpected")
    assert check_bandit.main() == 1

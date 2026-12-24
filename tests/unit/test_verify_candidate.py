from datetime import UTC, datetime, timedelta

import pytest

from scripts.verify_candidate import GateError, check_freshness


def test_live_advisory_retrieval_must_be_from_gate_run() -> None:
    now = datetime.now(UTC)
    record = {"retrieved_at": now.isoformat(), "source": "https://pypi.org", "live": True}
    check_freshness(record, now - timedelta(seconds=1), now + timedelta(seconds=1))
    with pytest.raises(GateError):
        check_freshness(record, now + timedelta(seconds=2), now + timedelta(seconds=3))
    record["live"] = False
    with pytest.raises(GateError):
        check_freshness(record, now - timedelta(seconds=1), now + timedelta(seconds=1))


def test_expired_database_and_future_publication_fail() -> None:
    now = datetime.now(UTC)
    record = {
        "retrieved_at": now.isoformat(),
        "source": "official Trivy vulnerability database",
        "live": True,
        "expires_at": (now - timedelta(seconds=1)).isoformat(),
    }
    with pytest.raises(GateError):
        check_freshness(record, now - timedelta(seconds=2), now + timedelta(seconds=2))
    record["expires_at"] = (now + timedelta(days=1)).isoformat()
    record["updated_at"] = (now + timedelta(days=1)).isoformat()
    with pytest.raises(GateError):
        check_freshness(record, now - timedelta(seconds=2), now + timedelta(seconds=2))


def test_scanner_execution_records_exit_status_and_does_not_overwrite(tmp_path) -> None:
    import json
    import sys

    from scripts.verify_candidate import execute

    for status in (0, 1):
        name = f"scan-{status}.json"
        record = execute(
            [sys.executable, "-c", f"print('{{}}'); raise SystemExit({status})"],
            tmp_path,
            name,
            "candidate",
            "synthetic-scanner",
            "fixture",
        )
        assert record["exit_status"] == status
        assert record["outcome"] == ("PASS" if status == 0 else "FAIL")
        assert json.loads((tmp_path / f"{name}.record.json").read_text()) == record
        assert (tmp_path / name).read_text().strip() == "{}"
        with pytest.raises(GateError):
            execute([sys.executable], tmp_path, name, "candidate", "scanner", "fixture")
    unavailable = execute(
        [str(tmp_path / "missing-scanner")],
        tmp_path,
        "blocked.json",
        "candidate",
        "scanner",
        "fixture",
    )
    assert unavailable["outcome"] == "BLOCKED"
    assert unavailable["exit_status"] is None
    assert unavailable["sha256"] == ""
    empty = execute(
        [sys.executable, "-c", "pass"], tmp_path, "empty.json", "candidate", "scanner", "fixture"
    )
    assert empty["exit_status"] == 0 and empty["outcome"] == "FAIL"


def test_reviewed_disposition_requires_current_approval_and_remediation(tmp_path) -> None:
    from copy import deepcopy

    from scripts.verify_candidate import check_disposition, digest_file

    now = datetime.now(UTC)
    approval = tmp_path / "approval.txt"
    approval.write_text("synthetic approval evidence")
    approved = {
        "id": "synthetic",
        "severity": "high",
        "discovered_at": (now - timedelta(days=2)).isoformat(),
        "disposition": {
            "candidate": "candidate",
            "approved": True,
            "owner": "synthetic-owner",
            "reviewer": "synthetic-reviewer",
            "approved_by": "synthetic-maintainer",
            "justification": "synthetic justification",
            "compensating_controls": "synthetic controls",
            "remediation_plan": "synthetic plan",
            "approved_at": (now - timedelta(days=1)).isoformat(),
            "expires_at": (now + timedelta(days=2)).isoformat(),
            "remediation_due": (now + timedelta(days=1)).isoformat(),
            "approval_report": approval.name,
            "approval_sha256": digest_file(approval),
        },
    }
    check_disposition(approved, tmp_path, "candidate", now)
    for key, value in (
        ("approved", False),
        ("owner", ""),
        ("approved_at", (now + timedelta(days=1)).isoformat()),
        ("expires_at", now.isoformat()),
        ("remediation_due", now.isoformat()),
        ("approval_sha256", "0" * 64),
    ):
        invalid = deepcopy(approved)
        invalid["disposition"][key] = value
        with pytest.raises(GateError):
            check_disposition(invalid, tmp_path, "candidate", now)
    with pytest.raises(GateError):
        check_disposition({**approved, "severity": "unknown"}, tmp_path, "candidate", now)


def test_audit_cli_requires_fresh_protected_directory_and_actual_review(
    tmp_path, monkeypatch
) -> None:
    import sys

    from scripts import verify_candidate as verifier

    root = tmp_path / "source"
    root.mkdir()
    monkeypatch.chdir(root)
    audit = tmp_path / "audit"
    audit.mkdir(mode=0o700)
    candidate = tmp_path / "candidate.json"
    candidate.touch()
    args = [
        "verify_candidate",
        "audit",
        "--candidate",
        str(candidate),
        "--audit-dir",
        str(audit),
        "--gate",
        "G03",
    ]
    monkeypatch.setattr(sys, "argv", args)
    monkeypatch.setattr(verifier, "audit", lambda *a: True)
    assert verifier.main() == 0
    monkeypatch.setattr(verifier, "audit", lambda *a: False)
    assert verifier.main() == 0
    audit.chmod(0o755)
    assert verifier.main() == 1
    audit.chmod(0o700)
    (audit / "old-evidence.json").touch()
    assert verifier.main() == 1
    monkeypatch.setattr(sys, "argv", [args[0], "aggregate", *args[2:]])
    assert verifier.main() == 1
    review = tmp_path / "review"
    review.mkdir(mode=0o700)
    monkeypatch.setattr(sys, "argv", [args[0], "aggregate", *args[2:], "--review-dir", str(review)])

    def fail(*args):
        raise GateError("review blocked")

    monkeypatch.setattr(verifier, "aggregate", fail)
    assert verifier.main() == 1
    monkeypatch.setattr(verifier, "aggregate", lambda *a: None)
    assert verifier.main() == 0


def test_scanner_scope_and_report_identity_fail_closed(tmp_path) -> None:
    from scripts import verify_candidate as verifier

    identifier = "sha256:" + "a" * 64
    scan = {
        "Metadata": {"ImageID": identifier},
        "ArtifactType": "container_image",
        "Results": [
            {
                "Target": "fixture",
                "Class": "os-pkgs",
                "Type": "alpine",
                "Packages": [{"Name": "fixture", "Version": "1"}],
            }
        ],
    }
    sbom = {
        "bomFormat": "CycloneDX",
        "metadata": {"component": {"name": "fixture"}},
        "components": [{"name": "fixture", "version": "1"}],
    }
    verifier.check_image_report(scan, sbom, identifier)
    for invalid in (
        {**scan, "Results": None},
        {**scan, "Results": []},
        {**scan, "Results": [{"Target": "fixture", "Secrets": [{"RuleID": "synthetic"}]}]},
        {**scan, "Metadata": {"ImageID": identifier, "OS": {"EOSL": True}}},
    ):
        with pytest.raises(GateError):
            verifier.image_findings(invalid, identifier)
    with pytest.raises(GateError):
        verifier.check_sbom_report({**sbom, "components": None})
    with pytest.raises(GateError):
        verifier.check_sbom_report({**sbom, "components": []})
    vulnerability = {
        "VulnerabilityID": "CVE-fixture",
        "PkgName": "fixture",
        "InstalledVersion": "1",
    }
    affected = {**scan, "Results": [{"Target": "fixture", "Vulnerabilities": [vulnerability]}]}
    with pytest.raises(GateError):
        verifier.check_image_report(affected, sbom, identifier)
    with pytest.raises(GateError):
        verifier.finding_identity("", "fixture", "1", "target", "unknown")
    report = {"dependencies": [{"name": "fixture", "version": "1", "vulns": None}]}
    with pytest.raises(GateError):
        verifier.python_findings(report, {"fixture": "1"})
    pnpm_report = {
        "metadata": {"totalDependencies": 1, "vulnerabilities": {"high": 1}},
        "advisories": {
            "1": {
                "id": 1,
                "module_name": "fixture",
                "vulnerable_versions": "<2",
                "severity": "high",
            }
        },
    }
    findings = verifier.pnpm_findings(pnpm_report, 1)
    assert len(findings) == 1 and findings[0]["severity"] == "high"
    with pytest.raises(GateError):
        verifier.pnpm_findings(pnpm_report, 2)
    with pytest.raises(GateError):
        verifier.classify_scan_result({"exit_status": 1}, findings * 2)
    with pytest.raises(GateError):
        verifier.report_path(tmp_path, "../outside.json", "0" * 64)
    with pytest.raises(GateError):
        verifier.timestamp("2026-12-21T09:00:00")


def test_scanner_binary_inventory_requires_each_exact_graph(tmp_path) -> None:
    from scripts import verify_candidate as verifier

    results = []
    for tool in ("gitleaks", "trivy"):
        directory = tmp_path / "deploy/scanners" / tool
        directory.mkdir(parents=True)
        (directory / "linked-modules.txt").write_text("stdlib v1.27.5\n")
        results.append(
            {
                "Target": tool,
                "Type": "gobinary",
                "Packages": [{"Name": "stdlib", "Version": "v1.27.5"}],
            }
        )
    scan = {"ArtifactType": "filesystem", "Results": results}
    assert verifier.scanner_binary_findings(scan, tmp_path) == []
    with pytest.raises(GateError, match="binary scope unavailable"):
        verifier.scanner_binary_findings({**scan, "Results": results[:1]}, tmp_path)
    results[0]["Packages"][0]["Version"] = "v1.24.11"
    with pytest.raises(GateError, match="linked module graph differs"):
        verifier.scanner_binary_findings(scan, tmp_path)


def test_r002_review_scopes_are_required() -> None:
    from scripts.verify_candidate import MANUAL_SCOPES

    assert {
        "auth-lifecycle",
        "authorization-policy",
        "account-storage",
        "security-events",
    } <= MANUAL_SCOPES

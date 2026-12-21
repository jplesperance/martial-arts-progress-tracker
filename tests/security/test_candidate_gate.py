import pytest

from scripts.verify_candidate import GateError, require_results


def test_gate_rejects_missing_skipped_failed_and_changed_candidate() -> None:
    required = {"runtime", "dev"}
    results = {"runtime": {"outcome": "PASS", "candidate": "candidate"}}
    with pytest.raises(GateError):
        require_results(required, results, "candidate")
    results["dev"] = {"outcome": "SKIPPED", "candidate": "candidate"}
    with pytest.raises(GateError):
        require_results(required, results, "candidate")
    results["dev"] = {"outcome": "PASS", "candidate": "other"}
    with pytest.raises(GateError):
        require_results(required, results, "candidate")
    results["dev"]["candidate"] = "candidate"
    require_results(required, results, "candidate")


def test_package_audit_and_image_reports_reject_incomplete_scope() -> None:
    from scripts.verify_candidate import check_image_report, check_python_audit

    with pytest.raises(GateError):
        check_python_audit({"dependencies": []}, {"package": "1.0"})
    with pytest.raises(GateError):
        check_python_audit(
            {
                "dependencies": [
                    {"name": "package", "version": "1.0", "vulns": [{"id": "synthetic"}]}
                ]
            },
            {"package": "1.0"},
        )
    with pytest.raises(GateError):
        check_image_report(
            {"Metadata": {"ImageID": "other"}, "ArtifactType": "container_image"},
            {"bomFormat": "CycloneDX", "metadata": {"component": {"name": "fixture"}}},
            "expected",
        )


def test_invalid_risk_disposition_is_rejected(tmp_path) -> None:
    from datetime import UTC, datetime

    from scripts.verify_candidate import check_disposition

    now = datetime.now(UTC)
    finding = {
        "id": "synthetic",
        "severity": "high",
        "discovered_at": now.isoformat(),
        "disposition": {"candidate": "other", "approved": True},
    }
    with pytest.raises(GateError):
        check_disposition(finding, tmp_path, "expected", now)


def test_report_hash_binds_actual_evidence(tmp_path) -> None:
    from scripts.build_candidate import digest_file
    from scripts.verify_candidate import verify_record

    report = tmp_path / "report.json"
    report.write_text("{}")
    record = {
        "candidate": "exact",
        "outcome": "PASS",
        "exit_status": 0,
        "command": ["test"],
        "tool_version": "fixture",
        "scope": "synthetic",
        "findings": [],
        "report": report.name,
        "sha256": digest_file(report),
    }
    verify_record(record, tmp_path, "exact")
    report.write_text("changed")
    with pytest.raises(GateError):
        verify_record(record, tmp_path, "exact")


def test_complete_vulnerability_scan_requires_exact_finding_review(tmp_path) -> None:
    from datetime import UTC, datetime, timedelta

    from scripts.build_candidate import digest_file
    from scripts.verify_candidate import (
        classify_scan_result,
        finding_identity,
        verify_audit_collection,
        verify_audit_dispositions,
    )

    now = datetime.now(UTC)
    scan = tmp_path / "scan.json"
    scan.write_text('{"synthetic":true}')
    approval = tmp_path / "review.txt"
    approval.write_text("synthetic reviewed evidence")
    record = {
        "candidate": "exact",
        "outcome": "FAIL",
        "exit_status": 1,
        "command": ["test"],
        "tool_version": "fixture",
        "scope": "scan-runtime",
        "report": scan.name,
        "sha256": digest_file(scan),
        "ended_at": (now - timedelta(seconds=5)).isoformat(),
    }
    finding = finding_identity("CVE-test", "example", "1.0", "runtime", "HIGH")
    classify_scan_result(record, [finding])
    assert record["outcome"] == "REVIEW_REQUIRED"
    assert record["exit_status"] == 1
    verify_audit_collection(record, tmp_path, "exact")
    with pytest.raises(GateError):
        verify_audit_dispositions(record, [], tmp_path, "exact")
    review = {
        "id": finding["id"],
        "candidate": "exact",
        "scope": "scan-runtime",
        "scan_sha256": record["sha256"],
        "reviewer": "synthetic",
        "justification": "synthetic upstream applicability evidence",
        "reviewed_at": (now - timedelta(seconds=1)).isoformat(),
        "classification": "not_applicable",
        "evidence_report": approval.name,
        "evidence_sha256": digest_file(approval),
    }
    verify_audit_dispositions(record, [review], tmp_path, "exact")
    with pytest.raises(GateError):
        verify_audit_dispositions(record, [{**review, "scan_sha256": "other"}], tmp_path, "exact")
    with pytest.raises(GateError):
        verify_audit_dispositions(
            record, [{**review, "classification": "unresolved"}], tmp_path, "exact"
        )
    with pytest.raises(GateError):
        classify_scan_result({**record, "exit_status": 2}, [finding])
    accepted = {
        **review,
        "classification": "risk_accepted",
        "severity": "high",
        "discovered_at": (now - timedelta(days=1)).isoformat(),
        "disposition": {
            "candidate": "exact",
            "approved": True,
            "owner": "synthetic-owner",
            "reviewer": "synthetic-reviewer",
            "approved_by": "synthetic-maintainer",
            "justification": "synthetic justification",
            "compensating_controls": "synthetic controls",
            "remediation_plan": "synthetic plan",
            "approved_at": (now - timedelta(seconds=1)).isoformat(),
            "expires_at": (now + timedelta(days=2)).isoformat(),
            "remediation_due": (now + timedelta(days=1)).isoformat(),
            "approval_report": approval.name,
            "approval_sha256": digest_file(approval),
        },
    }
    verify_audit_dispositions(record, [accepted], tmp_path, "exact")
    for key, value in (
        ("severity", "medium"),
        ("discovered_at", now.isoformat()),
        ("reviewed_at", (now - timedelta(days=1)).isoformat()),
    ):
        with pytest.raises(GateError):
            verify_audit_dispositions(record, [{**accepted, key: value}], tmp_path, "exact")
    with pytest.raises(GateError):
        verify_audit_dispositions(record, [accepted, accepted], tmp_path, "exact")
    for key, value in (
        ("outcome", "PASS"),
        ("outcome", "FAIL"),
        ("candidate", "other"),
        ("exit_status", 2),
        ("findings", []),
        ("command", []),
    ):
        with pytest.raises(GateError):
            verify_audit_collection({**record, key: value}, tmp_path, "exact")

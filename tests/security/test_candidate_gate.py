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

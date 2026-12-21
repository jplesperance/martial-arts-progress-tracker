from pathlib import Path

import pytest

from scripts.check_coverage import CoverageError, check_frontend, check_python


def counts(total=10, covered=9, branches=2, covered_branches=2):
    return {
        "summary": {
            "num_statements": total,
            "covered_lines": covered,
            "num_branches": branches,
            "covered_branches": covered_branches,
        }
    }


def test_python_coverage_reconciles_files_and_thresholds(tmp_path: Path) -> None:
    file = tmp_path / "critical.py"
    file.write_text("print('fixture')")
    report = {"meta": {"branch_coverage": True}, "files": {str(file): counts()}}
    check_python(report, {file}, {file}, 80, 90)
    report["files"][str(file)] = counts(10, 8, 2, 1)
    with pytest.raises(CoverageError):
        check_python(report, {file}, {file}, 80, 90)
    with pytest.raises(CoverageError):
        check_python({"meta": {"branch_coverage": True}, "files": {}}, {file}, {file}, 80, 90)


def test_frontend_coverage_missing_file_or_dimension(tmp_path: Path) -> None:
    file = tmp_path / "App.tsx"
    file.write_text("export const foo = 1;")
    report = {
        str(file): {
            "statementMap": {"0": {"start": {"line": 1}}},
            "s": {"0": 1},
            "fnMap": {"0": {}},
            "f": {"0": 1},
            "branchMap": {"0": {}},
            "b": {"0": [1, 1]},
        }
    }
    check_frontend(report, {file}, 80)
    with pytest.raises(CoverageError):
        check_frontend(report, {file, tmp_path / "Missing.ts"}, 80)
    report[str(file)]["b"] = {"0": [1, 0]}
    with pytest.raises(CoverageError):
        check_frontend(report, {file}, 80)


def test_python_report_requires_branch_scope_and_nonempty_critical_denominator(
    tmp_path: Path,
) -> None:
    file = tmp_path / "empty.py"
    file.touch()
    with pytest.raises(CoverageError):
        check_python(
            {"meta": {"branch_coverage": False}, "files": {str(file): counts()}},
            {file},
            {file},
            80,
            90,
        )
    with pytest.raises(CoverageError):
        check_python(
            {"meta": {"branch_coverage": True}, "files": {str(file): counts(0, 0, 0, 0)}},
            {file},
            {file},
            80,
            90,
        )


def test_required_suite_result_rejects_skips_and_empty_collection(tmp_path: Path) -> None:
    from scripts.check_coverage import check_test_results

    xml = tmp_path / "pytest.xml"
    xml.write_text(
        '<testsuites><testsuite tests="1" skipped="0" failures="0" errors="0" /></testsuites>'
    )
    frontend = {"numTotalTests": 1, "numPassedTests": 1, "success": True}
    check_test_results(xml, frontend)
    with pytest.raises(CoverageError):
        check_test_results(xml, {**frontend, "numPassedTests": 0})
    xml.write_text('<testsuite tests="1" skipped="1" />')
    with pytest.raises(CoverageError):
        check_test_results(xml, frontend)
    xml.write_text('<testsuite tests="0" />')
    with pytest.raises(CoverageError):
        check_test_results(xml, frontend)
    xml.write_text('<!DOCTYPE testsuite><testsuite tests="1" />')
    with pytest.raises(CoverageError):
        check_test_results(xml, frontend)

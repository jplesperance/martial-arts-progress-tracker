"""Enforce exact owned source inventories and combined coverage opportunities."""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

CRITICAL = {
    Path("src/martial_arts_tracker") / name
    for name in (
        "app.py",
        "config.py",
        "security.py",
        "db.py",
        "diagnostics.py",
        "__main__.py",
        "accounts.py",
        "sessions.py",
        "authorization.py",
        "auth_http.py",
        "operator_accounts.py",
        "password_policy.py",
        "protected_files.py",
    )
} | {
    Path(name)
    for name in (
        "migrations/env.py",
        "migrations/versions/0001_foundation.py",
        "migrations/versions/0002_local_accounts.py",
        "scripts/review_security_events.py",
        "scripts/restore_account_key.py",
        "scripts/build_password_policy.py",
        "scripts/verify_candidate.py",
        "scripts/check_coverage.py",
        "scripts/check_bandit.py",
        "scripts/verify_contract.py",
    )
}


class CoverageError(ValueError):
    """A required coverage report is incomplete or below its floor."""


def inventory(files: dict[str, Any], expected: set[Path]) -> dict[Path, Any]:
    normalized = {Path(name).resolve(): value for name, value in files.items()}
    if len(normalized) != len(files) or set(normalized) != {p.resolve() for p in expected}:
        raise CoverageError("coverage inventory differs from owned sources")
    return normalized


def enforce(covered: int, total: int, floor: int) -> None:
    if total <= 0 or covered < 0 or covered > total or covered * 100 < total * floor:
        raise CoverageError("coverage floor or denominator failed")


def check_python(
    report: dict[str, Any], expected: set[Path], critical: set[Path], overall: int, floor: int
) -> None:
    if report["meta"].get("branch_coverage") is not True:
        raise CoverageError("branch coverage required")
    files = inventory(report["files"], expected)
    required = {p.resolve() for p in critical}
    if not required <= files.keys():
        raise CoverageError("critical Python scope missing")
    total = covered = 0
    for path, entry in files.items():
        data = entry["summary"]
        values = [
            data[k] for k in ("num_statements", "covered_lines", "num_branches", "covered_branches")
        ]
        if any(type(value) is not int or value < 0 for value in values):
            raise CoverageError("invalid coverage count")
        statements, lines, branches, executed = values
        if lines > statements or executed > branches:
            raise CoverageError("invalid covered opportunity count")
        if path in required:
            enforce(lines + executed, statements + branches, floor)
        total += statements + branches
        covered += lines + executed
    enforce(covered, total, overall)


def check_frontend(report: dict[str, Any], expected: set[Path], floor: int) -> None:
    files = inventory(report, expected)
    totals: dict[str, list[int]] = {
        key: [0, 0] for key in ("statements", "functions", "branches", "lines")
    }
    for entry in files.values():
        line_hits: dict[int, int] = {}
        for name, key, mapping in (
            ("statements", "s", "statementMap"),
            ("functions", "f", "fnMap"),
            ("branches", "b", "branchMap"),
        ):
            hits = entry[key]
            if set(hits) != set(entry[mapping]):
                raise CoverageError("frontend coverage mapping mismatch")
            values = [
                count for value in hits.values() for count in (value if key == "b" else [value])
            ]
            if any(type(count) is not int or count < 0 for count in values):
                raise CoverageError("invalid frontend coverage count")
            totals[name][0] += sum(count > 0 for count in values)
            totals[name][1] += len(values)
        for key, statement in entry["statementMap"].items():
            line = statement["start"]["line"]
            line_hits[line] = max(line_hits.get(line, 0), entry["s"][key])
        totals["lines"][0] += sum(count > 0 for count in line_hits.values())
        totals["lines"][1] += len(line_hits)
    for covered, total in totals.values():
        enforce(covered, total, floor)


def check_test_results(python_report: Path, frontend_report: dict[str, Any]) -> None:
    # Pytest produces UTF-8 JUnit without a DTD. Reject declarations before parsing.
    # This also protects the runner from maliciously modified report contents.
    xml = python_report.read_text(encoding="utf-8")
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise CoverageError("unexpected XML document type or entity declaration")
    root = ET.fromstring(xml)  # noqa: S314 - DTD and entity declarations rejected above
    suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
    if not suites or sum(int(suite.attrib["tests"]) for suite in suites) <= 0:
        raise CoverageError("required Python tests not collected")
    if any(
        int(suite.attrib.get(key, "0")) != 0
        for suite in suites
        for key in ("skipped", "failures", "errors")
    ):
        raise CoverageError("required Python tests unsuccessful or skipped")
    total = frontend_report["numTotalTests"]
    if (
        type(total) is not int
        or total <= 0
        or frontend_report["numPassedTests"] != total
        or frontend_report["success"] is not True
    ):
        raise CoverageError("required frontend tests unsuccessful or skipped")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--source", action="append", type=Path, required=True)
    parser.add_argument("--overall", type=int, default=80, choices=range(80, 101))
    parser.add_argument("--critical", type=int, default=90, choices=range(90, 101))
    parser.add_argument("--pytest-report", type=Path, required=True)
    parser.add_argument("--frontend-test-report", type=Path, required=True)
    parser.add_argument(
        "--frontend-report", type=Path, default=Path("frontend/coverage/coverage-final.json")
    )
    args = parser.parse_args()
    try:
        check_test_results(args.pytest_report, json.loads(args.frontend_test_report.read_text()))
        if {p.resolve() for p in args.source} != {
            Path(p).resolve() for p in ("src/martial_arts_tracker", "migrations", "scripts")
        }:
            raise CoverageError("full Python scope required")
        expected = {file for root in args.source for file in root.rglob("*.py")}
        frontend = {
            file
            for file in Path("frontend/src").rglob("*")
            if file.suffix in (".ts", ".tsx", ".js", ".jsx")
        }
        check_python(
            json.loads(args.report.read_text()), expected, CRITICAL, args.overall, args.critical
        )
        check_frontend(json.loads(args.frontend_report.read_text()), frontend, 80)
    except (CoverageError, KeyError, TypeError, OSError, ValueError, ET.ParseError):
        print("Required coverage evidence failed")
        return 1
    print("Python and frontend coverage floors satisfied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

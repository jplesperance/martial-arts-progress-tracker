"""Verify the complete raw Bandit report against narrowly approved R001 findings."""

import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from typing import Any

FINDING_FIELDS = (
    "test_id",
    "filename",
    "line_number",
    "line_range",
    "col_offset",
    "end_col_offset",
    "issue_severity",
    "issue_confidence",
    "code",
)


def verify_report(
    report: dict[str, Any], approved: dict[str, Any], root: Path, status: int
) -> None:
    expected_files = {
        str(path.relative_to(root))
        for directory in ("src", "migrations", "scripts")
        for path in (root / directory).rglob("*.py")
    }
    metrics = report["metrics"]
    if report["errors"] or set(metrics) != expected_files | {"_totals"}:
        raise ValueError("incomplete Bandit source scan")
    if any(m["nosec"] or m["skipped_tests"] for m in metrics.values()):
        raise ValueError("Bandit skipped source or findings")
    findings = report["results"]
    for filename, metric in metrics.items():
        scoped = (
            findings
            if filename == "_totals"
            else [f for f in findings if f["filename"] == filename]
        )
        for category in ("SEVERITY", "CONFIDENCE"):
            for level in ("HIGH", "MEDIUM", "LOW"):
                if metric[f"{category}.{level}"] != sum(
                    finding[f"issue_{category.lower()}"] == level for finding in scoped
                ):
                    raise ValueError("inconsistent Bandit finding inventory")
            if metric[f"{category}.UNDEFINED"]:
                raise ValueError("unknown Bandit finding classification")
    if status != (1 if findings else 0):
        raise ValueError("unexpected Bandit exit status")

    def canonical(items: list[dict[str, Any]]) -> list[str]:
        return sorted(
            json.dumps({key: item[key] for key in FINDING_FIELDS}, sort_keys=True) for item in items
        )

    if canonical(findings) != canonical(approved["findings"]):
        raise ValueError("new, changed or missing reviewed Bandit finding")
    for filename, expected in approved["source_sha256"].items():
        with (root / filename).open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                raise ValueError("reviewed source or compensating control changed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--exit-status", required=True, type=int)
    args = parser.parse_args()
    root = Path.cwd()
    try:
        approved = json.loads((root / "deploy/bandit-reviewed-findings.json").read_text())
        if version("bandit") != approved["bandit_version"]:
            raise ValueError("unexpected Bandit version")
        verify_report(json.loads(args.report.read_text()), approved, root, args.exit_status)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        print(f"Bandit review blocked: {exc}")
        return 1
    print("Complete Bandit scan matches approved narrowly scoped findings; retain raw report.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

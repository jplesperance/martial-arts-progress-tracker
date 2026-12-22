"""Exercise candidate audit collection and immutable review with synthetic tool outputs."""

import hashlib
import importlib.metadata
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from scripts import verify_candidate as verifier


def test_completed_scans_preserve_findings_and_require_review(tmp_path, monkeypatch) -> None:
    root = tmp_path / "source"
    (root / "deploy/caddy").mkdir(parents=True)
    (root / "deploy/caddy/go.mod").write_text("module root\nrequire example v1.0.0\n")
    (root / "frontend").mkdir()
    (root / "deploy/toolchain.lock.json").write_text(
        json.dumps(
            {
                "bootstrap": {"uv": {"version": "fixture"}, "node": {"npm": "fixture"}},
                "tools": {"trivy": {"version": "fixture"}},
                "images": {"node": {"libc": "musl"}},
            }
        )
    )
    (root / "frontend/package-lock.json").write_text(
        json.dumps(
            {
                "packages": {
                    "": {},
                    "node_modules/example": {"version": "1"},
                    "node_modules/native-gnu": {
                        "version": "2",
                        "optional": True,
                        "libc": ["glibc"],
                    },
                    "node_modules/native-musl": {
                        "version": "2",
                        "optional": True,
                        "libc": ["musl"],
                    },
                }
            }
        )
    )
    candidate_dir = tmp_path / "candidate"
    candidate_dir.mkdir()
    candidate_path = candidate_dir / "candidate.json"
    candidate_path.write_text("{}")
    (candidate_dir / "runtime-packages.json").write_text('{"example":"1"}')
    (candidate_dir / "frontend-packages.json").write_text(
        '{"dependencies":{"example":{"version":"1"},"native-musl":{"version":"2"}}}'
    )
    images = {
        key: "sha256:" + str(i) * 64 for i, key in enumerate(("python", "node", "uv", "alpine"), 1)
    }
    data = {
        "revision": "synthetic-revision",
        "frontend_libc": "musl",
        "base_images": images,
        "stages": {
            "runtime": "sha256:" + "5" * 64,
            "python-build": "sha256:" + "6" * 64,
            "frontend-build": "sha256:" + "7" * 64,
            "proxy": "sha256:" + "8" * 64,
            "proxy-build": "sha256:" + "9" * 64,
        },
    }
    monkeypatch.setattr(verifier, "candidate_identity", lambda *a, **k: (data, "candidate"))
    monkeypatch.setattr(
        verifier,
        "run",
        lambda args, root: {
            "uv --version": "uv fixture",
            "npm --version": "fixture",
            "uv run --no-sync pip-audit --version": "pip-audit 2.10.1",
            "trivy --version": "Version: fixture",
            "node -p " + verifier.NODE_LIBC_PROBE: "glibc",
        }[" ".join(args)],
    )
    monkeypatch.setattr(
        importlib.metadata,
        "distributions",
        lambda: [SimpleNamespace(metadata={"Name": "example"}, version="1")],
    )
    audit_dir = tmp_path / "audit"
    audit_dir.mkdir(mode=0o700)

    def fake_execute(args, directory, name, candidate, scope, tool_version, **kwargs):
        path = directory / name
        status = 0
        now = datetime.now(UTC)
        if scope.startswith("export-"):
            path.write_text("example==1\n")
        elif scope.startswith("python-"):
            path.write_text('{"dependencies":[{"name":"example","version":"1","vulns":[]}]}')
        elif scope == "npm-audit":
            path.write_text(
                '{"metadata":{"dependencies":{"total":3},"vulnerabilities":{"total":0}},"vulnerabilities":{}}'
            )
        elif scope == "npm-inventory":
            path.write_text(
                '{"dependencies":{"example":{"version":"1"},"native-gnu":{"version":"2"}}}'
            )
        elif scope in {"npm-signatures", "npm-target-signatures"}:
            if scope == "npm-target-signatures":
                assert args[:2] == ["docker", "run"]
                assert data["stages"]["frontend-build"] in args
            path.write_text("verified synthetic signatures")
        elif scope == "trivy-db":
            path.write_text("downloaded")
            db = directory / "trivy-cache/db"
            db.mkdir(parents=True)
            (db / "metadata.json").write_text(
                json.dumps(
                    {
                        "DownloadedAt": now.isoformat(),
                        "UpdatedAt": (now - timedelta(hours=1)).isoformat(),
                        "NextUpdate": (now + timedelta(hours=1)).isoformat(),
                    }
                )
            )
        elif scope == "scan-go-modules":
            path.write_text(
                json.dumps(
                    {
                        "ArtifactType": "filesystem",
                        "Results": [
                            {
                                "Target": "go.mod",
                                "Type": "gomod",
                                "Packages": [
                                    {"Name": "root", "Relationship": "root"},
                                    {"Name": "example", "Version": "v1.0.0"},
                                ],
                                "Vulnerabilities": [],
                            }
                        ],
                    }
                )
            )
        elif scope.startswith("scan-"):
            vulnerabilities = []
            if scope == "scan-stage-runtime":
                status = 1
                vulnerabilities = [
                    {
                        "VulnerabilityID": "CVE-synthetic",
                        "PkgName": "example",
                        "InstalledVersion": "1",
                        "Severity": "HIGH",
                    }
                ]
            path.write_text(
                json.dumps(
                    {
                        "ArtifactType": "container_image",
                        "Metadata": {"ImageID": args[-1]},
                        "Results": [{"Target": "test-image", "Vulnerabilities": vulnerabilities}],
                    }
                )
            )
        elif scope.startswith("sbom-"):
            path.write_text(
                '{"bomFormat":"CycloneDX","metadata":{"component":{"name":"image"}},"components":[]}'
            )
        else:
            raise AssertionError(scope)
        return {
            "candidate": candidate,
            "scope": scope,
            "command": args,
            "tool_version": tool_version,
            "started_at": now.isoformat(),
            "ended_at": now.isoformat(),
            "exit_status": status,
            "outcome": "PASS" if not status else "FAIL",
            "report": name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "findings": [],
        }

    monkeypatch.setattr(verifier, "execute", fake_execute)
    assert verifier.audit(root, candidate_path, audit_dir, "G03") is True
    index = json.loads((audit_dir / "audit-index.json").read_text())
    result = index["results"]["scan-stage-runtime"]
    assert result["outcome"] == "REVIEW_REQUIRED" and result["exit_status"] == 1
    assert index["results"]["sbom-stage-runtime"]["outcome"] == "PASS"
    assert index["results"]["scan-stage-proxy"]["outcome"] == "PASS"
    assert index["results"]["scan-stage-proxy-build"]["outcome"] == "PASS"
    assert index["results"]["scan-go-modules"]["outcome"] == "PASS"
    assert index["results"]["sbom-stage-proxy"]["outcome"] == "PASS"
    assert index["results"]["scan-base-alpine"]["outcome"] == "PASS"
    assert index["results"]["npm-inventory"]["outcome"] == "PASS"
    assert index["results"]["npm-target-signatures"]["outcome"] == "PASS"
    review_dir = tmp_path / "review"
    review_dir.mkdir(mode=0o700)
    with pytest.raises((FileNotFoundError, verifier.GateError)):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    evidence = review_dir / "synthetic.txt"
    evidence.write_text("synthetic reviewed fixture")
    digest = verifier.digest_file(evidence)
    review_results = {
        name: {
            "candidate": "candidate",
            "scope": name,
            "command": ["synthetic"],
            "tool_version": "fixture",
            "reviewer": "synthetic-reviewer",
            "exit_status": 0,
            "outcome": "PASS",
            "report": evidence.name,
            "sha256": digest,
            "findings": [],
            "live": True,
            "source": "synthetic",
            "retrieved_at": index["ended_at"],
        }
        for name in verifier.MANUAL_SCOPES
    }
    review = {
        "gate": "G03",
        "candidate": "candidate",
        "revision": data["revision"],
        "results": review_results,
        "audit_dispositions": {},
    }
    (review_dir / "review-index.json").write_text(json.dumps(review))
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    review["audit_dispositions"]["scan-stage-runtime"] = [
        {
            "id": result["findings"][0]["id"],
            "candidate": "candidate",
            "scope": "scan-stage-runtime",
            "scan_sha256": result["sha256"],
            "reviewer": "synthetic-reviewer",
            "reviewed_at": datetime.now(UTC).isoformat(),
            "justification": "synthetic applicability review",
            "classification": "not_applicable",
            "evidence_report": evidence.name,
            "evidence_sha256": digest,
        }
    ]
    (review_dir / "review-index.json").write_text(json.dumps(review))
    verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")

    # Every review is bound to the immutable gate run and requires named reviewers.
    from copy import deepcopy

    original_index = deepcopy(index)
    original_review = deepcopy(review)
    for key, value in (("candidate", "other"), ("revision", "other"), ("gate", "G05")):
        (audit_dir / "audit-index.json").write_text(json.dumps({**original_index, key: value}))
        with pytest.raises(verifier.GateError):
            verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    (audit_dir / "audit-index.json").write_text(json.dumps(original_index))
    for key, value in (("candidate", "other"), ("revision", "other"), ("gate", "G05")):
        (review_dir / "review-index.json").write_text(json.dumps({**original_review, key: value}))
        with pytest.raises(verifier.GateError):
            verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    missing = deepcopy(original_index)
    del missing["results"]["npm-audit"]
    (audit_dir / "audit-index.json").write_text(json.dumps(missing))
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    (audit_dir / "audit-index.json").write_text(json.dumps(original_index))
    missing_reviewer = deepcopy(original_review)
    del missing_reviewer["results"]["security-review"]["reviewer"]
    (review_dir / "review-index.json").write_text(json.dumps(missing_reviewer))
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    review_dir.chmod(0o755)
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    review_dir.chmod(0o700)
    expired = deepcopy(original_index)
    expired["results"]["trivy-db"]["expires_at"] = original_index["ended_at"]
    (audit_dir / "audit-index.json").write_text(json.dumps(expired))
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")

    index.update(gate="G04", run_id="fixture-run", run_attempt="2")
    (audit_dir / "audit-index.json").write_text(json.dumps(index))
    review.update(gate="G04", gate_run_id="fixture-run", gate_run_attempt="1")
    (review_dir / "review-index.json").write_text(json.dumps(review))
    monkeypatch.delenv("GITHUB_RUN_ID", raising=False)
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G04")
    monkeypatch.setenv("GITHUB_RUN_ID", "fixture-run")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G04")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(verifier.GateError):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G04")
    review["gate_run_attempt"] = "2"
    (review_dir / "review-index.json").write_text(json.dumps(review))
    verifier.aggregate(candidate_path, audit_dir, review_dir, "G04")


def test_candidate_identity_validates_frozen_input_and_report_hashes(tmp_path, monkeypatch) -> None:
    import json

    from scripts.build_candidate import digest_file

    root = tmp_path / "source"
    (root / "frontend").mkdir(parents=True)
    (root / "deploy/caddy").mkdir(parents=True)
    locks = {
        "uv.lock": "python",
        "frontend/package-lock.json": "npm",
        "deploy/caddy/go.mod": "module root\nrequire github.com/caddyserver/caddy/v2 v2.11.9\n",
        "deploy/caddy/go.sum": "go-fixture",
    }
    for path, text in locks.items():
        (root / path).write_text(text)
    toolchain = root / "deploy/toolchain.lock.json"
    toolchain.write_text('{"images":{"node":{"libc":"musl"}},"tools":{"go":{"version":"1.27.5"}}}')
    lock_digests = {path: digest_file(root / path) for path in locks}
    inputs = {**lock_digests, "deploy/toolchain.lock.json": digest_file(toolchain)}
    revision = "a" * 40
    monkeypatch.setattr(verifier, "clean_source", lambda path: (revision, inputs))
    image = "sha256:" + "1" * 64
    monkeypatch.setattr(verifier, "image_id", lambda root, identifier: identifier)
    evidence = tmp_path / "candidate"
    evidence.mkdir()
    reports = {}
    for name in (
        "frontend-build-build.json",
        "python-build-build.json",
        "runtime-build.json",
        "proxy-build.json",
        "proxy-build-build.json",
        "proxy-modules.txt",
        "proxy-binary-modules.txt",
        "proxy-binary.sha256",
        "frontend-packages.json",
        "python-build-packages.json",
        "runtime-packages.json",
        "runtime-requirements.txt",
        "app.tar",
        "proxy.tar",
    ):
        file = evidence / name
        file.write_text(
            {
                "proxy-modules.txt": "root\ngithub.com/caddyserver/caddy/v2 v2.11.9\n",
                "proxy-binary-modules.txt": "/usr/local/bin/caddy: go1.27.5\n\tdep\tgithub.com/caddyserver/caddy/v2\tv2.11.9\th1:fixture\n",
            }.get(name, "synthetic fixture")
        )
        reports[name] = digest_file(file)
    data = {
        "inputs": inputs,
        "revision": revision,
        "platform": "linux/amd64",
        "frontend_libc": "musl",
        "locks": lock_digests,
        "base_images": {name: image for name in ("python", "node", "uv", "alpine")},
        "stages": {
            name: image
            for name in ("frontend-build", "python-build", "runtime", "proxy-build", "proxy")
        },
        "reports": reports,
    }
    manifest = evidence / "candidate.json"
    manifest.write_text(json.dumps(data))
    result, digest = verifier.candidate_identity(root, manifest)
    assert result == data and digest == digest_file(manifest)
    for key, value in (
        ("revision", "other"),
        ("platform", "linux/arm64"),
        ("frontend_libc", "glibc"),
        ("locks", {}),
        ("stages", {}),
        ("base_images", {}),
        ("reports", {}),
        ("stages", {**data["stages"], "runtime": "invalid"}),
    ):
        manifest.write_text(json.dumps({**data, key: value}))
        with pytest.raises(verifier.GateError):
            verifier.candidate_identity(root, manifest)
    manifest.write_text(json.dumps(data))
    monkeypatch.setattr(verifier, "image_id", lambda root, identifier: "other")
    with pytest.raises(verifier.GateError):
        verifier.candidate_identity(root, manifest)
    verifier.candidate_identity(root, manifest, inspect_images=False)
    monkeypatch.setattr(verifier, "image_id", lambda root, identifier: identifier)
    (evidence / "app.tar").write_text("changed")
    with pytest.raises(verifier.GateError):
        verifier.candidate_identity(root, manifest)


def test_go_module_scan_must_match_complete_locked_graph() -> None:
    expected = {"example": "v1.0.0"}
    report = {
        "ArtifactType": "filesystem",
        "Results": [
            {
                "Target": "go.mod",
                "Type": "gomod",
                "Packages": [
                    {"Name": "root", "Relationship": "root"},
                    {"Name": "example", "Version": "v1.0.0"},
                ],
            }
        ],
    }
    assert verifier.go_module_findings(report, expected) == []
    report["Results"][0]["Vulnerabilities"] = [
        {
            "VulnerabilityID": "CVE-fixture",
            "PkgName": "example",
            "InstalledVersion": "v1.0.0",
            "Severity": "HIGH",
        }
    ]
    assert verifier.go_module_findings(report, expected)[0]["severity"] == "high"
    with pytest.raises(verifier.GateError):
        verifier.go_module_findings(report, {"example": "v2.0.0"})
    with pytest.raises(verifier.GateError):
        verifier.go_module_findings({**report, "ArtifactType": "container_image"}, expected)
    with pytest.raises(verifier.GateError):
        verifier.go_module_findings({**report, "Results": []}, expected)

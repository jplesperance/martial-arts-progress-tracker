"""Exercise candidate audit collection and immutable review with synthetic tool outputs."""

import hashlib
import importlib.metadata
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import verify_candidate as verifier


def test_completed_scans_preserve_findings_and_require_review(tmp_path, monkeypatch) -> None:
    root = tmp_path / "source"
    (root / "deploy/caddy").mkdir(parents=True)
    (root / "deploy/uv").mkdir(parents=True)
    (root / "deploy/pnpm").mkdir(parents=True)
    (root / "deploy/caddy/go.mod").write_text("module root\nrequire example v1.0.0\n")
    for scanner in ("trivy", "gitleaks"):
        scanner_dir = root / "deploy/scanners" / scanner
        scanner_dir.mkdir(parents=True)
        (scanner_dir / "go.mod").write_text("module root\nrequire example v1.0.0\n")
        (scanner_dir / "linked-modules.txt").write_text("example v1.0.0\n")
    scanner_binary = tmp_path / "test-scanner"
    scanner_binary.write_text("test scanner")
    scanner_hash = verifier.digest_file(scanner_binary)
    (root / "deploy/uv/Cargo.lock").write_text(
        '[[package]]\nname="uv"\nversion="0.14.0"\n[[package]]\nname="rsa"\nversion="0.10.0"\n'
    )
    (root / "deploy/pnpm/Cargo.lock").write_text('[[package]]\nname="pnpm"\nversion="12.30.1"\n')
    (root / "frontend").mkdir()
    (root / "deploy/toolchain.lock.json").write_text(
        json.dumps(
            {
                "bootstrap": {
                    "uv": {"version": "fixture"},
                    "node": {"version": "26.15.1", "executable_sha256": "fixture"},
                    "pnpm": {"version": "fixture", "executable_sha256": "fixture"},
                },
                "tools": {
                    "trivy": {"version": "fixture", "executable_sha256": scanner_hash},
                    "gitleaks": {"executable_sha256": scanner_hash},
                },
                "images": {"alpine": {"libc": "musl"}},
            }
        )
    )
    (root / "frontend/pnpm-lock.yaml").write_text(
        json.dumps(
            {
                "packages": {
                    "example@1": {"resolution": {"integrity": "fixture"}},
                    "native-gnu@2": {"resolution": {"integrity": "fixture"}, "libc": ["glibc"]},
                    "native-musl@2": {"resolution": {"integrity": "fixture"}, "libc": ["musl"]},
                }
            }
        )
    )
    candidate_dir = tmp_path / "candidate"
    candidate_dir.mkdir()
    candidate_path = candidate_dir / "candidate.json"
    candidate_path.write_text("{}")
    (candidate_dir / "runtime-packages.json").write_text('{"example":"1"}')
    (candidate_dir / "uv-binary.sha256").write_text("fixture\n")
    monkeypatch.setattr(verifier, "check_installed_tool", lambda *a: scanner_binary)
    (candidate_dir / "frontend-packages.json").write_text(
        '[{"name":"example","version":"1"},{"name":"native-musl","version":"2"}]'
    )
    images = {key: "sha256:" + str(i) * 64 for i, key in enumerate(("python", "alpine"), 1)}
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
            "uv-build": "sha256:" + "a" * 64,
        },
    }
    monkeypatch.setattr(verifier, "candidate_identity", lambda *a, **k: (data, "candidate"))
    monkeypatch.setattr(
        verifier,
        "run",
        lambda args, root: {
            "uv --version": "uv fixture",
            "pnpm --version": "fixture",
            "node --version": "v26.15.1",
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
        elif scope == "pnpm-audit":
            path.write_text(
                '{"metadata":{"totalDependencies":3,"vulnerabilities":{"high":0}},"advisories":{}}'
            )
        elif scope == "pnpm-inventory":
            path.write_text(
                '[{"name":"example","version":"1"},{"name":"native-gnu","version":"2"}]'
            )
        elif scope in {"pnpm-signatures", "pnpm-target-signatures"}:
            if scope == "pnpm-target-signatures":
                assert args[:2] == ["docker", "run"]
                assert data["stages"]["frontend-build"] in args
            path.write_text("3 packages have verified registry signatures\n")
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
        elif scope in {"scan-go-modules", "scan-gitleaks-modules", "scan-trivy-modules"}:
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
        elif scope == "scan-uv-modules":
            path.write_text(
                json.dumps(
                    {
                        "ArtifactType": "filesystem",
                        "Results": [
                            {
                                "Target": "Cargo.lock",
                                "Type": "cargo",
                                "Packages": [
                                    {"Name": "uv", "Version": "0.14.0"},
                                    {"Name": "rsa", "Version": "0.10.0"},
                                ],
                            }
                        ],
                    }
                )
            )
        elif scope == "scan-pnpm-modules":
            path.write_text(
                json.dumps(
                    {
                        "ArtifactType": "filesystem",
                        "Results": [
                            {
                                "Target": "Cargo.lock",
                                "Type": "cargo",
                                "Packages": [{"Name": "pnpm", "Version": "12.30.1"}],
                            }
                        ],
                    }
                )
            )
        elif scope == "scan-scanner-binaries":
            assert args[:2] == ["trivy", "rootfs"]
            path.write_text(
                json.dumps(
                    {
                        "ArtifactType": "filesystem",
                        "Results": [
                            {
                                "Target": tool,
                                "Type": "gobinary",
                                "Packages": [{"Name": "example", "Version": "v1.0.0"}],
                            }
                            for tool in ("gitleaks", "trivy")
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
                        "Results": [
                            {
                                "Target": "test-image",
                                "Class": "os-pkgs",
                                "Type": "alpine",
                                "Packages": [{"Name": "example", "Version": "1"}],
                                "Vulnerabilities": vulnerabilities,
                            }
                        ],
                    }
                )
            )
        elif scope.startswith("sbom-"):
            path.write_text(
                '{"bomFormat":"CycloneDX","metadata":{"component":{"name":"image"}},"components":[{"name":"example","version":"1"}]}'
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
    assert index["results"]["scan-uv-modules"]["outcome"] == "PASS"
    assert index["results"]["scan-pnpm-modules"]["outcome"] == "PASS"
    assert index["results"]["sbom-stage-proxy"]["outcome"] == "PASS"
    assert index["results"]["scan-base-alpine"]["outcome"] == "PASS"
    assert index["results"]["pnpm-inventory"]["outcome"] == "PASS"
    assert index["results"]["pnpm-target-signatures"]["outcome"] == "PASS"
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
    copied_audit = deepcopy(original_index)
    copied_audit["results"]["scan-stage-proxy"] = copied_audit["results"]["scan-go-modules"]
    (audit_dir / "audit-index.json").write_text(json.dumps(copied_audit))
    with pytest.raises(verifier.GateError, match="audit scope identity mismatch"):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    (audit_dir / "audit-index.json").write_text(json.dumps(original_index))
    copied_review = deepcopy(original_review)
    copied_review["results"]["security-review"] = copied_review["results"]["contract-review"]
    (review_dir / "review-index.json").write_text(json.dumps(copied_review))
    with pytest.raises(verifier.GateError, match="review scope identity mismatch"):
        verifier.aggregate(candidate_path, audit_dir, review_dir, "G03")
    (review_dir / "review-index.json").write_text(json.dumps(original_review))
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
    del missing["results"]["pnpm-audit"]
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
    (root / "deploy/uv").mkdir(parents=True)
    (root / "deploy/pnpm").mkdir(parents=True)
    locks = {
        "uv.lock": "python",
        "frontend/pnpm-lock.yaml": "pnpm",
        "deploy/pnpm/Cargo.lock": '[[package]]\nname="pnpm"\nversion="12.30.1"\n',
        "deploy/uv/Cargo.lock": '[[package]]\nname="uv"\nversion="0.14.0"\n[[package]]\nname="rsa"\nversion="0.10.0"\n',
        "deploy/caddy/go.mod": "module root\nrequire github.com/caddyserver/caddy/v2 v2.11.9\n",
        "deploy/caddy/go.sum": "go-fixture",
    }
    for scanner in ("trivy", "gitleaks"):
        (root / "deploy/scanners" / scanner).mkdir(parents=True)
        locks[f"deploy/scanners/{scanner}/go.mod"] = "module root\nrequire example v1.0.0\n"
        locks[f"deploy/scanners/{scanner}/go.sum"] = "go-fixture"
        locks[f"deploy/scanners/{scanner}/linked-modules.txt"] = "example v1.0.0\n"
    for path, text in locks.items():
        (root / path).write_text(text)
    toolchain = root / "deploy/toolchain.lock.json"
    toolchain.write_text(
        '{"images":{"alpine":{"libc":"musl"}},"tools":{"go":{"version":"1.27.5"}}}'
    )
    lock_digests = {path: digest_file(root / path) for path in locks}
    inputs = {**lock_digests, "deploy/toolchain.lock.json": digest_file(toolchain)}
    revision = "a" * 40
    monkeypatch.setattr(verifier, "clean_source", lambda path: (revision, inputs))
    image = "sha256:" + "1" * 64
    monkeypatch.setattr(verifier, "image_id", lambda root, identifier: identifier)
    evidence = tmp_path / "candidate"
    evidence.mkdir()
    reports = {}
    corpus = root / verifier.POLICY_LOOKUP_SOURCE
    corpus.parent.mkdir(parents=True, exist_ok=True)
    corpus.write_bytes(Path(verifier.POLICY_LOOKUP_SOURCE).read_bytes())
    inputs[verifier.POLICY_LOOKUP_SOURCE] = verifier.POLICY_LOOKUP_SHA256
    monkeypatch.setattr(verifier, "container_digest", lambda *args: verifier.POLICY_LOOKUP_SHA256)
    for name in (
        "password-policy.sha256",
        "frontend-build-build.json",
        "python-build-build.json",
        "runtime-build.json",
        "proxy-build.json",
        "proxy-build-build.json",
        "uv-build-build.json",
        "uv-modules.txt",
        "uv-binary.sha256",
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
                "password-policy.sha256": verifier.POLICY_LOOKUP_SHA256 + "\n",
                "uv-modules.txt": "uv v0.14.0\nrsa v0.10.0\n",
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
        "base_images": {name: image for name in ("python", "alpine")},
        "stages": {
            name: image
            for name in (
                "uv-build",
                "frontend-build",
                "python-build",
                "runtime",
                "proxy-build",
                "proxy",
            )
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


def test_cargo_scan_and_pnpm_signatures_fail_closed(tmp_path) -> None:
    expected = {("rsa", "0.10.0")}
    report = {
        "ArtifactType": "filesystem",
        "Results": [
            {
                "Target": "Cargo.lock",
                "Type": "cargo",
                "Packages": [{"Name": "rsa", "Version": "0.10.0"}],
            }
        ],
    }
    assert verifier.cargo_module_findings(report, expected) == []
    report["Results"][0]["Vulnerabilities"] = [
        {
            "VulnerabilityID": "CVE-fixture",
            "PkgName": "rsa",
            "InstalledVersion": "0.10.0",
            "Severity": "MEDIUM",
        }
    ]
    assert verifier.cargo_module_findings(report, expected)[0]["severity"] == "medium"
    with pytest.raises(verifier.GateError):
        verifier.cargo_module_findings(report, {("rsa", "0.9.10")})
    with pytest.raises(verifier.GateError):
        verifier.cargo_module_findings({**report, "Results": []}, expected)
    proof = tmp_path / "signatures.txt"
    proof.write_text("225 packages have verified registry signatures\n")
    verifier.check_pnpm_signatures(proof, 225)
    with pytest.raises(verifier.GateError):
        verifier.check_pnpm_signatures(proof, 224)

# ADR-013 — R001 locked uv source build

- Status: Accepted, 2026-12-22 UTC, by the project maintainer following the successful patched uv source and authentication tests, conditional on verified Alpine musl compatibility and full G03 checks.
- Scope: approved R001 Python dependency build and authoring/CI tool. Extends ADR-006 and ADR-010.

## Decision

Build uv 0.14.0 from its signed publisher release commit `5fa93ac02c84eea0a6dd6eb672562b94d79a75a6`. Pin the verified source archive, reviewed minimal reqsign API patch and complete Cargo lock from the evaluated source. Reqsign 0.21.0 introduces RSA 0.10.0 through reqsign-crypto-rustcrypto and explicit signing contexts. Preserve the prior cloud-signing behavior with the publisher's default context and crypto provider. The source experiment passed 109 upstream uv-auth unit tests, resolved the original Python lock and installed all 19 locked application distributions. Fresh Trivy Cargo lock scan covered 742 package/version identities with zero findings.

Use the publisher's checksum-pinned Rust 1.100.1 musl compiler, Cargo and standard library components and verified signed Alpine build APKs. Build the static musl uv executable in a retained isolated build stage and use the same executable for Ubuntu authoring/CI and Alpine Python build. Record actual resolved Cargo modules and match the host and Python builder binary digests to the retained source stage. The candidate gate verifies the entire Cargo lock separately from every actual image scope. Preserve the Python application lock, wheel-only install and no automatic Python download requirements.

## Alternatives and consequences

Retaining official uv leaves RSA 0.9.10 in the shipped tool and requires scoped review. The published compatible reqsign 0.20 branch still uses RSA 0.9. A direct 0.21 bump failed upstream compilation because the default signers now require explicit contexts. The reviewed small API migration and explicit crypto feature passed upstream tests. Building a patched tool requires independent source checksum, toolchain, locked graph, binary provenance and audit review. A static musl executable can eliminate the need for two separate host/builder binaries if actual cross-platform compatibility is verified.

## Verification

T002/T004/T036/T038/T040 verify source, toolchain, patch and lock digests, locked Cargo graph and actual linked binary/inventory, build-stage image and SBOM, both host and builder Python synchronization and export, two independent clean candidate preparations and all applicable G03 control and acceptance results. No historical finding disposition transfers to changed tools.

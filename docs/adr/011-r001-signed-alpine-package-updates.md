# ADR-011 — R001 signed Alpine package updates

- Status: Accepted, 2026-12-22 UTC, within the maintainer's explicit request to update packages to remediate vulnerabilities and pass G03.
- Scope: package maintenance of the pinned Python, Node and Caddy images for R001; extends [ADR-010](010-r001-alpine-python-node-bases.md) and [ADR-006](006-r001-foundation-design.md).

## Decision

Retain the verified publisher image digests and add the reviewed, exact amd64 Alpine security updates. The Python build and runtime use BusyBox 1.38.0-r13 (including binsh and ssl_client) and SQLite 3.54.1-r1. The Node stage uses the same BusyBox update. Build a separate proxy image from the pinned Caddy Alpine 3.24 base with BusyBox 1.37.0-r35, OpenSSL libraries 3.5.10-r0 and zlib 1.4-r0. The Caddy release binary is unchanged by these OS updates. Package archives, release repository paths, versions and content SHA-256 are committed, and the installer requires the Alpine signature and verified installed versions. Dependency installation cannot fetch unreviewed transitive APKs. Source hashes bind these inputs to each clean candidate.

The actual proxy stage ID and archive are recorded in the candidate manifest, and the publisher base and derived image both receive individual vulnerability and SBOM reports. The application dependency locks and operational acceptance criteria remain binding.

## Alternatives and consequences

Waiting for new publisher base digests would avoid maintaining patch lists but delays published Alpine fixes. An unrestricted package upgrade would introduce changing package inputs and impede independent clean preparation. Exact signed package archives provide repeatable inputs and require explicit review when packages change. If an archived version is no longer available, the candidate build fails until an updated reviewed lock is available. The maintainer has also authorized evaluation of custom hardened tool builds for the remaining bundled dependencies. Adoption of those builds requires provenance and compatibility verification.

## Verification

Verify package download digests, trusted signatures and installed versions. Re-run T004/T036/T038/T040 on two isolated clean candidates, with actual T025/T026/T032 packaged and recovery acceptance. Verify Caddy retains the approved parser statuses, security headers, mTLS and privilege boundaries. Residual base and bundled tool findings remain subject to the approved finding-specific review policy. No advisory disposition is implied by the package updates.

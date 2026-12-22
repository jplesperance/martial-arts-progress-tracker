# ADR-012 — R001 locked Caddy source build

- Status: Accepted, 2026-12-22 UTC, by project maintainer after the zero-finding exploratory image and isolated compatibility checks.
- Scope: Caddy proxy build and runtime under [ADR-006](006-r001-foundation-design.md). Supersedes the Caddy-specific image and APK selection in [ADR-011](011-r001-signed-alpine-package-updates.md).

## Decision

Build the standard Caddy modules from the published Caddy v2.11.9 Go module with Go 1.27.5 and the exact reviewed Go module graph in `deploy/caddy/go.mod` and `deploy/caddy/go.sum`. Use the upstream standard entry point with its attribution. The publisher Go archive checksum, official Go checksum service, module lock verification and read-only module resolution establish build-input identity. The retained proxy-build stage captures the resolved module and linked binary inventories. Independently compare the runtime executable's SHA-256 to the builder executable and require complete Go module vulnerability scanning in addition to image scans and SBOMs.

The base of both Caddy stages is the official Alpine 3.25.1 Linux amd64 child manifest, patched with the same signed BusyBox archives already reviewed for the frontend. The runtime carries the Caddy executable and license, config/data locations matching the tested upstream image, and non-root UID/GID 10002. Preserve the approved Caddyfile, mTLS, local CA, resource limits, guarded operation and parser provisions in ADR-008/009.

The experimental released-module build used upgraded klauspost/compress, smallstep/certificates, step crypto, golang.org/x/crypto, golang.org/x/net and OpenTelemetry SDK modules including sdk/log v1.47.0. Go modules resolved and verified successfully. The exploratory Alpine image reported zero vulnerabilities in its OS and Go binary, and the exact exploratory runtime passed packaged Firefox and ingress tests against the patched app. See V068 for hashes, source and limitations.

## Alternatives and consequences

The signed development revision built but did not descend from v2.11.9 and its dependency graph broke the released source's QUIC API. A targeted, published-module build preserves the released application and compatible QUIC version while resolving the reported Go vulnerabilities. The standard Caddy module wrapper reduces custom code and introduces explicit Go toolchain and module lock maintenance. The Go build graph, builder image and runtime each require fresh audit and provenance verification. The exploratory image is evidence of feasibility. The committed candidate requires independent clean preparation and all applicable acceptance and review evidence. Retain the previous verified artifacts for controlled rollback.

## Verification

T004/T036/T038/T040 verify the approved Go archive hash, module checksum/lock, source and linked module inventories, complete Trivy module graph, matching runtime binary digest, all base/stage image scopes and two clean builds. Re-run T025/T026/T032/T041/T043 packaged TLS/browser, parser, privilege, resource bounds, storage, offline and recovery checks. Any graph discrepancy or missing audit scope blocks G03. Remaining npm, uv and other tool findings require their own remediation or approved dispositions.

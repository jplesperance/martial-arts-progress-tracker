# ADR-016 — R001 locked scanner source builds

- Status: Accepted by the project maintainer, 2026-12-22 UTC, for patched source builds subject to verification.
- Scope: standalone Gitleaks and Trivy used for candidate and CI verification.

## Decision

Build Gitleaks 8.30.1 and Trivy 0.77.0 from the exact release source commits and archive digests in the toolchain manifest with the approved Go 1.27.5 compiler. The released binaries contain Go advisories, including an applicable JSON parser issue in Trivy. Upstream latest release checks confirmed those versions remain current. Keep the patched go.mod and go.sum in the repository, verify the Go checksum database, disable unreviewed Go environment settings, and compile offline after locked download and verification. Use publisher release build tags and linker version metadata.

Evaluate and retain full source module and linked executable graphs. Gitleaks uses updated archive, compression, crypto and transitive modules, while Trivy uses x/net 0.65.0 and its compatible transitive updates. No scanner rules or vulnerability classes are disabled. Disable optional Trivy telemetry and version check during the gate, verifying current versions separately against approved publisher sources. Gitleaks reads the local Git and working tree and uses its default zero archive depth explicitly.

## Verification

Independent evaluation of Gitleaks found zero advisories in the 75-requirement source graph and 65-package binary graph, passed the default upstream test suite and the production build-tag runtime test suite, and detected the synthetic positive secret in both Git and directory modes while clean fixtures passed. The release-tag-only source generators do not compile under the upstream release regex tag; the complete default suite and compiled runtime packages pass.

Trivy's 475-requirement complete source lock retains eight advisories in source-only docker/distribution, docker/docker and deprecated openpgp modules. The independent offline production dependency graph contains 378 modules and none of these three, with zero vulnerability findings. The maintainer approved non-applicability only for these eight findings contingent on the final executable inventory confirming absence. Retain all source and binary findings and matching candidate-specific evidence. The G03 acceptance requires actual patched tool builds and current audit/secret/config and packaged verification with their executable inventories, no unresolved findings, and the ordinary review and approval requirements.

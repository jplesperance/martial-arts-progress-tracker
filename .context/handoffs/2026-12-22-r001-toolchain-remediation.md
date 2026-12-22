# R001 toolchain remediation and G03 checkpoint

- Branch: `feature/001-secure-application-foundation`
- Starting revision for this checkpoint: `2f35830bffbcfa338bf5d3a0d15b2fc4100fe129`
- Status: G03 in progress; G04/G05 not run.
- Governing approvals: V017, V069 and ADR-013 through ADR-016 with V071–V075 actual scope decisions.
- Test environment: isolated Ubuntu 26.04.1 reference guest, 2 vCPU/4 GiB, 80 GiB system disk, separate disposable LUKS volume. Previous candidate stopped, storage checksum verified and encrypted device locked before new builds.

The native static uv and npm-free frontend graph were evaluated successfully. Independent Gitleaks and Trivy builds have clean binary graph scans, and the corresponding pinned full source locks and linked graphs are present. Source-only findings are individually scoped and maintainer-approved contingent on matching final evidence. The exact guest scanner build retry moves Go compile work from quota-limited /tmp to a protected system filesystem directory. No production changes.

Before completing G03, verify independent exact scanner executables, two clean committed candidate builds, full fresh advisory and SBOM collection, actual trusted dual-family packaged Firefox and ingress/reboot/offline/storage/mTLS/journal checks, static analysis and candidate-specific independent reviews. Record exact manifest and report hashes in the validation record and require the aggregate gate. Maintain separate G04/G05 workflows.

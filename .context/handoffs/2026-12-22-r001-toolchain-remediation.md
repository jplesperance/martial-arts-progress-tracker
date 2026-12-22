# R001 toolchain remediation and G03 checkpoint

- Branch: `feature/001-secure-application-foundation`
- Starting revision for this checkpoint: `2f35830bffbcfa338bf5d3a0d15b2fc4100fe129`
- Status: G03 PASS; T001–T044 complete; G04/G05 not run.
- Governing approvals: V017, V069 and ADR-013 through ADR-016 with V071–V075 actual scope decisions.
- Test environment: isolated Ubuntu 26.04.1 reference guest, 2 vCPU/4 GiB, 80 GiB system disk, separate disposable LUKS volume. Previous candidate stopped, storage checksum verified and encrypted device locked before new builds.

The native static uv and npm-free frontend graph were evaluated successfully. Independent Gitleaks and Trivy builds have clean binary graph scans, and the corresponding pinned full source locks and linked graphs are present. Source-only findings are individually scoped and maintainer-approved contingent on matching final evidence. The exact guest scanner build retry moves Go compile work from quota-limited /tmp to a protected system filesystem directory. No production changes.

Before completing G03, verify independent exact scanner executables, two clean committed candidate builds, full fresh advisory and SBOM collection, actual trusted dual-family packaged Firefox and ingress/reboot/offline/storage/mTLS/journal checks, static analysis and candidate-specific independent reviews. Record exact manifest and report hashes in the validation record and require the aggregate gate. Maintain separate G04/G05 workflows.

## Completed checkpoint

Exact candidate 72cf8bfb8133e5c61ca8b0ee8e14cc4d7c8ad335. V079–V083 record full local quality, both independent builds, all 31 current audit scopes, approved 43 specific findings, all exact operational acceptance, named independent reviews and successful G03 aggregate exit 0. Actual review index SHA f6bc223b850ff07d1b22515b6cd28bd97d911c11580dc68cd8b085d54c279a8a; guest protected evidence is /home/ubuntu/r001-review-rootfs-a with separate candidate and audit directories. Guest services stopped and encrypted disposable device locked, synthetic marker removed, WAN restored. Roadmap Validating; integration/release remain pending and require separately authorized actual merge candidate and current evidence.

# ADR-007 — R001 isolated reference OS revision

- Status: Accepted, 2026-12-21 UTC, by project maintainer.
- Scope: R001 isolated acceptance environment only. This amends the reference operating system selection in [ADR-006](006-r001-foundation-design.md).
- Evidence baseline: `63fe0c3ced337fe238ff64c4f395799ec67382ba` on `feature/001-secure-application-foundation`.

## Decision and rationale

The maintainer explicitly approved Ubuntu 26.04.1 LTS amd64 as the revised reference profile. The available SSH-accessible host reports Ubuntu 26.04.1 amd64, Docker Engine 29.10.2 through passwordless sudo, and Compose 5.8.1. [Docker Engine's Ubuntu installation documentation](https://docs.docker.com/engine/install/ubuntu/) lists Ubuntu 26.04 LTS amd64 as a supported platform. This OS revision allows the available environment to support R001 testing. Retaining the original 24.04 reference would require separate provisioning. A dedicated isolated VM on the supplied host is a feasible method of preserving the approved 2-logical-CPU/4-GiB acceptance envelope and avoiding interference with other workloads on that host; the maintainer separately authorized provisioning a dedicated VM on 2026-12-21 to preserve the unrelated host workload.

Keep Docker Engine 28 or later, compatible Compose, the reference resource envelope, the trusted dual-stack LAN boundary, offline DNS and Firefox requirements, dedicated mTLS, protected LUKS2, recovery, journald and all engineering and security gates established in ADR-006. The existing GitHub Actions Ubuntu 24.04 hosted runner remains a build and CI execution environment. The revised isolated runtime profile must be independently verified. Existing ASVS gap dispositions and R002 reassessment requirements remain binding. No additional risk acceptance or home-server deployment is authorized.

## Verification and consequences

Repeat actual platform-specific Docker, firewall, Firefox, storage, journal, TLS, privilege and offline/reboot acceptance for this revised profile at T025, T026 and T032. Review actual package and host inventories, candidate graphs, tool provenance and advisories under T040, G04 and G05. Record candidate evidence against exact artifact identities and the actual isolated environment. If the host cannot provide the required isolated network, protected storage, bounded logs and resource envelope, provision or obtain a separate authorized isolated environment before executing those checks.

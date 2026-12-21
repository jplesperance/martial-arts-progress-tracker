# R001 SSH test host and reference profile amendment

- Branch `feature/001-secure-application-foundation`, baseline commit `63fe0c3ced337fe238ff64c4f395799ec67382ba`.
- The maintainer authorized SSH testing and GitHub commit/push. The previously committed local R001 work was restored to its dedicated feature branch, pushed to the authorized repository and cloned cleanly on the supplied host. Remote main remained at the prior planning commit.
- Host discovery: Ubuntu 26.04.1 LTS amd64, Docker Engine 29.10.2 via confirmed passwordless sudo, Compose 5.8.1. Non-privileged lock/bootstrap and baseline tests passed (75 Python, 4 frontend; four environment-dependent tests not run). The host has an unrelated running container, more resources than the 2 CPU/4 GiB reference and active host swap. The actual isolated fixture is not yet established.
- The maintainer explicitly approved Ubuntu 26.04.1 as the revised OS profile on 2026-12-21. See ADR-007 and validation V035/V036 for the amended approved design and digests. Remaining R001 controls and task/status requirements persist.
- The proposed dedicated guest test VM avoids changes to unrelated workload, host journal/firewall/swap and host reboot. The maintainer separately confirmed provisioning the dedicated VM after the host inspection. No production operations or integration/release authorized by the profile amendment.

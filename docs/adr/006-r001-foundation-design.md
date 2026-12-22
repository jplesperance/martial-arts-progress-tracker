# ADR-006 — R001 application, ingress and protected storage foundation

- Scope: R001 only, with implications for R002 identity and R011 recovery boundaries.
- Evidence revision: `ab9b6cd7384cee26bba4fc76c24ad3f80fdeb6b3` on `feature/001-secure-application-foundation`.
- Date: 2026-12-16 local (2026-12-17 UTC).
- Evidence: [approved R001 specification](../../specs/001-secure-application-foundation/spec.md), [research D01–D06](../../specs/001-secure-application-foundation/research.md), [design plan](../../specs/001-secure-application-foundation/plan.md).

## Status, date and decision owner

**Approved — R001 design**, 2026-12-18. Maintainer approval recorded in the feature validation index, including the Ubuntu 24.04 amd64/Docker 28+ reference profile, GitHub Actions and bounded protected journald. Existing React/Python/SQLite/Docker, trusted dual-stack LAN, internal mTLS, tracker.home.arpa/HSTS, LUKS2 and manual offline unlock, Firefox and five-second ready-shell target remain binding. The two scoped ASVS gaps remain R001-only with reassessment at R002 G02. Actual runtime, credentials, home-server configuration and CI enforcement remain implementation/gate verification work.

The maintainer subsequently approved the reference OS revision recorded in [ADR-007](007-r001-reference-profile-revision.md) on 2026-12-21.

## Context and decision drivers

- R001 must run on the trusted LAN over protected transport, with offline startup and offline restarts, an explicitly initialized empty database, durability across container replacement, safe failure when existing storage is unavailable and no protected operations before R002.
- One person, two future roles and a local home server favor simple same-origin, reproducible deployment. The 5 s ready-shell target and resource limits require actual environment measurements. Removed-disk protection (TH-018) and secure unlock/recovery constrain storage and key placement.
- P02/P03/P06–P10/P14 and existing ADR-001/002/005 require a documented trust model, interface, data lifecycle, minimal dependencies and candidate-specific evidence.

## Options and tradeoffs

| Option | Constraint fit / benefits | Costs / risks |
|---|---|---|
| A. Single FastAPI app serving bundled React, separate Caddy TLS ingress. SQLite/SQLAlchemy/Alembic on manually unlocked LUKS2 host volume | One app release and origin, typed API contract, local trust and offline use, explicit persisted state, separate TLS/key and app ownership | Operator manages CA trust, host routing/IPv6, storage unlock and recovery. Two image inventories. Single host remains point of failure. |
| B. Flask or Django app serving bundled assets with host-operated TLS and same encrypted storage | Feasible local deployment, mature ecosystems | Flask needs added schema tooling. Django's broader integrated stack is unnecessary for current foundation. Host TLS installation introduces separately managed package lifecycle. |
| C. Independently deployed React and Python containers with proxy and same protected store | Independent release cadence | Additional service coordination and same-origin/routing configuration. No first-release requirement justifies it. |

Plaintext storage protected by permissions alone cannot meet approved removed-disk protection. App-side custom encryption, internet-dependent certificate issuance and automatic database bootstrap are excluded by the requirements. Host-side encryption and explicit initialization protect the lifecycle without adding application cryptography or hidden startup mutations.

## Decision and rationale

Adopt option A and the selections in [D01–D06](../../specs/001-secure-application-foundation/research.md). Retain Python 3.13, select FastAPI/Pydantic/Uvicorn and SQLAlchemy/Alembic, React 19 with TypeScript/Vite and Node 24 build stage. Exact pins and candidate-specific graph inventories follow approved locking/compatibility checks. Caddy `tls internal` with verified local trust and persistent proxy-only CA material, TCP 443 bound only to approved trusted-LAN IPv4 and IPv6 addresses at tracker.home.arpa (local offline DNS A/AAAA and one-year HSTS including subdomains), no direct backend publication, explicit Docker-aware ingress filter on both families. Internal proxy and designated loopback probe use mTLS with dedicated internal trust anchors, distinct service keys and approved peer boundaries. Host journald preserves operator-only bounded service/guard diagnostics and manual review. Application image contains local assets and service, no external runtime requests. Single SQLite file on verified encrypted filesystem, manual offline local unlock, app and proxy separate non-root least-privilege directories, existing-only normal startup and explicit serialized no-clobber initialization. Review protected key recovery, file permissions, temp/journal/swap and host configuration before affected implementation. Use proposed limits and actual test profile defined in the plan. No domain logic, account implementation or USB restore in this scope.

### Approved remediation refinements and tradeoffs

- Dual stack preserves FR-002 access across both trusted address families. IPv4-only was considered and rejected because it would narrow the approved scope. Actual trusted prefixes/interfaces and rules require isolated verification (TH-001).
- Internal mTLS replaces isolated HTTP to satisfy the proposed ASVS internal transport/identity requirements. It adds certificate provisioning and renewal duties. Dedicated service keys, issuer isolation and verified offline rotation are required; TLS validation bypass or plaintext fallback is disallowed (TH-001/024).
- Local home.arpa naming avoids an external runtime DNS requirement. Dedicated hostname HSTS requires initial root trust and verified resolution, including offline testing.
- Conventional LUKS2 is approved for R001 with the explicit V11.3.3 target gap. Ubuntu documents authenticated disk encryption as experimental. Retain protected storage, restricted access, separate unlock/recovery material, SQLite integrity/transaction checks, detected-corruption safe failure and verified recovery; unauthorized ciphertext modifications can evade detection. Reassess authenticated-storage feasibility at R002 G02 before account data.
- Host journald with operator-only access and manual review meets the selected monitoring approach and avoids an external collector. The R001 V16.4.3 gap is explicitly approved: host compromise can compromise logs, and manual detection may be delayed. Verify separation from container writes, bounded persistent retention, failure retrieval and documented manual review/escalation. Reassess at R002 G02 before authenticated user activity.

## Consequences and residual risks

- R002 can add server-side identity/authorization at the versioned same-origin contract boundary. No protected endpoint is present in R001, and the single-host authentication exception is inapplicable.
- R011 inherits the active-store classification and migration/recovery constraints. USB media encryption/snapshot replacement/restore verification still require its own design and approval. No USB recovery assumption is tested by R001.
- Operator must retain recovery material separately from disk, maintain local CA trust and renewal, verify real ingress and unmount/start order, and review logs. Unlocked host compromise, privileged operator compromise, hostile LAN clients, denial of service, loss of unlock/recovery credentials and single-server outage remain residual risks. Only the two explicitly approved R001-scoped ASVS target gaps are accepted; no other risk acceptance is inferred.
- Approved reference Ubuntu 24.04 amd64/Docker 28+ and compatible Compose; GitHub Actions provider. Actual protected isolated host/network/firewall/DNS/CA/key/volume/name and tool versions require evidence before their affected use. Home-server configuration must be verified before authorized deployment, actual CI/remote and branch protection before G04. The original reference OS is superseded for R001 acceptance by [ADR-007](007-r001-reference-profile-revision.md). Actual CI protection and candidate evidence remain required.

## Rollout, rollback and verification

Implement approved lock/verification baseline, protected storage and explicit initial schema, typed shell/status with synchronized contracts, then packaging/ingress and candidate tests. Validate approved isolated host profile, removed-disk and local unlock with synthetic marker, safe startup failures, schema/identity and no-clobber semantics, exact persisted record across replacement, actual Firefox five-second max, offline WAN isolation/reboot, TLS/access and abuse bounds. Initial revision has no historical prior schema. Test controlled failure and compatible recovery using synthetic verified copy. Later upgrades must review from/to schema and recovery before migration. On fault preserve existing store, stop unsafe candidate, restore compatible artifact with verified existing/recovery state. Never reset or fall back to new empty data. G04/G05 fresh dependency graphs and candidate-specific provenance/verification are independent gates. Production operations require separate authorization.

## Related decisions

Refines [ADR-001](001-application-topology.md), [ADR-002](002-identity-and-access.md) and [ADR-005](005-sqlite-persistence-and-backup.md) within R001. Preserves their approved inputs and leaves future identity/USB decisions for the respective features. No supersession or amendment of approved requirements.

## Evidence register

| Option/thematic decision | Evidence and constraint fit |
|---|---|
| A stack and same-origin bundle | [D01–D02](../../specs/001-secure-application-foundation/research.md#d01--runtime-service-framework-and-application-layout), FR-001/003/008/010. |
| A TLS boundary | [D03](../../specs/001-secure-application-foundation/research.md#d03--deployment-topology-and-trusted-lan-transport), FR-002/009, TH-001. |
| A encryption and SQLite lifecycle | [D04](../../specs/001-secure-application-foundation/research.md#d04--protected-data-explicit-initialization-and-schema-evolution), FR-004–007/009, TH-018/026. |
| A bounded runtime and verified supply chain | D05–D06, FR-009–013, P07/P10/P14. Alternatives and evidence links in research. |

## Validation and remaining work

Research and requirements-quality review completed. Maintainer approved the R001 design/profile and IMPLEMENT preflight on 2026-12-18. Exact bootstrap version/artifact provenance verification is required in T002/T003 before use; T004 records pinned toolchain. Isolated storage/network/TLS/host journald verification is required in the affected implementation tasks, and CI configuration and branch protection before G04. The two R001-only ASVS target gap approvals and R002 reassessment remain recorded in the [security matrix](../../specs/001-secure-application-foundation/security-verification.md). No implementation, tests, scans, production changes, dependency lock generation or deployment performed. See [validation index](../../specs/001-secure-application-foundation/validation.md).

Subsequent maintainer-approved amendments are recorded in ADR-008 through ADR-016. Current implementation and candidate-specific verification are tracked in the R001 validation record.

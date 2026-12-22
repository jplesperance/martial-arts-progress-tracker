# R001 analysis remediation handoff

- Date: 2026-12-17 local (2026-12-18 UTC)
- Branch: `feature/001-secure-application-foundation`
- Base commit: `1a0f930f81c61a7cecfc098a2325f0a3f80bcfbc`
- Scope: maintainer authorized remediation of the ten cross-artifact analysis findings. Documentation and design contracts only. No application source, governance amendment, commit, integration or deployment.

## Changes and findings

| Finding | Disposition |
|---|---|
| C1 — Direct implementation entry bypass | AGENTS.md, development workflow, T001 and validation now require an explicit reviewed G02 decision before native setup or implementation. G02 remains blocked. |
| C2 — ASVS and security verification scope | Added requirement-level `security-verification.md` with 253 unique ASVS 5.0.0 Level 1/2 IDs, mapped tasks, proposed N/A and open design decisions, frontend security SAST and targeted packaged DAST. Implementation not run. |
| C3 — Same-change documentation | P12 acceptance added across changed behaviors with T042 final drift verification. |
| C4 — Readiness probe contract | Same status operation covers the approved proxy and local app-container probe; other direct backend access denied. Internal service transport and identity still require review. |
| I1 — LAN address families | Existing FR-002 preserved. IPv4-only restriction is proposed and must be clarified by maintainer before G02. |
| I2 — Implementation boundary | T001 preflight and T002–T044 implementation; T045–T048 remain conditional integration/release activities. |
| I3 — Design status and inventory | Architecture inventory and diagram filled out, approved prior data model scope preserved, ADR-006 and proposed additions remain subject to review. |
| A1 — Exact candidate evidence | Immutable revision-bound records through stable committed validation locator, separate closeout and fresh candidate-specific audits. Actual provider configuration pending. |
| A2 — Error and cache semantics | OpenAPI and browser contract specify bounded routed errors, pre-routing rejection/closure, cache-control and upstream unavailable normalization, mapped to planned tests. |
| U1 — Security diagnostics | Proposed actor/target attribution, bounded event inventory and log-protection verification, T009/T013/T041. |

## Verification

V013 in the feature validation index records structural checks: 48 unchanged unchecked task IDs with backward dependencies, all 13 FR and 6 SC mappings, 64 field citations (45 distinct including aliases), YAML parse and local OpenAPI references, no-store on all seven status-operation responses, 253/253 ASVS IDs, existing reviewer checklist markers, local links, correct feature pointer and clean whitespace. The Python YAML library was absent; the installed Node YAML parser supported the check. No runtime, security, dependency audit, CI or deployment checks were executed.

## Pending work

The approved specification remains unchanged. Maintainer decisions are needed on trusted-LAN IPv4-only versus dual stack, internal service transport and identity, remaining open ASVS verification design items (storage integrity, local HSTS, separated protected logging, maintenance timelines), diagnostic attribution, engineering controls, proposed ADR-006 and actual isolated host/CI profiles. Reconcile the artifacts with those decisions, rerun analysis and applicable validation reviews, then explicitly record G02 and IMPLEMENT readiness before starting any setup. G01 remains passed for planning. G03–G05 have not run. No approvals or risk acceptance inferred. Preserve existing maintainer status edits and reviewer checklist markers.

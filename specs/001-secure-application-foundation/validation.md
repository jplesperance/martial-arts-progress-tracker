# Feature validation — R001

- Feature/branch: `specs/001-secure-application-foundation` / `feature/001-secure-application-foundation`
- Planning input revision: `ab9b6cd7384cee26bba4fc76c24ad3f80fdeb6b3`. Plan artifacts uncommitted during design. Candidate merge/release revision, artifact and graph digests pending implementation. No candidate exists yet.
- Constitution v1.0.0 Approved. Engineering standards v0.1.0 proposed. Feature-specific applicability, paths, controls and thresholds proposed in [plan](plan.md), pending maintainer approval.
- Environment: planning checkout on local shell. No authorized runtime candidate or deployment tested. Actual runtime environment and versions must be captured per candidate.

| ID | Gate | Requirement / control | Method / scope | UTC date/time | Result | Evidence / limitation / disposition |
|---|---|---|---|---|---|---|
| V001 | G01 | P01/P02/P10 | Review committed spec status, 8 confirmations, measurable outcomes and roadmap prerequisites | 2026-12-17 | PASS | Spec at input revision marked Approved, prior checklist 16/16, zero hard prerequisite features. Permits planning. |
| V002 | G02 | P13/P11 | `git status --short --branch`, `git rev-parse HEAD`, `git worktree list`, read feature pointer and `bash .specify/scripts/bash/setup-plan.sh --json` | 2026-12-17 | PASS | Clean start on R001 branch, setup resolved intended spec/plan, template copied. Exit 0. |
| V003 | G02 | P03/P06/P08/P10 | Phase 0 research and Phase 1 artifact design, proposed ADR-006 | 2026-12-17 | PASS | Static design work completed. No technical implementation verification. See research, data model, contracts and plan. |
| V004 | G02 | P02/P07/P13/P14. TM-D01/05/07/08 | Applicable design/profile/ASVS and residual risk decision, task generation, analysis and final constitutional gate | — | BLOCKED | Maintainer approval, actual profile/CI settings, tasks, analysis and final decision pending. No permission to implement yet. |
| V005 | G03/G04/G05 | FR-001–003/009, SC-001. P02/P04/P10 | Actual local TLS, LAN/guest/untrusted/internet/IPv6/direct denial, stable Firefox, online/offline load ≤5 s, restart and test reboot/unlock | — | NOT RUN | See quickstart §4 and planned test profile. Candidate required. |
| V006 | G03/G04/G05 | FR-004–007/009, SC-002/003. P02/P08, TH-018/026 | Explicit init, schema/identity, failure and recovery, synthetic persisted record, removed-disk protection, authorized local unlock | — | NOT RUN | See quickstart §§3/5. Disposable authorized test only. |
| V007 | G03/G04/G05 | FR-008–009, SC-005. P06 | Endpoint-specific contract sync and behavioral tests incl. failure. CLI/browser contract and drift review | — | NOT RUN | Contract proposed, no source yet. Record each actual operation/task separately. |
| V008 | G03/G04/G05 | FR-010/011/013, SC-004/006. P04/P05/P09/P14 | Full quality/tests/coverage, controlled failure/limits/logs, two clean builds, image smoke/provenance | — | NOT RUN | Commands in quickstart and actual environment required. |
| V009 | G04 | FR-011/012, SC-006. P07/P14 | Actual merge candidate fresh affected resolved graph audits on dependency change (plan proposes all candidate graphs), SAST, secrets and container/config scans, code/security/contract/migration/doc review | — | NOT RUN | Must have candidate manifest, current feeds, complete graph evidence, findings and reviewed dispositions. |
| V010 | G05 | FR-012, SC-006. P07/P14 | Fresh all applicable resolved release graphs, full image/proxy/stages/SBOM/provenance, integrated acceptance/recovery and explicit release decision | — | NOT RUN | Separate release candidate. G04/previous audit cannot satisfy. |
| V011 | G02 | P01/P06/P12/P13 | Read-only Python structural checks of plan artifacts, requirement/control ID coverage, active branch/spec pointer, unchanged approved spec/checklist, local links, whitespace, OpenAPI YAML parse/internal references, roadmap statuses. `git diff --check` | 2026-12-17 | PASS | Structural review only, exit 0. Full OpenAPI validator is unavailable in the current planning environment and is a planned implementation check. No endpoint conformance or runtime evidence exists. |

## Residual risks and exceptions

See [plan security review](plan.md#security-design-and-threat-model-review-proposed) and [ADR-006](../../docs/adr/006-r001-foundation-design.md) for proposed controls and residual risks. Physical/unlocked host compromise, insecure LAN configuration, operator/key loss, denial of service and supply-chain risk require actual verification and review. No exception or risk acceptance approved. Any permitted disposition must identify requirement, actual result, candidate, findings, owner, explicit maintainer approval, compensating control, expiry/review and remediation plan. Missing/stale/failed/incomplete required evidence blocks the gate.

## Gate disposition

- G01 planning entry PASS based on existing Approved specification and confirmation record.
- G02 BLOCKED for implementation until proposed plan/ADR/settings and actual applicability/profile approved, tasks and analysis reviewed, unresolved mandatory findings resolved and explicit final approval recorded.
- G03/G04/G05 NOT RUN. Integration and release must reference actual candidate and approvals. No code, test, security or runtime claims during planning.
- For each execution record, add gate/task/requirement/control, exact candidate/diff digest and target, command or method, tool version, UTC date/time, status, scope, result, artifact link/digest, findings and disposition/reviewer. NOT APPLICABLE requires rationale. NOT RUN/FAIL/BLOCKED do not establish mandatory acceptance. Preserve actual verification result even if a constitution-permitted exception approved. No raw secrets in evidence.

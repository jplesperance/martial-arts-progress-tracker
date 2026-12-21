# R001 approved scoped ASVS dispositions

- Local date: 2026-12-17 (2026-12-18 UTC).
- Branch: `feature/001-secure-application-foundation`.
- Base: `1a0f930f81c61a7cecfc098a2325f0a3f80bcfbc`.
- Authorization: maintainer explicitly approved both proposed R001-only dispositions. Documentation/design amendments only.

The approved choices retain conventional LUKS2 for R001 with the applicable V11.3.3 ciphertext integrity gap and protected persistent host journald with documented manual review/escalation with the applicable V16.4.3 separation/detection gap. The approved scope, justification, residual risks, compensating controls, risk owner, approval and expiration/review milestone are recorded in the feature validation index. The previous R001 authenticated-storage feasibility requirement is deferred to R002 G02. No constitutional exception or broader risk acceptance was authorized.

Feature plan, ADR-006, research, data model, quickstart, security matrix, tasks, validation, design re-review and project context were reconciled. The roadmap R002 coordination item records the reassessment before accounts or authenticated activity; T047 carries the dispositions into downstream closeout.

V015 records structural checks: 48 unchecked tasks, 19 requirement mappings, 75 canonical field citations (52 distinct including two marker aliases), exact 253-ID ASVS inventory (116 applicable with planned verification, 135 proposed N/A, 2 approved scoped gaps), 40 historical checklist approvals plus four pending re-review items and 16 specification review markers. Approved FR/SC wording, constitution and proposed profile unchanged. No feasibility test, logging security test, implementation, install, commit or deployment was executed.

G02 remains blocked by concrete host/CI/bootstrap/advisory settings, compensating-control design including persistent journal bounds and manual incident procedure, diagnostic attribution, overall ADR/engineering controls approval, CHK041–CHK044 reviewer confirmation and explicit final G02/IMPLEMENT readiness. Reassess both ASVS gaps at R002 G02; the R001 dispositions do not carry forward. G01 remains passed and G03–G05 not run.

# ADR-004 — Atomic promotion, assessment retention and historical recovery

- Scope: confirmation, cleanup and the restricted reconstruction of earlier completed style promotions.
- Evidence revision: `a4071ab612307f135fc0a26593857686219219bd` on `main`, with uncommitted inception documents.
- Date (UTC): 2026-12-17.
- Evidence: [requirements](../requirements.md#requirements-registry), [domain model](../domain-model.md#data-lifecycle), [threat-model draft](../security/threat-model.md).

## Status, date and decision owner

**Approved** Date: 2026-12-17 Decision owner: Jesse Lesperance. Instructor-confirmed style promotion,
assessment retention exceptions and manual recovery with an explicit evidence gap are
confirmed. The transactional and authorization mechanisms below require review.

## Context and decision drivers

- APP-FR-004, APP-FR-011 and APP-FR-012 require current eligibility and preserved promotions.
- APP-FR-008 excludes drafts from readiness. APP-SEC-003 and APP-SEC-007 require authorized
  confirmation and acknowledgment of removal.
- APP-SEC-006 requires retention of final passed and superseded assessment scores and
  gate decisions, removal of other weekly scores and all video references for the
  completed style-rank level, and omission of removed evidence in subsequent backups.
- APP-FR-015 permits reconstruction of a previously confirmed rank after restoring an
  older backup. Missing criteria evidence is documented. P08 requires atomic operations.

## Options and tradeoffs

| Option | Integrity and security | Delivery and operations | Failure recovery |
|---|---|---|---|
| A. Synchronous database transaction and restricted restore-only reconstruction | Eligibility, retained evidence, rank and cleanup change together | Straightforward single-database implementation; transaction must remain short | Standard rollback on transaction failure; explicit recovery path after restore |
| B. Separate advancement and deferred cleanup job with durable workflow state | Requires intermediate states and consistent authorization throughout | Additional scheduler, retry and reconciliation logic | Supports long-running cleanup but introduces partial-failure scenarios |

## Decision and rationale

Recommend option A. The promotion preview shows the target rank, retained assessment
categories, and evidence scheduled for removal. Bind acknowledgment to the reviewed
operation and validate it again at confirmation.

In one short transaction, the backend should:

1. Authenticate and authorize the instructor for the student's style.
2. Recheck current rules, form eligibility, the finalized qualifying assessment, and the
   acknowledged cleanup scope. Reject and refresh the preview if relevant inputs changed.
3. Record the attained rank, promotion identity, confirming instructor and supporting
   evidence. Preserve the scores and gate decisions of the final passed and superseded
   assessments under their applicable criteria.
4. Remove other weekly scores and all private video references for the completed
   style-rank level. Preserve data for other students, styles and levels and the student's
   practice history.
5. Commit the rank, retained evidence and cleanup together. Derive the exportable promotion
   note from the committed record.

Use consistent write ordering, concurrency protection and uniqueness constraints to
prevent duplicate promotions. Form-level advancement does not trigger this style-rank
assessment cleanup. The scope covers application references, with video ownership and
hosting remaining in YouTube.

Historical reconstruction is a distinct recovery operation following an authorized
restore. Recommend an operator-established restricted recovery context, followed by
confirmation by an authorized instructor for the affected style. Record the source
restored snapshot, known previous promotion date and rank, supporting note or records,
reconstruction actor and time, and missing qualification evidence. Explicitly identify
the recovered promotion. It cannot serve as a passed assessment for future advancement.
Constrain eligible historical reconstruction and close the recovery context when it
is complete. Prevent repeated reconstruction of the same promotion. The exact way the
operator opens and closes the context is an outstanding security-design decision.

## Consequences and residual risks

- Promotion and logical cleanup are atomic. The first release has no ordinary reversal
  workflow after commit.
- Current eligibility and cleanup preview can become stale between review and confirmation.
  Rechecking at commit protects consistency.
- Recovery is privileged and could be abused to fabricate a previously attained rank.
  Review the permitted recovery window and evidence-recording policy.
- An older backup can contain pre-promotion records. Recovery must reconcile the relevant
  completed level with the current retention policy. Physical file sanitization and backup
  replacement belong to ADR-005.

## Rollout, rollback and verification

Define the confirmation and recovery state transitions, permissions and audit evidence
before implementation. Use transaction integration tests that inject a failure after a rank
update or during cleanup. Verify that neither change survives a failed transaction.
Exercise a stale preview, wrong role/style, duplicate confirmation, draft or stale
assessment, cancellation, and the expected final/superseded evidence retention.

Restore a pre-promotion snapshot, recover a known attained rank with unavailable scores,
verify the documented qualification gap, and confirm that the ordinary promotion path
still requires current qualifying evidence. Verify replacement backup retention under ADR-005.
A committed promotion is preserved under future schema migrations and application upgrades.
For failed deployment or storage restoration, follow the approved backup recovery procedure
and distinguish a historical reconstruction from a new qualifying promotion.

## Related and superseded ADRs

- Depends on [ADR-002](002-identity-and-access.md), [ADR-003](003-progression-and-rule-versioning.md)
  and [ADR-005](005-sqlite-persistence-and-backup.md).
- Supports [ADR-001](001-application-topology.md).
- Supersedes none.

## Evidence register

| Option | Constraint fit | Benefits | Costs / risks | Evidence |
|---|---|---|---|---|
| A | Strong for current single-database topology | Explicit atomicity and fewer operational dependencies | Short write transaction and privileged recovery design | APP-SEC-003, APP-SEC-006–007; [SQLite transactions](https://www.sqlite.org/lang_transaction.html) |
| B | Conditional | Deferred batches for large cleanup workload | Intermediate states, retry coordination and new failure modes | Alternative for a workload that has not been demonstrated |

## Validation and remaining work

- Static analysis of domain and retention requirements completed. No transactional or
  restore scenarios have been executed.
- Proposed owners: instructor for confirmation and promotion evidence; maintainer for
  transaction design; operator and security reviewer for the recovery boundary.
- Next action: approve the atomic promotion approach and complete the restricted
  recovery operation design and threat review before affected G02.

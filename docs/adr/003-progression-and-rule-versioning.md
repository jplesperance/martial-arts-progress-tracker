# ADR-003 — Progression calculations and curriculum revisions

- Scope: form competency, style-rank eligibility and evolving progression criteria.
- Evidence revision: `a4071ab612307f135fc0a26593857686219219bd` on `main`, with uncommitted inception documents.
- Date (UTC): 2026-12-17.
- Evidence: [domain model](../domain-model.md#state-transitions), [requirements](../requirements.md#requirements-registry).

## Status, date and decision owner

**Apprvoed** Date: 2026-12-17 Decision owner: Jesse Lesperance, with the instructor responsible for
curriculum semantics. Inception confirms independent form periods, style-rank gates,
immediate application of revised rules and preservation of completed promotions.

## Context and decision drivers

APP-FR-002–004, APP-FR-009–012 and APP-FR-014 require accurate repetition accounting,
independent template instances, current readiness after saving a log, and historical
promotion integrity. The SLT reference requires 15 full reps, three reps per section and
one qualifying focused rep from the allowed categories per section. These values are
example curriculum settings.

The application must handle multiple forms and styles independently. Assessment gates
for style rank must all pass in one finalized weekly assessment. Changes to a gate
require a new assessment. P08 requires transaction consistency and integrity.

## Options and tradeoffs

| Option | Consistency and auditability | Implementation cost | Rule changes |
|---|---|---|---|
| A. Practice records, explicit promotion periods and versioned rule definitions | Counts and historical criteria are reproducible from retained records | Moderate query, rule and state-model complexity | Current rules can be published without altering historical evidence |
| B. Mutable aggregate counters and current rule records | Requires careful counter reconciliation and additional snapshots after edits | Initially simpler reads, higher correction and migration burden | Changes can make earlier eligibility difficult to explain |

## Decision and rationale

Recommend option A. Preserve completed practice events and the planned activities associated
with each session. Record explicit advancement boundaries for each student/form combination.
Use the backend to derive counts for the current period, based on the applicable revision of
the progression criteria. Start with indexed queries and introduce derived projections only
when measurement justifies them.

- Keep full-form, section and refinement counts distinct. Required section totals and
  refinement categories are curriculum configuration.
- When a form advances, begin a new period for that form alone. Its earlier practice
  remains historical. Changes to a style rank alone should preserve other form periods.
- Represent form competency and style-rank progression as separate state machines.
  Recommend an explicit instructor confirmation for a form-level change as well as
  the confirmed instructor approval for style rank. Form-level confirmation remains
  a product decision awaiting approval.
- Preserve immutable revisions of relevant curriculum criteria where needed to explain
  completed promotions and superseded assessments. Publish a revised definition for
  current eligibility immediately. Associate each assessment with the applicable style-rank
  gate revision. A change to that gate set supersedes prior assessment evidence for
  advancement. A new finalized assessment must satisfy all current required gates together.
- Recompute eligibility after accepted practice events, permitted corrections, and
  applicable rule publications. Protect each saved session and advancement from duplicate
  submissions. Expose server-derived projections on the dashboard.

The counting policy still needs approval for backdated logs, corrections around a period
boundary, the timestamp/timezone of a promotion, repeated assessments within a week, and
the mapping of form levels to style rank. Recommend using the performed session time for
period attribution and preserving completed promotion records when historical logs are
corrected. Reconcile material exceptions before progression tasks are implemented.

## Consequences and residual risks

- Progress remains explainable from practice history, rule revisions and attained levels.
- Additional rule records and queries increase schema and test complexity.
- A changed rule or corrected session can alter current readiness. Preserve approval
  boundaries and prevent stale reads from authorizing promotion.
- The second style and full rank/rubric fixtures are pending.

## Rollout, rollback and verification

Define shared progression semantics and data constraints before affected feature planning.
Exercise the SLT example, independent style and form counts, zeroed next-period counts,
template edit isolation, duplicate submission, changed criteria, old versus current gate
revisions, draft assessments and accepted corrections. Show dashboard updates after a
practice save. Verify that completed promotions remain unchanged by later rule updates.
Test the second style using its own rules.

Use versioned, reviewed database migrations when changing rule structure or counting
periods. For migration failure, recover from a verified compatible snapshot under ADR-005.
Use a newly published rule revision for future criteria changes and preserve attained
promotion history. Supersede this ADR if the counting or rule model materially changes.

## Related and superseded ADRs

- Complements [ADR-004](004-promotion-retention-and-recovery.md) on transactional advancement.
- Relies on [ADR-005](005-sqlite-persistence-and-backup.md) for persistence and migration integrity.
- Authentication and domain operations use [ADR-002](002-identity-and-access.md).
- Supersedes none.

## Evidence register

| Option | Constraint fit | Benefits | Costs / risks | Evidence |
|---|---|---|---|---|
| A | Strong | Reproducible history and current readiness | More explicit rule and period modeling | APP-FR-004, APP-FR-012, APP-FR-014 |
| B | Partial without supplemental history | Simple aggregate reads | Drift, reconciliation and stale evidence | Failure scenarios from architecture review; design hypothesis |

## Validation and remaining work

- Static document review completed. No production schema, fixtures or progression checks executed.
- Proposed owners: instructor for curriculum rules; maintainer for period and revision semantics.
- Next action: confirm form-level advancement and edit/backdating policy, then complete two-style
  reference fixtures and progression design for affected G02.

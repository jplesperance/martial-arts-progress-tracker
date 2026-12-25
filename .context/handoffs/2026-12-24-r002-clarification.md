---
task_id: R002-CLARIFY
branch: feature/002-local-accounts-authorization
base_commit: 5c17fcbb753c435015ae419074b9fe6d193bbfc6
status: clarification-complete-g01-pending
updated_at: 2026-12-24
---

# R002 clarification handoff

The maintainer confirmed four decisions on 2026-12-23 local time. The [specification](../../specs/002-local-accounts-authorization/spec.md#clarifications) now records authorized server-local operator commands for account administration, one student and one instructor account per installation after provisioning, a two-hour inactivity limit plus 24-hour absolute session lifetime, and mandatory fresh sign-in following ordinary service restart or replacement.

The clarified acceptance scenarios, functional requirements, entities, measurable outcomes and assumptions reflect these decisions. The fixed role slots include deactivated accounts and the installation rejects additional accounts. Unrelated identities used for authorization verification are isolated synthetic permission facts. Session activity does not extend the absolute lifetime, and background activity alone does not refresh inactivity. The [validation record](../../specs/002-local-accounts-authorization/validation.md) V007 records the current spec digest and 16/16 requirements-quality review.

G01 approval is pending, followed by planning. G02 includes quantitative password/abuse-control policies, secure session design, the affected threats and the R001 ASVS V11.3.3/V16.4.3 reassessments. The R001 hosted CI kernel patch follow-up remains due 2027-01-22 19:52 UTC or earlier under its recorded conditions. The feature branch has no application code changes and the specification remains Draft.

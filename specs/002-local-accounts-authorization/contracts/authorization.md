# Trusted authorization contract — R002

**Status:** Proposed G02 design. FR-008/009/010/014 and SC-004. [Data model](../data-model.md) defines the canonical `Principal`, `PermissionRequest`, `ResourceFacts` and `PermissionDecision` fields. [ADR-002](../../../docs/adr/002-identity-and-access.md) governs role and style-scope semantics.

## Trust and decision boundaries

The backend obtains principal from a valid in-memory session and the current authenticated account manifest, including active flag and matching revision. Invalid, missing, expired or revoked session is denied before any protected access. The requested action is selected by the server operation, never interpreted as a privilege from request fields. Resource facts are trusted current values resolved by the responsible backend component for the exact target. Unknown, malformed or missing facts deny where required. The evaluator uses an explicit allow rule. All other combinations are denied.

Apply authorization before exposing records, metadata, counts or summaries and in the same transaction as protected writes. Later object/list/filter, export and domain contract implementations must apply predicate scoping before data retrieval and recheck on mutation. Use a permission decision only for the exact transaction and verified principal/resource context. Backend and local operator privilege contexts remain distinct; app roles cannot grant themselves operator access.

## Initial allowed actions and reusable policy

| Action / capability | Required role and trusted relationship | Denial conditions | Owning feature / test scope |
| --- | --- | --- | --- |
| `session.view`, `session.activity`, `session.logout` | Active current student or instructor session; scope current session | Invalid/stale identity, missing CSRF on unsafe actions | R002 actual endpoints |
| `account.change_own_password` | Current active account, valid session/CSRF, current credential and new policy | Another account, supplied account/role, invalid/stale proof | R002 actual endpoint |
| Account provision, operator reset, enable/disable, reconciliation | Authorized server-local operator boundary | Every browser/application role, cross-origin/direct admin request | R002 local CLI only |
| `curriculum.manage` | Instructor and applicable style assignment | Student, missing/false/unrelated style assignment | Future R003/R004; R002 synthetic predicate |
| `practice.record.read_own`, `practice.record.write_own` | Student and trusted owner ID equals current account ID, relevant scope established | Unrelated owner or unknown role/scope | Future R005/R006; R002 synthetic predicate |
| `assessment.recording_grade.read` | Recorded student ID matches current student, or instructor with applicable style assignment | Other student, unrelated instructor, missing role/scope fact | Future R008; R002 synthetic predicate |
| `assessment.grade.submit` | Instructor with applicable style assignment | Student, unrelated instructor, missing reliable membership | Future R008; R002 synthetic predicate |
| `promotion.confirm` | Active current instructor with trusted assignment to the target style | Student, unrelated instructor, invalid principal or missing/untrusted style assignment | R002 synthetic authorization predicate. R009 must also verify business eligibility before confirming an actual promotion. |
| Any unknown/unlisted action | No allow rule | Always denied | R002 regression and later explicit policy extension |

R002 implements the reusable decisions for the above scoped facts, with no production style, membership, curriculum, grading, practice, export or promotion resource operation. Broader instructor practice-history access remains an explicit later feature decision under ADR-002. R003 defines authoritative style assignment and resource identity; never accept an applicant-supplied membership flag. For current R002 contract no protected resource identifier is accepted in browser auth operations.

## Verification matrix

For each action test allowed case(s), both roles and unrelated synthetic identity/style, missing/invalid facts, role/owner spoof, absent/expired/revoked session and deactivated account, and ensure negative outcomes return no protected data or mutation. Test access on actual deployed auth routes and direct backend attempts via approved isolated client; use local isolated synthetic policy evaluation for future actions only. Includes fixed two-account store and no test-only production access path. Record exact test cases against FR-008/009/010/014 and SC-004.

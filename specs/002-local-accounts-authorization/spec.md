# Feature Specification: R002 — Local accounts and authorization foundation

**Feature Branch**: `feature/002-local-accounts-authorization`

**Created**: 2026-12-23

**Status**: Approved

**Input**: User description: "R002" referring to the approved feature in the
[Application Feature Roadmap](../../docs/roadmap.md#r002--local-accounts-and-authorization-foundation).

**Roadmap and application requirements**: R002. This feature delivers separate local
accounts (APP-FR-005, APP-SEC-004), the reusable authorization boundary needed by
APP-SEC-001–003, and local authentication during internet outages (APP-NFR-002).
See the [application requirements registry](../../docs/requirements.md#requirements-registry).
Style memberships and curricula are assigned to R003. Grading, recording visibility,
promotion, exports and recovery workflows retain their respective roadmap scope.

**Scope**: Establish two separately authenticated role contexts for the practitioner,
operator-controlled account administration, a secure credential and session lifecycle,
and a deny-by-default authorization boundary for current and later protected operations.
Retain the approved R001 local deployment and protected storage profile.

## Clarifications

### Session 2026-12-23

- Q: How should you administer local accounts, including provisioning, password resets, disabling, and reactivation? → A: Server-local operator commands.
- Q: Should the operator be able to provision additional student and instructor accounts beyond your initial two accounts? → A: Restrict the installation to exactly two accounts, one student and one instructor.
- Q: How long should a signed-in session stay valid when you are inactive, and what should its maximum lifetime be? → A: 2 hours of inactivity and a 24-hour maximum session lifetime.
- Q: Should an unexpired session remain signed in across an ordinary application restart or container replacement? → A: Require fresh sign-in after restart or container replacement.

## User Scenarios & Testing *(mandatory)*

All three stories are required for R002 acceptance. They use the integrated R001
foundation and may be verified using controlled synthetic identities and permissions.

### User Story 1 - Provision and sign in to distinct local accounts (Priority: P1)

As the authorized home-server operator, I want to provision a student account and a
separate instructor account, so the practitioner can sign in with the appropriate
responsibilities on a computer connected to the trusted home network. As the
practitioner, I want those sign-ins to work during an internet outage.

**Why this priority**: Separate local identities are the prerequisite for all later
student and instructor workflows.

**Independent Test**: On an initialized, isolated foundation instance, provision both
roles through the authorized server-local operator commands, disconnect external internet access
while retaining the trusted local network, and sign in to each account independently.
Verify each account's displayed identity and role. Attempt an invalid sign-in and an
unauthorized provisioning attempt.

**Acceptance Scenarios**:

1. **Given** an initialized instance without accounts, **When** the operator uses the server-local commands to provision distinct student and instructor usernames and credentials, **Then** each account can sign in locally and see the correct account and role.
2. **Given** the trusted LAN remains reachable and internet access is unavailable, **When** the practitioner opens a fresh browser session and signs in as each account, **Then** both sign-ins succeed and each establishes its own role context.
3. **Given** an unknown username, an incorrect password, or a disabled account, **When** a sign-in is attempted, **Then** the attempt is denied and no authenticated session is established, with a generic response that does not reveal whether the account exists or is disabled.
4. **Given** an ordinary student or instructor account, **When** its holder attempts to create an account or assign a role through a normal application workflow or direct request, **Then** the request is denied and accounts and roles are unchanged.
5. **Given** an existing account, **When** the operator attempts to provision a duplicate username, an unsupported role, a second account for an already occupied role slot, or a third account, **Then** the operation is rejected without creating or modifying any account. A deactivated account still occupies its role slot.

---

### User Story 2 - Manage credentials and end authenticated sessions (Priority: P2)

As the practitioner, I want to change my own password and sign out, so that someone
using my former credentials or a previous authenticated session cannot continue to
access protected application capabilities. As the operator, I want controlled recovery
and account deactivation when the practitioner loses a password or an account must be
blocked, including while the internet is unavailable.

**Why this priority**: Account security must remain enforceable beyond initial sign-in,
including on shared home-network computers and during recovery.

**Independent Test**: Establish two sessions for a synthetic account on independent
browser contexts. Exercise logout, password change, operator password reset,
deactivation, session expiry and restart invalidation using controlled test time or the configured limits.
Attempt to reuse each affected previous session and old password. Confirm unrelated
account sessions retain their independently authorized access.

**Acceptance Scenarios**:

1. **Given** two active sessions for the same account, **When** the practitioner signs out of one, **Then** that session immediately loses protected access and the other remains subject to its own validity and expiry rules.
2. **Given** an active session that reaches two hours of inactivity or 24 hours since sign-in, **When** the next protected operation is requested, **Then** access is denied and fresh sign-in is required.
3. **Given** the practitioner is signed in, **When** they verify their current password and successfully change their own password, **Then** the old password and all sessions established before the change become invalid, and the practitioner can sign in with the new password.
4. **Given** an authorized operator and an account whose password is lost, **When** the operator resets that account's password using the server-local command, **Then** the old password and all previous sessions for that account become invalid. The new credential enables local sign-in and the account's identity and role are preserved.
5. **Given** an active account with one or more sessions, **When** the authorized operator deactivates it using the server-local command, **Then** existing sessions and subsequent login attempts are denied. Reactivation is an explicit operator action and requires a fresh sign-in.
6. **Given** a session was established before the restart, including a session that was still valid, **When** the service restarts or replaces its running package, **Then** the prior session cannot regain protected access. The account can sign in again using its current valid credentials where the account remains active.

---

### User Story 3 - Enforce the trusted role and style authorization boundary (Priority: P3)

As a student, I want access to the capabilities and personal records that my role is
entitled to use. As an instructor, I want authorized instructor capabilities to be
limited to the applicable styles, so the same practitioner's two accounts cannot
accidentally acquire each other's permissions and later workflows can enforce style
and ownership restrictions consistently.

**Why this priority**: Separate identities are useful only when protected operations
correctly enforce identity, current role and applicable resource scope. This foundation
is required for R003 and all later protected data and operations.

**Independent Test**: Use controlled synthetic identity and permission facts, including an unrelated
student and an instructor without the applicable style assignment. Exercise the shared
permission boundary against controlled representative role-, owner- and style-scoped
requests. Attempt direct requests, altered role or ownership inputs, sign-in context
switches and cross-origin state-changing requests. Record the allow/deny outcome and
verify denied requests cause no unauthorized disclosure or state change. Synthetic
membership, resource and unrelated identity facts are used for isolated permission-boundary
verification only. Ordinary installations enforce the two-account limit, and production
style membership administration is introduced in R003.

**Acceptance Scenarios**:

1. **Given** a valid student session, **When** the student attempts an instructor-only protected operation, **Then** the trusted authorization boundary denies it even if the student supplies an instructor role or hides or bypasses the ordinary user controls.
2. **Given** an active instructor session and trusted evidence of the instructor's applicable style assignment, **When** the same protected permission is evaluated for an assigned and an unrelated style, **Then** access is allowed only for the assigned style when all other required conditions are satisfied.
3. **Given** a protected personal record or a recording/grade permission requiring ownership or an applicable instructor assignment, **When** the shared permission boundary evaluates the recorded student, another student, an authorized instructor and an unrelated instructor, **Then** the recorded student and authorized instructor receive only the applicable permissions, and unrelated identities are denied.
4. **Given** an unauthenticated request, an expired or revoked session, or absent or untrusted role, ownership or membership evidence, **When** a protected permission is evaluated, **Then** access is denied and protected data and state remain unchanged.
5. **Given** a signed-in practitioner and an unrelated browser origin, **When** an attempted state-changing request lacks the required request authenticity evidence, **Then** no protected operation is performed.
6. **Given** the practitioner signs in as the other account after ending the first session, **When** protected capabilities are requested, **Then** permissions are derived from the current account only and prior account data or privileges are unavailable.

### Edge Cases

- Account provisioning failure, duplicate username, unsupported role, occupied role slot, attempt to add a third account, missing credentials, or disabled account.
- Repeated invalid sign-ins and excessive attempts across usernames or browser contexts, including recovery after the configured abuse limit.
- Concurrent sessions, multiple local computers, stale browser content after logout, session expiry during a new request, and simultaneous session revocation and credential change.
- A password change or operator reset that fails partway must preserve a consistent account and credential state.
- Invalid or unavailable authorization information, unsupported action, nonexistent or unrelated resource, forged role/ownership fields, and unauthorized direct list or object access.
- The network is reachable locally but internet is unavailable. A restart, unavailable protected storage, or failed storage operation must preserve safe access behavior and the existing foundation recovery controls.
- A restored or reconciled account state may contain obsolete credentials or privileges. Session invalidation and access revalidation must be available to the later authorized restore workflow.
- Logging must handle invalid sign-in, denied access, password changes and session revocation without revealing identifying secrets, passwords, session values or private record contents.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The authorized server operator MUST be able to explicitly provision and maintain distinct local student and instructor accounts with unique usernames and one defined account role each using server-local operator commands. Each installation MUST allow at most one student account and one instructor account, with exactly two accounts after provisioning is complete. Deactivation preserves the account and its role slot. Provisioning another account for an occupied role slot MUST be denied. Each account retains its role assigned at provisioning. Account provisioning, role assignment, operator password reset and account activation/deactivation MUST be restricted to the authorized server-local operator access context. Account administration is unavailable through browser and normal application interfaces. An invalid, duplicate, or additional-account provisioning request MUST leave existing accounts unchanged. (APP-FR-005, APP-SEC-004)
- **FR-002**: The practitioner MUST be able to sign in independently with each account's own local username and password over the approved protected trusted-LAN connection, including from different reachable computers and with external internet unavailable. A successful sign-in MUST establish the identity and role for that session. Invalid credentials, unknown usernames and inactive accounts MUST be denied without disclosing account existence or status. (APP-FR-005, APP-SEC-004, APP-NFR-002)
- **FR-003**: The application MUST protect passwords and session credentials throughout provisioning, storage, transmission and use. Stored password verification material MUST resist recovery of the original password and unauthorized modification. Raw passwords, reusable credential values and session secrets MUST be excluded from user-visible data responses, diagnostics, exported records, repository content and distributed artifacts. Document and verify an approved password acceptance policy before implementation. (APP-SEC-004, P02)
- **FR-004**: The application MUST enforce the documented sign-in abuse limits for repeated invalid attempts and allow legitimate sign-in to resume under the approved recovery policy. Login errors MUST remain generic at the user boundary. The applicable threshold, timing and recovery behavior MUST be specified and tested in the approved design before implementation. (APP-SEC-004, TH-002, P02)
- **FR-005**: A successful sign-in MUST create a protected, separately identifiable session bound to the authenticated account. The application MUST enforce a session inactivity limit of two hours and an absolute maximum lifetime of 24 hours from successful sign-in. Background activity alone MUST NOT extend the inactivity limit. The absolute lifetime MUST apply irrespective of later user activity. At or after expiry, or whenever a session is absent, invalid or revoked, the trusted boundary MUST deny protected operations and require a valid new session. Separate browser sessions MUST be evaluated independently. (APP-SEC-004, TH-003)
- **FR-006**: The practitioner MUST be able to sign out of the current session. Logout MUST invalidate that session immediately and deny subsequent protected requests made with its previous credential, including from another request or browser context. Logout of one session leaves other valid sessions subject to their own validity and applicable account controls. (APP-SEC-004, TH-003)
- **FR-007**: The authenticated account holder MUST be able to change their own password after verifying the current password. The authorized server operator MUST be able to perform recovery/reset and activate or deactivate accounts through server-local commands without internet access. On a successful password change, reset or deactivation, the affected account's existing sessions MUST become invalid before another protected operation can succeed. Unchanged accounts MUST retain their independent credentials and valid sessions. Failed credential or account-management operations MUST leave a consistent account state. (APP-FR-005, APP-SEC-004, TH-002/003/013)
- **FR-008**: The application MUST enforce authentication and permissions at the trusted server boundary for every protected operation, including direct requests. Role and identity MUST derive from verified current account state. The student role MUST be denied instructor-only permissions and both normal roles MUST be denied operator-only administration. Unknown or unsupported roles, actions or missing authorization evidence MUST be denied by default. Client-supplied identity, role, authority or owner information MUST NOT grant privileges. (APP-SEC-001–004, TH-004/005)
- **FR-009**: The reusable permission boundary MUST support checks for applicable style assignment, resource ownership, recorded-student identity and action. Instructor permissions requiring a style MUST require trusted applicable membership evidence. Personal-record access MUST require the applicable trusted owner or recorded-student relationship. Recording/grade access permissions MUST support the recorded student and applicable style's instructors. Grading and promotion confirmation permissions MUST require the applicable instructor role and style. Missing, unrelated or untrusted scope evidence MUST deny access, including object selection and list/filter access. Confirm these outcomes with synthetic permission inputs in R002. The actual style membership, grading, promotion and recording operations retain their roadmap owners. (APP-SEC-001–003, TH-004/005)
- **FR-010**: The application MUST protect state-changing browser requests against unauthorized cross-origin actions and require valid request authenticity and account permissions. Invalid or missing request authenticity evidence MUST result in denial without protected data disclosure or state change. Protected responses and cached or previous-session views MUST NOT give subsequent unauthorized users access to protected data. (APP-SEC-004, TH-006, P02)
- **FR-011**: Account identities, current roles, account status and protected credential verification information MUST persist through routine application replacement while the authorized durable storage is retained. Storage changes MUST preserve the R001 initialization, migration, recovery and safe failure behavior. Every session established before an application restart or replacement MUST become invalid, including sessions that were previously unexpired. Session access MUST require fresh sign-in after the application resumes. The account/session boundary MUST provide a defined invalidation and access-revalidation mechanism for later authorized recovery of older stored state. The actual external backup and restore workflow remains R011. (APP-SEC-004, APP-NFR-005, TH-013, P08)
- **FR-012**: The authorized operator MUST be able to review protected, sanitized security events that identify account provisioning, account/credential change, successful and failed sign-in, material access denial and session revocation. Required events MUST record the applicable actor or safe identity reference, event time, action and outcome without credential material, session secrets or private record contents. Unauthorized users MUST be denied security-event access. The retention, abuse limits, detection, escalation and access controls MUST be approved during G02 and verified before implementation completion. (TH-025, P02/P09)
- **FR-013**: R002 MUST preserve R001's trusted-LAN IPv4/IPv6 access, protected transport, offline-ready service, authorized protected storage, and limited public readiness/sign-in information. Before R002 G02 approval, the maintainer MUST reassess the R001-only ASVS V11.3.3 authenticated-storage and V16.4.3 incident-review/log-separation dispositions, approve controls applicable to account data and authenticated activity, and explicitly authorize any remaining permitted risk. Prior scoped R001 dispositions alone cannot authorize these new data and trust boundaries. (APP-NFR-002, P02/P08/P09, TH-018/025)
- **FR-014**: The feature MUST document and verify the account lifecycle, session behavior and reusable permission boundaries for current and later protected operations, including expected access scope, inputs, outputs and safe failure behavior. Feature tests MUST exercise success, invalid credentials, session revocation/expiry, privilege escalation, untrusted origins, synthetic unrelated identities/styles, failed operations and local operation during internet outage. Test-only identities, records and verification operations MUST be isolated from ordinary installation behavior. (APP-FR-005, APP-SEC-001–004, P02/P04/P06)

### Key Entities *(include if feature involves data)*

- **Local account**: Stable identity, unique username, one role (student or instructor), active status and protected credential verification information. Only one account per role may exist in an installation. Deactivation retains the role slot and stable identity. Password changes and resets preserve identity. Operator-only lifecycle controls protect account state.
- **Authenticated session**: Identity of the authenticated account, validity and lifecycle state, creation and relevant activity/expiry times, and revocation status. Each session has its own validity and follows current account status and credential lifecycle.
- **Permission decision**: Requested protected action, verified account identity and role, relevant trusted ownership or applicable style evidence, and allow/deny outcome. Ownership and style facts are supplied by their owning feature when those resources exist. R002 verifies the behavior with synthetic facts.
- **Security event**: Sanitized record of a relevant identity, access or account/session lifecycle event, including event identity, time, actor or safe identity reference, action and outcome, available only to the authorized operator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the approved home-network test profile with external internet access unavailable, the operator provisions exactly two distinct role accounts (one student, one instructor) and both accounts sign in successfully from a reachable computer. The correct account and role are visible in 2 of 2 verified sign-ins, and each subsequent permitted test operation uses the correct current identity. (FR-001, FR-002, FR-008, FR-013)
- **SC-002**: Across the specified negative account and sign-in cases (unknown username, wrong password, disabled account, duplicate provisioning, unsupported role, occupied role slot, attempt to add a third account, and normal-user administrative attempt), 100% are denied, and no unauthorized session or account-state change occurs. Repeated invalid attempts reach the approved abuse-control boundary, and legitimate sign-in resumes under the approved policy. (FR-001–004, FR-007, FR-012)
- **SC-003**: In the controlled lifecycle test, all logged-out, expired, reset, password-changed and deactivated-account sessions are denied on the first subsequent protected request. Verify the two-hour inactivity and 24-hour absolute expiry boundaries, including background-only activity and continued user activity respectively. Old passwords fail after successful change/reset, valid new passwords succeed offline, and unaffected account sessions remain valid. All previously established sessions, including those unexpired before restart, are denied after restart and routine replacement until fresh sign-in. (FR-003, FR-005–007, FR-011)
- **SC-004**: Every case in the approved synthetic access matrix returns the expected allow/deny outcome, covering student, instructor, unrelated student/instructor, missing authorization evidence, forged role/ownership fields, invalid sessions, protected direct requests and unauthorized cross-origin changes. All denied cases leave protected state unchanged and disclose no protected record information. (FR-008–010, FR-014)
- **SC-005**: On the authorized reference instance, routine replacement preserves both local accounts and their current role and credential state. Both accounts must sign in again following service restart or replacement and can do so with internet unavailable. Previously established sessions cannot regain access. A simulated recovery transition invalidates previously established sessions, and required safety checks prevent restoration from silently reinstating obsolete access. (FR-002, FR-011, FR-013)
- **SC-006**: For the approved security-event scenarios, the operator retrieves all required events for account administration, sign-in failures/successes, material authorization denial and session revocation. Unauthorized event-access attempts are denied. The inspected events contain zero raw passwords, reusable session credentials or private record payloads. Applicable R002 storage and incident-review controls are documented and verified under approved G02 decisions. (FR-003, FR-012–014)

## Assumptions

- The installation serves one practitioner with exactly one student and one instructor account once provisioning is complete. The authorized operator controls account administration. Additional ordinary accounts are outside R002 scope. Isolated synthetic permission fixtures may model unrelated identities for verification without creating additional installed accounts.
- The existing R001 reference profile, IPv4/IPv6 network trust, protected transport, approved local browser and offline operation remain the basis for R002 acceptance. R002 does not change the existing five-second ready-shell requirement.
- Account provisioning, activation/deactivation and operator password reset use authorized server-local operator commands. A privileged browser administration interface is outside R002 scope. An account holder may change their own password after current-password verification. Self-registration, email-based password reset, internet identity providers, multi-factor authentication, Android and public deployment are outside this feature's approved scope.
- Sign-out terminates the current session, while password change, operator reset and account deactivation terminate all earlier sessions for the affected account. Credentials and account identities remain independent across student and instructor accounts. The session policy expires after two hours of inactivity or 24 hours since sign-in, whichever occurs first. Application restart or container replacement invalidates all pre-existing sessions and requires fresh sign-in. User-initiated authenticated activity can refresh inactivity but does not extend the absolute maximum. Password policy, abuse-control parameters and security-event retention/detection controls are approved during R002 design and exercised at their boundaries.
- Account administration and synthetic authorization cases are the only new account/permission operations in this foundation scope. Style and membership persistence, student practice data, actual grading and promotion, private video access, exports, and external backup/restore have their approved later feature owners. R002 provides the reusable authorization and recovery interfaces those features require.
- R001's prior ASVS V11.3.3 and V16.4.3 scoped dispositions expire for this new sensitive-data scope at R002 G02. The final R001 acceptance and temporary hosted CI risk dispositions are recorded in the [R001 closeout validation](https://github.com/jplesperance/martial-arts-progress-tracker/commit/b38d80e087e2958294ec02a71a27f588a231a3aa) and must be reviewed at their applicable follow-up conditions. No authorization is inferred for a new risk exception in R002.
- R002 planning will define the concrete data model, shared permission contract, migration boundaries, password/session protection, verification controls and applicable engineering profile under G02. OQ-03 and applicable TM-D01/02/07 decisions, plus the inherited authenticated-storage review, must be resolved before implementation. The approved scope includes TH-001–006, TH-013, TH-024, TH-025 and TH-027. The R001 public readiness information remains limited in scope. Protected R002 operations require authenticated server-side authorization. The project maintainer approves the specification at G01 before planning.

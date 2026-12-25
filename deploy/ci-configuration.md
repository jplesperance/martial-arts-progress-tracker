# R001 GitHub Actions candidate verification

The workflows in `.github/workflows/ci.yml` and `.github/workflows/release.yml`
use the public-repository encrypted evidence and maintainer-review mechanism approved in ADR-017. ADR-018 governs the ordering of review publication, immutable binding and approval. Actual corrective G04 and integration evidence appears in the [R001 validation record](../specs/001-secure-application-foundation/validation.md#r001-g04-and-integration-evidence).

## Required repository configuration

On the authorized repository, protect the intended integration branch with required `python-quality`, `python-tests`, `frontend-quality`,
`security-static`, `dependency-audit`, `feature-verification` and
`integration-readiness` results for the exact merge candidate. Retain independent candidate-specific code/security/contract/migration/dependency review and the protected maintainer environment approval (ADR-017). Require pull requests and prevent bypass of required checks. The pull-request workflow uses the event's immutable `github.sha`. The approved strict up-to-date PR policy requires the protected exact-candidate review before approval. Merge-group evidence release requires its own reviewed trusted queue policy. The
separate manually dispatched release workflow calls the verification jobs afresh
with G05 and requires `release-verification` success.

Use encrypted artifact transport and preserve raw evidence on the authorized isolated guest.
Restrict the `r001-isolated-review` and `r001-release-review` environments to
maintainer-approved review, candidate sources and approved branches. The `review-binding` job waits for the exact gate/run/attempt evidence ref after all five prerequisite jobs succeed. It resolves the single ciphertext file and passes the immutable commit and SHA-256 as job outputs to protected `feature-verification`. Both are bound before the environment can request approval. Supply the dedicated `R001_EVIDENCE_PRIVATE_KEY` only as a protected environment secret. Do not provide deployment secrets to pull request jobs.
The release caller explicitly forwards the named `R001_EVIDENCE_PRIVATE_KEY` secret to the reusable verification workflow, which declares that binding required. The protected release job resolves the environment-specific secret after maintainer approval. An absent private key fails before OpenPGP import. Keep the key out of repository-level secrets and other jobs.
Both workflows default to contents read access. Only evidence download requires
read access to Actions. Review the actual repository protection, evidence access
and environment settings before any readiness decision.

## Frozen evidence lookup

Use the actual repository's Actions run identified by source SHA, gate, immutable
run ID and attempt. The `dependency-audit` job uploads
`r001-candidate-<source-sha>-<run-id>-<attempt>` containing only `r001-candidate.tar.gpg`, sealed to the tracked dedicated public key. After protected decryption this contains `r001-build/candidate.json`,
the stage and base image identities, unique per-build stage tags, lock and source hashes, app/proxy image
archives, BuildKit metadata and graph inventories. The proxy archive comes from the derived `proxy` stage. The signed Alpine patch locks in `deploy/alpine-patches/` are included in the source hashes. ADR-012 locks the Caddy module graph in `deploy/caddy/`, verifies identical builder and runtime binary hashes, audits the complete Go module graph (`scan-go-modules`), and retains the Alpine base, proxy-build and proxy image scan/SBOM reports. ADR-010 separates the actual musl frontend builder inventory from the authoring/CI glibc inventory. Both must match their compatible entries in the same pnpm lock. The dependency audit independently verifies registry signatures for the actual builder image (`pnpm-target-signatures`) and host install (`pnpm-signatures`), and verifies the full locked advisory graph with `pnpm-audit`. ADR-013 builds static uv from pinned Rust components and the complete Cargo lock; the retained uv-build image and `scan-uv-modules` are required. ADR-014 additionally audits the full pnpm vendor Rust lock (`scan-pnpm-modules`) and actual physical platform inventories. ADR-016 verifies the exact source-built Gitleaks/Trivy hashes, full Go source graphs (`scan-gitleaks-modules`, `scan-trivy-modules`), and individual linked executables through Trivy rootfs (`scan-scanner-binaries`). Named local image contexts bind dependent stages to the exact retained tool/stage image within each independent candidate preparation. It also contains
`r001-audit/audit-index.json` and its command reports. Use the exact artifact's
provider-issued identity, digest and recorded source SHA when referencing it in
review, retaining the restricted evidence for the required review period. Review
security scanner reports before making evidence available. Raw secrets must never
enter tracked files or review artifacts.

For packaged acceptance in the approved isolated environment, obtain the exact
app/proxy archives from the restricted candidate artifact, verify their hashes
and loaded image IDs, and exercise the applicable quickstart scenarios. Independent reviewers supply the exact `review-index.json` and referenced reports in the restricted isolated guest review directory. Seal that directory with `deploy/evidence/transport.sh seal` and publish only the resulting `review.tar.gpg` as a single regular file in the evidence ref `refs/heads/r001-evidence/<lowercase-gate>-<run-id>-<attempt>`. The reviewer binds the evidence index to the exact SHA-256 of `candidate.json`, source revision, gate, and original gate run ID/attempt. The unprivileged binding job waits up to 90 minutes for this exact ref, verifies its one nonempty ciphertext file, calculates its hash and passes the immutable commit and digest as job outputs. Once binding succeeds, the maintainer verifies that the binding job output commit and SHA-256 equal the exact sealed independently reviewed artifact, then approves the protected environment. The protected job fetches the pinned commit, rechecks the ciphertext SHA-256, decrypts and verifies the exact review index and candidate. A missing, tampered, stale or mismatched review fails the gate. All seven prerequisite job outcomes, including review binding, must succeed for the always-running aggregate. The seven established protected branch status names remain required.

The index uses `gate`, `revision`, `candidate`, `gate_run_id`, `gate_run_attempt`
and a `results` map. Required keys are `isolated-host`, `firefox`,
`protected-storage`, `operator-recovery`, `journal`, `vendor-tool-advisories`,
`provenance-review`, `contract-review`, `security-review`, and `dependency-review`.
Each entry records `candidate`, `scope`, actual `command`, `tool_version`,
`exit_status`, `outcome`, `reviewer`, report basename and `sha256`, and `findings`.
Record the exact environment, candidate images and graph/tool identities and
all actual applicable scope in the referenced reports. The vendor advisory review
also records successful current live source retrieval (`live`, `source`,
`retrieved_at` and source update/expiry metadata where available). A reviewed
finding disposition includes individual finding ID and severity, discovery date,
candidate, owner/reviewer/approver, explicit approval evidence digest, dated
compensating controls, justification, remediation plan/due date and expiry. The verifier refuses missing or expired dispositions and unsuccessful audit executions. A complete scanner run with reported vulnerabilities is recorded as `REVIEW_REQUIRED`, retaining its actual exit status and exact finding identities. Audit collection can finish successfully in that state; the aggregate readiness check remains blocked until the protected review artifact contains exactly the required individual dispositions. SBOM validation remains independently recorded.

The review index includes `audit_dispositions`, keyed by the outstanding scanner scope, with one entry per recorded finding ID. Each entry includes the candidate, scope, scanner report SHA-256, reviewer, review UTC date, justification, classification (`not_applicable` with reviewed evidence, or `risk_accepted` with explicitly approved controls), and an evidence report basename and SHA-256. Accepted-risk entries also include the severity (reviewed classification evidence if initially unknown), original discovery date, and the explicit dated disposition fields above. Findings, scan exit status, report hash and candidate identity must never be rewritten to manufacture a pass. Secret findings, end-of-support images, incomplete scans, stale data and failed scanner execution continue to block automatically.

The required host/Firefox evidence must cover the exact current artifacts and
all required scenarios. The automated coverage job exercises locally available
Python tests and frontend coverage, while the separate reviewed artifact is
required for the actual environment-dependent suites. A successful job or report
alone cannot authorize integration or release. The stable locator is this
run/attempt and artifact naming scheme until the actual repository and run exist.

The static check records raw Bandit findings and actual exit status, validates complete scan inventory and exact previously reviewed finding identities plus source/control hashes, then seals the raw report as `r001-static-<source-sha>-<run-id>-<attempt>`. New, altered, missing or skipped findings fail. Candidate archives are uploaded only after successful audit collection. Static reports, including reports from failed static checks, are retained as encrypted artifacts when sealing succeeds. Only ciphertext is public. Review raw evidence in the isolated guest.

The G04 hosted Ubuntu Noble job provisions Docker Engine/CLI 29.10.2, containerd 2.4.3, Buildx 0.39.1 and Compose 5.8.1 from the independently signature-verified publisher package index and exact hashes in `deploy/ci-docker.sha256`. The disposable hosted runner stops the old Docker service and socket before installation, restarts containerd before Docker, and records a failure with one bounded daemon-start retry. Exact installed package and daemon versions remain required; persistent failure blocks the job. Prune only the disposable hosted job bootstrap builder cache after extracting exact verified uv. Record GnuPG and host tool versions and actual capacity. The new security-critical `scripts/check_bandit.py` coverage floor is 90%. Public evidence transport accepts only unique regular-file/directory archive entries with relative non-traversing paths. Failed static reports, when present, are retained only as sealed ciphertext and retain the actual failed job outcome. The secret-bearing verification job requires a same-repository PR or approved release dispatch. Merge-group evidence release awaits a reviewed trusted queue policy; this personal repository uses strict up-to-date PR checks.


## R002 candidate scope

The active CI contract is the full R002 OpenAPI at
`specs/002-local-accounts-authorization/contracts/openapi.yaml`. Local contract
tests separately compare the preserved R001 status operation. Candidate
verification requires the pinned installed password lookup digest and
candidate-bound `auth-lifecycle`, `authorization-policy`, `account-storage`,
and `security-events` reviews in addition to the established scope. Both CI and
the release workflow use the same exact candidate and protected aggregate
verification. R001 gate records remain historical evidence for R001.

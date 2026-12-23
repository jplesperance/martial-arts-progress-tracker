# ADR-018 — Bind exact R001 review evidence before protected approval

- Status: Accepted, 2026-12-23 UTC, by the maintainer for the corrective CI workflow.
- Scope: approval ordering and immutable review locator binding under ADR-017.

## Context

G04 and G05 evaluations repeatedly entered the protected environment before independent isolated review and ciphertext publication finished. GitHub captures environment variables when the job starts. The early approvals in runs 51223772442 and 51252619255 allowed the protected job to start with empty review locators, so it failed before decryption despite completed isolated technical checks. Corrective G04 succeeded when the two locators were installed before the approval. The maintainer explicitly approved a workflow correction that prevents premature approval.

## Decision

After all five initial CI jobs succeed, a read-only `review-binding` job waits for the exact current gate, run ID and attempt evidence ref. The isolated operator publishes the independently reviewed sealed archive as the sole regular file, `review.tar.gpg`, in `refs/heads/r001-evidence/<lowercase-gate>-<run-id>-<attempt>`. The binding job accepts only that exact ref, verifies its immutable commit and nonempty single-file tree, calculates the ciphertext SHA-256 and passes both values as job outputs.

The protected environment job depends on successful review binding. This dependency prevents GitHub from requesting its approval before the exact ciphertext exists. The environment secret remains confined to the protected decode step. That job fetches the pinned review commit, rechecks its ciphertext digest, decrypts the candidate and review, and invokes the existing exact gate/run/attempt, source, candidate, freshness, disposition and independent-review verification. Before approving through the existing protected environment, the maintainer verifies that the binding job's commit and hash equal those of the sealed independently reviewed artifact. The aggregate requires all seven prerequisite jobs, including review binding. The seven established protected branch checks remain enforced. Evidence refs do not execute code in CI.

## Alternatives and consequences

Retaining environment variables with manual sequencing has repeatedly failed. A separate polling job allows candidate artifacts to become available immediately and uses the existing authenticated GitHub repository as the evidence locator. Job outputs remove live mutable environment variables from the decision path and bind each attempt independently. The polling job has a 90-minute limit and a 95-minute job timeout. An unavailable or malformed exact review results in failure and a new attempt, without accessing the private key. This consumes hosted runner time while isolated review is in progress. An alternative external approval service or GitHub App would add infrastructure and trust boundaries inappropriate for this personal repository.

The evidence ref publisher remains the authorized isolated operator. An incorrect ref, ciphertext differing from the bound digest, unexpected tree, missing review, stale advisory data or wrong matching identity fails the applicable binding or protected aggregate. An authorized repository writer can publish a ref; a well-formed substituted artifact before binding requires detection through the maintainer's comparison against the independent review. The maintainer approval, dedicated key, exact decrypted candidate verification and independent reports remain required. The existing scoped host and parser dispositions remain applicable only when reverified. The new public job reads only Git objects containing ciphertext and does not have protected secrets.

## Verification

Trace to FR-010–013, SC-004–006, P02/P03/P07/P14, PY-07/PY-12, TH-023 and T045–T048. Verify exact matching gate/attempt, rejection of an old-attempt-only or malformed ref, immutable digest binding and the dependency between successful binding and protected approval. Confirm actual G04 and G05 hosted workflow ordering, ciphertext availability, independent reviews, protected aggregate and maintainer decision on each current candidate. A failed or unavailable binding remains a mandatory gate failure.

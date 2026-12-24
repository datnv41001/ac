---
name: amc-report-precision-feedback
description: PO corrected five over-broad claims in my AMC read-through report;
  state qualification levels and verification scope exactly
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

On 2026-12-11 the Product Owner (relayed by the user) accepted my AMC read-through as right in direction but corrected five points:

1. "No Marketing capability has been accepted" was too broad. Four editorial outputs are AI-qualified at the static editorial level and Landing Mộc reached 3/3 form-to-Sales-inbox in DEV. The two counters that are 0 are AI-qualified runtime and Business-accepted Marketing Work Units.
2. Describing the gateway's 8 skills, 3 fields and 640 tokens as the whole runtime ignored the registry (28 adapter names/versions, 14 digests, 10 manifests) and the token limit growing on incomplete-output retries.
3. I cited test totals from old PR notes instead of the current main (576 passed, 43 subtests, 333 skipped on each of Python 3.12.14 and 3.12.16), and called SQLite "smoke only" when business journeys are browser-tested on it.
4. I dropped the qualifier that `app/static/` is excluded from the runtime fingerprint while the two requirements files are included.
5. I claimed "no unmerged remote branches" from local remote-tracking refs while GitHub still has draft PR #87, and said every change needs a PR when the current decision is to work and test directly on `main`.

**Why:** each error generalised from a partial check, and the owner checks reports against the code at a pinned SHA.

**How to apply:** name the exact qualification level (static editorial, runtime, business-accepted); take numbers for "current main" from the latest recorded run rather than old PR notes; keep qualifiers such as excluded paths when summarising; write "local refs show" unless GitHub itself was checked; describe main-only working as the current decision. Related: [[never-hand-transcribe-hashes]], [[amc-project-location-and-env-caveats]].

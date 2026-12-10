# AMC-SALES-READING-CLEARANCE-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-READING-CLEARANCE-01 |
| Background | Reviewer marked 22 of 52 CB-37 DEV returns for changes, including four where a signed measurement is subject to a separate instruction. |
| Business objective | Give Sales a safe, usable reply and Catalog an exact condition for releasing each requested value. |
| Canonical references | SALES-ADVICE/1, MEASURED-ANSWER.md and CB-37 independent scorecard SHA-256 4a6e528576e2a676eadd3f01bbf65b881885544a74998794588edf7608fcb79e. |
| Baseline | datnv41001/ac, research/amc-sales-measured-answer, c64bdf621b2fe8dc5f9c8284f274126d24f1fd88. |
| Scope | Revise buyer copy, source reconciliation, requests for clarification and per-mark release conditions in the offline Sales advice CLI. |
| Non-scope | Closed holdouts, application runtime, publication and business acceptance. |
| Functional requirements | Distinguish a restriction on a signed reading from a value mismatch or missing locator. Retain valid component claims and isolate each mark. |
| Technical constraints | Python 3.12.14 standard library, same CLI and JSON schema. Read the existing scoped and signed documents before drawing conclusions. |
| Acceptance criteria | Address all 11 reviewed pairs in both question forms; require a usable signed measurement and applicable permission. A matching volume or a mark permit alone cannot lift an instruction concerning a specific reading. |
| Test requirements | RED against the parent, GREEN on a fresh synthetic product with positive and negative controls, Sales unit regression, byte-compare prior DEV input and claims. |
| Security requirements | Synthetic DEV, child process without credentials, no sockets or child launches in the tested process. |
| Documentation requirements | Handoff and roadmap record the new research revision and reviewer decision pending. |
| Required evidence | Preserve first CLI output, process receipts, changed fields, review bundle, source and hashes. |
| Stop, rollback and handoff | Stop on an integrity failure. Retain parent as rollback. Submit actual buyer text, work orders and standalone release conditions to independent review. |

## Verification and limits

The first focused test on the parent recorded 14 failed assertions. A subsequent DEV test found a case with both a restriction on the signed measurement and different raw and quoted values. The evidence retains that failure and a separate multi-mark regression caught by the existing Sales suite. The final Sales suite passed 318 unittest executions. The full application pytest suite was unavailable under the approved standard-library interpreter.

The controlled DEV entry is `python -I -S -B -X utf8 check.py cli review-cli` from the evidence directory. The matching suite command uses `suite review-suite`. The verifier checks the archive from the previous revision, every input record and child-process receipt, the buyer's claims and the reviewed work orders. The new product is a synthetic ink dispenser with 31 evidence profiles in two question forms. Field checks alone do not decide whether Sales can send the text verbatim.

Independent review should focus on whether a standalone instruction could let Sales report a number too soon, on scope-specific authority for a replacement document, and on whether each returned task gives Catalog all conflicting values and citations. No actual Catalog clearance, customer use, time saving or business acceptance was observed.

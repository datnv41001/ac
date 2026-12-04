# AMC-SALES-READING-DISCREPANCY-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-READING-DISCREPANCY-01 |
| Background | Review of 3c8b4d3c identified 8 CB-37 and 14 EK-42 DEV responses needing edits. |
| Business objective | A buyer understands why Sales is holding a number. Catalog can resolve a dispute using evidence already on file. |
| Canonical references | SALES-ADVICE/1, READING-CLEARANCE.md, reviewer report 6f8624477c4f24201d347ba3644f1ac5f3c35a9ea11ea06f73d3a831d72d9149 and scorecard 0f2a7954175aafe414e8368f17aaf1e01ed7022da96ca47c4b05ab520fca1d33. |
| Current baseline | datnv41001/ac, research/amc-sales-reading-clearance, 3c8b4d3c3aa6d841ebc9b04ddeb5c47b33ff6ea5. |
| Scope | Mixed readings, buyer explanation, ordering Catalog adjudication and policy resumption in the research CLI. |
| Non-scope | Runtime, integration, publication, historical holdouts and business acceptance. |
| Functional requirements | Explain between-record and within-record discrepancies, missing source location and named restrictions independently. Keep disputed values internal. Sales verifies authority and then the evidence for each requested field. |
| Technical constraints | Existing schema, deterministic Decimal unit conversions, Python 3.12.14 standard library. |
| Acceptance criteria | Address each reviewed field, retain all grounded answers and qualifiers, preserve scoped authority and avoid gratuitous requests for new measurements. |
| Tests | Demonstrate RED on the parent, GREEN on fresh synthetic dossiers, exact regression comparison for previous CLI inputs and full Sales unittest. |
| Security | Local synthetic data, filtered environment and existing socket/process guard. |
| Documentation | Update HANDOFF and roadmap with the revision to review. |
| Evidence | First stdout, input and process receipts, source and Git bundle, scorecard-bound field comparisons and archive hashes. |
| Stop, rollback, handoff | Stop for integrity or permission failure. Parent is rollback. Reviewer grades advice against the signed records; keep historical VT-93 and RV-63 separate. |

## Verification

The first focused run against the parent recorded 13 failed assertions. The final Sales suite passed 323 unittest executions using Python 3.12.14. The application-wide pytest suite requires a package absent from the approved interpreter.

The 25 new synthetic dossiers for the essential-oil dispenser LA-76 each have a single and a compound question. They vary agreement after conversion, disagreement inside one document, disagreement across documents, missing source positions, concurrent restrictions, a missing signed observation, multiple signed observations, expiry and policy. The CLI check records each first stdout. The reviewer can read the customer reply and Catalog instructions separately and check whether either permits disclosing a disputed amount.

Evidence commands, run from the evidence directory with the approved interpreter, are `python -I -S -B -X utf8 check.py suite review-suite` and `python -I -S -B -X utf8 check.py cli review-cli`. The review archive includes the checks, their receipts and the source bundle. Real Sales use and time saved have not been measured.

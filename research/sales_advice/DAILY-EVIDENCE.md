# AMC-SALES-DAILY-EVIDENCE-01

| Task field | Decision |
|---|---|
| ID | AMC-SALES-DAILY-EVIDENCE-01 |
| Background | Review of 8387a1a2 found seven NT-86 profiles, each in two question forms, omitting a supported dated answer. |
| Business objective | Let Sales give the usable part now, with one date-specific request to the party able to resolve each remaining issue. |
| References | SALES-ADVICE/1, READING-DATES.md and the locked NT-86 reviewer scorecard. |
| Baseline | datnv41001/ac, research/amc-sales-reading-dates, 8387a1a2ccd57567e8e73c4e15e28fc912f05607. |
| Scope | Offline deterministic Sales CLI and synthetic DEV records. |
| Non-scope | Released workflows, registry, production and historical holdouts. |
| Requirements | Evaluate each explicit day in a list or closed range. Ask the customer only about unresolved calendar references. Give Catalog the missing measurement or permission for the affected day. |
| Constraints | Python 3.12.14 standard library, existing input/output and authority contracts. |
| Acceptance | All 14 targeted DEV questions retain every admissible date and independent accessory claim. No blocked date receives a number. |
| Tests | New product and amounts, conjunctive and alternative lists, invalid and relative dates, intermediate suspension and reopening, ambiguous scope, reversed records. |
| Security | Synthetic offline child processes, unchanged evidence and source-integrity gates. |
| Documentation | HANDOFF and roadmap point to the research revision. |
| Evidence | Parent RED, candidate GREEN, pinned CLI inputs/outputs, per-process receipts, manifest and Git bundle. |
| Stop, rollback, handoff | Preserve unexpected outcomes, roll back to the parent for comparison and deliver a new candidate to the reviewer. VT-93 and RV-63 remain sealed. |

## What changed and what to review

The parent discarded the grounded day when the two alternatives had different evidence. It also discarded the whole request for a third date, a closed range or an invalid alternative. The new reader binds a calendar list to a single product scope. It evaluates signed measurement and authority on each named or included calendar day. Consecutive identical outcomes can share a label. A stop within a range splits the answer; resumption needs evidence effective on the later day. Unresolved relative dates are clarified without consulting the machine clock. Inclusive ranges are bounded to 366 days per request.

On NT-86 the prior reviewer identified 42 reportable case-day occurrences. Read the explicit dates in each capacity claim, the source IDs and the complete reply. On a permission gap Catalog should receive the affected day and applicable stop. On a measurement gap Catalog should receive the missing dated observation. Read the standalone resumption condition as well as the action. For an invalid or relative date the customer need only clarify that date. Check that the optional component facts retain their qualifiers.

The initial new SG-58 tests exposed 30 failing subcases at the parent. Final local evidence contains 46 fresh SG-58 CLI questions, all 316 prior public DEV questions, 291 passing Sales unittests, and the new source digest. Of the prior outputs only the 14 requested NT-86 cases changed. The application-wide pytest suite could not start in the standard-library environment. The results concern deterministic DEV behavior. Human use, time saved and business acceptance remain unmeasured.

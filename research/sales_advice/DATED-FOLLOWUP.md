# AMC-SALES-DATED-FOLLOWUP-01

| Task field | Decision |
|---|---|
| ID | AMC-SALES-DATED-FOLLOWUP-01 |
| Background | The reviewer requested two CK-65 and ten PX-71 edits on b779cd0d. |
| Business objective | Sales gives an actionable answer for each date. Catalog can see which evidence would authorize a reply. |
| Canonical references | SALES-ADVICE/1, PERMISSION-FOLLOWUP.md, prior independent CK-65 and PX-71 scorecards. |
| Baseline | datnv41001/ac, research/amc-sales-permission-followup, b779cd0dd663d127c7c677d6b53507a4f6e1578c. |
| Scope | Dated follow-up for separate gaps, expired or wrong-mark permits, absent signed measurement, and questions with missing setup and mark. |
| Non-scope | Original holdouts, released workflows, main and production. |
| Function | Name the owner, missing evidence and affected dates. Keep answerable parts. Ask only for unresolved selectors. |
| Constraints | Existing deterministic JSON entry point and stdlib only. Preserve the source/authority rules. |
| Acceptance | Fix the six paired profiles from reviewer. Decisions and supported claims retained. Each date covered by its own applicable check. |
| Tests | Fresh synthetic product, parent RED, candidate GREEN, 434 previous CLI inputs and scope/expiry negative controls. |
| Security | Offline synthetic DEV, isolated Python, no credentials, model or service calls. |
| Documentation | Update HANDOFF and roadmap. |
| Evidence | Source lock, first CLI returns, context, process receipts, field-level deltas, manifest and bundle. |
| Stop, rollback and review | Preserve failures. Recover via pinned parent. Independent reviewer scores buyer text, action and standalone resume. VT-93 and RV-63 retain historic verdicts. |

## Reviewer read order

| Known DEV profile, simple and compound | What Sales or Catalog must be able to do |
|---|---|
| CK-65 no_locator | Report 17 March on its evidence. Promise the permission check for 18 and 19 after DQ and a separate locator check on PV P3 for 20 March. |
| PX-71 no_locator | Separate the 8 and 9 June check after ZE from locating the reopening clause on RB H4 for 10 June. |
| PX-71 only_expired | Explain the earlier 10 June permission and why it cannot release a number for 11 June. |
| PX-71 no_reading | On 11 June require both a signed reading for the requested configuration and a permit applicable after ZE. Read the last promise independently. |
| PX-71 wrong_mark | The permit covered the drain mark and expired. Catalog must see both reasons and the document revision and locator. |
| PX-71 two_unknowns | Ask the actual pin position, which mark(s), and the missing start date. Preserve the customer's known batch and end date. |

UV-46 is new author-supplied synthetic DEV. Its 21 profiles have simple and compound questions. They cover absent, contradictory or future-only evidence, reopening and expiry, later stops, two confirmed marks, negative configuration, and distinguishing the word for colour in a product or mark name from a real separate property question. A compound request checks the independent part colour and dry weight with the source qualifiers. The evaluator should score customer wording, action and standalone return condition separately. The two historical blind results remain 0/24 each.

## Offline results for review

The focused parent run recorded 19 failing subtests. A second development control exposed two failures when both marks were explicitly requested. The final Sales suite passed 303 unittest cases. The CLI issued 476 cases in fresh sequential processes with 20 seconds per case and no retries. Of 434 parent cases, 412 first returns were byte-identical. The other 22 comprise the 12 requested corrections and 10 related wording changes. The latter affect inclusive_stop and wrong_grant for CK-65 and foreign, future_incomplete and later_stop for PX-71. Decisions and sourced claims remained identical across all 434 comparisons. The approved stdlib interpreter does not include pytest, so this revision has no whole-application pytest result.

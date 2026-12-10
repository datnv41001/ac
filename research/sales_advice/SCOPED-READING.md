# AMC-SALES-SCOPED-READING-01

| Task field | Decision |
|---|---|
| ID | AMC-SALES-SCOPED-READING-01 |
| Background | VT-93 returned HOLD with zero claims in all 24 sealed slots. The reviewer expected 10 ANSWER, 8 PARTIAL and 6 HOLD. |
| Business objective | Let Sales answer supported questions about a marked volume and its accessories, and give Catalog one actionable ticket for unresolved evidence. |
| References | SALES-ADVICE/1, the VT-93 review of first returns, the existing signed-measurement and dated-release contracts. |
| Baseline | datnv41001/ac, research/amc-sales-settlement-units at 702fa9933e3eba702b9b314e7eeb72cb6cb9b525. |
| Scope | Deterministic research CLI for scoped, dated measurements and component facts. |
| Outside scope | Released workflows, live catalog data and business acceptance. |
| Requirements | Bind the requested product, variant, setup, mark, batch and date across the question. Check the signed reading and release independently. Preserve component qualifiers. |
| Constraints | Standard library, Python 3.12.14, existing JSON contract. |
| Acceptance | Report equivalent convertible volume only with adequate evidence. Return the independently grounded parts and give Catalog precisely the unresolved work. |
| Tests | Fresh synthetic product, simple and compound asks, paired changes to measurement, dimension, mark, scope and authority. Compare public DEV first returns with parent. |
| Security | Use isolated local CLI processes with the existing DEV guard and credential-free child environment. |
| Documentation | Update HANDOFF and the roadmap. Record diagnostic evidence and untested limits. |
| Evidence | Commit/tree, input and stdout digests, original RED, GREEN and process receipts, reviewer ZIP. |
| Stop / rollback / handoff | Preserve failures. Return to the pinned parent to roll back. Send the frozen candidate and public DEV evidence to the reviewer. VT-93 and RV-63 remain historical first returns. |

## Why the parent held every VT-93 request

The first recorded gap groups all 24 sealed replies into three disjoint sets. In 12, including slot 20, the request fell through to the generic volume/authority gap. The parent routed each question fragment separately. Its setup matcher required a small verb list, its label parser expected the full metric and its date parser required a specific introductory phrase. The customer's mark, setup and date could appear independently in different sentences. In 10 cases, including slot 18, removing the parenthesized SKU made subsequent workplace or setup words part of the variant descriptor. In two cases (9 and 24), identity treated a code introduced by “lô” as another product identifier. Its equipment-batch matcher only recognized “đợt”.

Fixing identity alone would still leave two barriers. The dated-order reader expected the batch before the effective day; the short signed conclusion and the separately signed cross-check lacked the parent's three-clause archive declaration. Component facts also had their own subjects and qualifiers. Partitioning on conjunctions without those subjects sent component mass through generic scope selection and discarded applicable color records.

The candidate binds selectors against supplied catalog scopes, interprets a signed observation's effective day and compares dimensions and values exactly. It uses the same dated-release evaluator for affirmative permission after applicable stops. Approval and measurement are independent checks. Multi-sentence customer questions can still deliver component claims from separate current rows, quoting their qualifiers. The deterministic reader is bounded by the supported document and question forms. Unrecognized or ambiguous evidence remains unresolved.

## Verification and reviewer challenge

JP-74 is new public DEV. Its 24 source profiles are tested with a volume-only request and a compound request. Controls separate a near numerical match, wrong dimension, missing or conflicting measurement, different mark, setup, component side, SKU, lot, future or superseded evidence, a later stop and incomplete permit location. The 8 additional questions use published evidence from four VT-93 slots, with fresh question/ID and a retained source pointer. Treat those as diagnostics on known evidence. Scores for both historical holdouts stay at their original pins.

Check whether each Catalog instruction, read on its own, asks only for the missing evidence. In mixed cases verify that the fresh release must postdate the latest stop and that a corrected signed reading is also required. For a good case verify the printed operand, output unit and both source references. A reviewer judgment on real use and a fresh holdout remain outstanding. Real staff time and business value were not measured.

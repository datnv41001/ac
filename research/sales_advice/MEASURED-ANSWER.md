# AMC-SALES-MEASURED-ANSWER-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-MEASURED-ANSWER-01 |
| Background | Reviewer accepted the UV-46 corrections and identified six NR-54 DEV cases on e6109106. |
| Business objective | Let Sales use a verified, authorized measurement immediately and give Catalog a usable task when the requested variant lacks evidence. |
| Canonical references | SALES-ADVICE/1, MARK-FOLLOWUP.md, NR-54 SCORECARD.json, SHA-256 b72b37b4fea32967dc15336a6e53dc79d4b04aecabc8bf60ea746c95276d1909. |
| Baseline | datnv41001/ac, research/amc-sales-mark-followup, e610910646c0a1f26db85a4c7548c7f202618799. |
| Scope | Dated volume questions, validated single-purpose readings alongside mixed records, and buyer/Catalog follow-up for an unavailable variant. |
| Non-scope | Product workflows, historical holdouts, new qualification and deployment. |
| Functional requirements | Preserve known selectors and independent fields. Report only signed evidence when authority applies. Specify each missing evidence condition on the requested variant. |
| Technical constraints | Same stdlib CLI, JSON contract, local isolated Python 3.12.14 and sequential DEV processes. |
| Acceptance | Four NR-54 answers release 783 mL on 14 July only from BT/VO. Two wrong-variant cases hold with actionable tickets. Preserve already accepted cases. |
| Tests | Parent RED, new synthetic product and negative controls, full Sales unittest, all archived DEV CLI inputs. |
| Security | Synthetic local data, no credentials in child, no network, provider or service interactions. |
| Documentation | HANDOFF and roadmap record the reviewer handoff. |
| Evidence | Source and process hashes, first returns, before/after diff, unit receipts, verified Git bundle and archive. |
| Stop, rollback, handoff | Hold on missing authority or conflicting evidence. Parent is rollback point. Independent reviewer scores advice and actions. Business acceptance remains open. |

## Decisions under test

An estimate requested by the buyer can be answered with the literal signed measurement when its date, configuration, batch, mark and authority all match. The answer cites the signed document and permit. Uncertainty about a physical setup still needs clarification.

A mixed mass/volume record contributes no operand or citation to a positive claim. An independent signed volume may be used when its value agrees exactly with both the mixed record's field and its quoted amount after unit conversion. A different value, unsuitable unit, inconsistent amount, unresolved note or conflicting clean measurement still requires adjudication. A compatible record cannot grant permission or substitute for a missing reading.

Catalog's missing-variant task uses the customer's selectors. It requires a signed measurement and valid permission on the requested variant, plus independent current sources for any extra component fields. Colour needs the observed surface and coating condition if applicable. Mass needs weighing conditions and attachments. Clarifying one component permits a reply on that component alone.

The fresh CB-37 study uses synthetic DEV questions in simple and compound form. It varies the measured quantity, physical setup, units, source date, record state, authority, multiple mixed papers and wrong variants. The independent reviewer evaluates the first outputs as buyer copy, assigned work and standalone return conditions. Sales time saved and actual business acceptance have not been measured.

## Offline results

The parent failed 19 focused assertions. An intermediate development revision failed nine additional assertions on customer-facing citations and the boundary for commercial questions. The final Sales suite passed 313 tests under Python 3.12.14. The approved standard-library environment has no pytest installation, so the application-wide pytest suite was unavailable.

All 572 sequential CLI processes returned successfully on their first invocation. The run used 520 previous DEV inputs and 52 new CB-37 inputs. Of the 520 comparable outputs, 514 matched byte for byte. The six changed outputs are the simple and compound NR-54 questions for estimate_quantity, mixed_with_clean and wrong_variant. The first four now cite BT and VO for 783 mL. The remaining two request evidence for the straight-handle variant. These are development checks pending independent editorial review.

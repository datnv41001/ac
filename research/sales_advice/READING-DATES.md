# AMC-SALES-READING-DATES-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-READING-DATES-01 |
| Background | Independent review found six JP-74 DEV cases requiring edits, with 42/48 usable as returned. |
| Business objective | Give Sales the supported amount for either date and give Catalog a traceable request for the missing reading. |
| References | SALES-ADVICE/1, SCOPED-READING.md and the reviewer’s JP-74 scorecard. |
| Baseline | datnv41001/ac, research/amc-sales-scoped-reading, ebf10c5d94389f9dfc69fbecb0ad14321acac115. |
| Scope | Research CLI, alternative dates and citations on two types of excluded measurement. |
| Non-scope | Production, released workflows, registry, model calls and historical holdouts. |
| Functional requirements | Check both dates independently. Preserve customer text when adding ticket provenance. |
| Technical constraints | Python 3.12.14 standard library and the existing JSON contract. |
| Acceptance | Both JP-74 date questions answer 1427 mL. The four other replies are byte-identical. Each ticket identifies DM B4, its location, rejection reason and the required current reading. |
| Tests | New synthetic DEV, paired CLI regression, reversed input order, partial authority, later suspension, unrelated and replaced records. |
| Security | Isolated local child processes and synthetic input only. Withdrawn or foreign records may explain a ticket only. |
| Documentation | Update HANDOFF and roadmap. |
| Required evidence | Original RED, GREEN, first stdout, source and input digests, comparison with parent, candidate lock. |
| Stop, rollback and handoff | Preserve unexpected results, keep parent and historical archives intact, deliver a local bundle for independent review. |

## Results and reviewer challenge

The parent failed 17 subcases in the initial new dye-bath fixture. The revised CLI was tested on the prior 278 public DEV questions and 38 new NT-86 questions. Exactly six JP-74 outputs changed. In four, only the Catalog action text changed. In two, Sales now reports 1427 mL for both dates, citing DM and CH. The question with accessory fields retains their colour and weight qualifiers. The remaining 272 outputs matched the parent byte for byte. The Sales suite passed 289 unittest cases. Application-wide pytest was unavailable in the approved standard-library environment.

The new fixture includes grants, stops and signed readings that take effect between the dates. Check separately what the customer asked: one of two possible dates, or a reading for each of two specified days. In the latter case each answer or missing permission keeps its own date. Where an alternative cannot be resolved to a common answer, Sales asks which date applies. A rejected source can appear on the internal ticket only as an explanation. The lookup matches the product family, variant, configuration, lot, mark and measured field before citing it. Dates expressed as a range require clarification.

Reviewer materials include the parent and candidate first outputs for each changed DEV question, the local Git bundle, raw CLI receipts, input hashes, RED and GREEN logs. The VT-93 and RV-63 archive digests were checked. Their original holdout results remain 0/24 usable. Time savings and business acceptance remain unmeasured.

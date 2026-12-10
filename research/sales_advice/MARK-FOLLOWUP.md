# AMC-SALES-MARK-FOLLOWUP-01

| Task field | Decision |
|---|---|
| ID | AMC-SALES-MARK-FOLLOWUP-01 |
| Background | The independent DEV review of 56792b35 found eight UV-46 returns needing edits, over four paired profiles. |
| Business objective | Sales can send a justified answer now and hand off just the unresolved field to its owner. |
| References | SALES-ADVICE/1, DATED-FOLLOWUP.md, reviewer SCORECARD.json, SHA-256 bd6cceeb25ec1555941f50c1bcb3b5c0bdaf9b940c535a3a99ca7d77de1f037e. |
| Baseline | datnv41001/ac, research/amc-sales-dated-followup, 56792b351dad82a2bcbcbfcc4aeced94e7a45180. |
| Scope | Independent component asks, uncertain position, ambiguous signed measurement and customer-facing multi-mark rendering. |
| Non-scope | Released workflows, production and earlier blind studies. |
| Function | Report eligible dates and marks, preserve source-bound qualifiers, give the right recipient a precise action and return condition. |
| Constraints | Preserve schema, source integrity and authority checks. Standard-library offline research candidate. |
| Acceptance | Compare each of eight marked first returns to its review. Preserve prior accepted decisions and source claims outside the requested change. |
| Tests | Parent RED, fresh synthetic product including negative controls, Sales suite and byte-level comparison of previous public DEV CLI cases. |
| Security | Synthetic local subprocesses, filtered environment, socket and child-process guard, no provider calls, business accounts or service connections. |
| Documentation | Handoff and roadmap point to the revision and outstanding review. |
| Evidence | First stdin/stdout/stderr, process receipts, test results, bundle, manifest and archive checksum. |
| Stop, rollback, handoff | Preserve negative evidence. Revert to pinned parent if regression appears. Independent reviewer decides usability. Keep VT-93 and RV-63 sealed. |

## What to verify

| Profile, each in simple and compound form | Evidence the reviewer can inspect |
|---|---|
| explicit_color | 641 mL on 18 May must cite QN and LF. The only remaining task concerns the body colour. The hook colour retains its narrower qualifier when requested. |
| other_negation | Ask for the actual valve position and the selected mark(s). GL-38 and 19 May were supplied. The ticket must let Sales resume by checking the measurement and authority at the confirmed setup. |
| mixed_metric | QN attributes a single value to both volume and mass. Catalog must resolve which value is volume using Sổ QN K5, page 6, cell QN. The permit remains valid. |
| both_confirmed | Read the customer paragraphs by mark. The fill mark has signed data and valid permissions on 15 and 18 May. Inspect the four original Catalog tasks and their return conditions for equality. |

NR-54 is synthetic developer-authored evidence. Its 22 profiles have simple and compound questions. They vary the position of the colour request, existence and currency of its source, uncertain configuration, foreign or future mixed measurements, and a second mark with a separate reading, permission, both or neither. The nonconsecutive-date case checks against silently adding a day the customer never requested. The revision changes the earlier test expectation for explicit_color to allow 18 May as scored by the reviewer. The original test, input and first return are preserved in the parent.

The independent reviewer scores buyer copy, assigned work and the standalone return condition on saved DEV output. Product quality on new blind cases, practitioner time saved and business use have not been measured here.

## Execution receipt

Python 3.12.14 ran in isolated stdlib mode. The first focused run on the parent exposed nine failed assertions and five errors where expected tickets or paragraphs were missing. All five focused tests passed on the final candidate, and the Sales suite recorded 308 passing unittest executions. The CLI returned 520 results in fresh sequential processes with a 20-second limit and zero retries. The 476 archived DEV inputs retained their original bytes. Exactly the eight reviewer-identified UV-46 outputs changed. The other 468, including all 40 CK-65 and 32 PX-71 cases, matched the parent stdout byte for byte. The 44 new cases belong to NR-54. Whole-application pytest was unavailable in the approved interpreter.

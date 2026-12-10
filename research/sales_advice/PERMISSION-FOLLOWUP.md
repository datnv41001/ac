# AMC-SALES-PERMISSION-FOLLOWUP-01

| Field | Task |
|---|---|
| ID | AMC-SALES-PERMISSION-FOLLOWUP-01 |
| Background | Reviewer accepted 34/40 CK-65 DEV cases. Six needed an edit across three paired scenarios. |
| Business objective | Sales can send one answer that asks the right person for exactly the missing information. |
| References | SALES-ADVICE/1, INTERVAL-ADVICE.md, CK-65-REVIEW.json at the approved parent. |
| Baseline | datnv41001/ac, research/amc-sales-interval-advice, 45dc43dd5c039f253ddaa0da68ff6dc153db2b34. |
| Scope | Customer explanation and follow-up for excluded setup, permit expiry and incomplete permit citation. |
| Non-scope | Released workflows, runtime registry, original holdouts, main and production. |
| Function | Ask for actual component position and missing date boundary. Link each promised check to its date, applicable stop or expired permit. Explain the missing citation to the customer. |
| Constraints | Existing JSON contract, Python 3.12.14 stdlib, authorized DEV CLI only. |
| Acceptance | Six affected outputs meet their field-specific requirements. Preserve claims, decisions, qualifiers and previously accepted Catalog tickets. |
| Tests | Parent RED, candidate GREEN, fresh synthetic product with alternate fixtures, chronological and source-scope controls, 402 prior public DEV inputs. |
| Security | No credentials, customer data, network services or model calls. |
| Documentation | Update handoff and roadmap for reviewer. |
| Evidence | Input lock, per-process first returns, source hashes, result checks, Git bundle and manifest. |
| Stop and recovery | Preserve failed DEV iterations. Revert research behavior to parent if needed. Independent reviewer judges editorial readiness. |

## Reviewer handoff

| CK-65 record | Check the buyer-facing text and the assigned work |
|---|---|
| ambiguous_setup | The buyer ruled out the middle notch. Ask for the actual ring position and the start of the interval ending on 17 March. Preserve known mark, batch and end date. |
| expires | Release 924 mL on 17 and 20 March. Promise to check authority after DQ for 18–19 March and authority after PV expires for 21 March. Compare both Catalog tickets with the parent. |
| no_locator | PV revision P3 states a start of 20 March. Explain the missing clause locator before promising a reading. Check that the ticket requests the locator and the dated authority only. |

The earlier generic clarification lost which selector the buyer had excluded. The dated authority check already found missing locators and expired documents for Catalog, but the customer follow-up omitted that detail. The change uses the same document checks. An expired notice can explain the lapse only when its batch, configuration, mark and citation are valid and it took effect after the applicable stop.

The review ZIP contains the CLI first returns and per-process receipts, unit test logs, comparisons with the parent scorecard, manifest, candidate lock and Git bundle. The fresh PX-71 DEV fixtures exercise wrong marks and lots, later stops, replacement permits, missing references, an absent reading and multi-part questions. Production integration, editor time and real business acceptance remain unmeasured.

# AMC-SALES-INTERVAL-ADVICE-01

| Task field | Decision |
|---|---|
| ID | AMC-SALES-INTERVAL-ADVICE-01 |
| Background | The reviewer found fourteen SG-58 DEV returns needing edits at 2cbd1379. |
| Business objective | Sales can give the supported endpoint now and explain a suspension without withdrawing a valid later reading. |
| References | SALES-ADVICE/1, DAILY-EVIDENCE.md, locked SG-58 reviewer scorecard. |
| Baseline | datnv41001/ac, research/amc-sales-daily-evidence, 2cbd1379cffa64fa4da5a2e373d56d3b3bb99eba. |
| Scope | Offline deterministic Sales CLI for calendar and mark clarification and dated authority explanations. |
| Non-scope | Released workflows, main, production, customer data, historic holdouts. |
| Function | Distinguish inclusive from strict bounds. Ask only for the missing selector. Explain effective stops and reopenings by day. |
| Constraints | Same JSON schema, stdlib Python 3.12.14 and existing date, signed measurement and authority rules. |
| Acceptance | Fourteen affected outputs address the reviewer findings. A title, a future notice or a permit for a different mark cannot authorize a reading. |
| Tests | Fresh synthetic product. Cover inclusive and exclusive bounds, exclusions, competing marks, stop inside a range, expiry, and return after the customer supplies the missing dates. |
| Security | Synthetic offline processes only, no credentials, services, or provider. |
| Documentation | Update HANDOFF and roadmap with the evidence and next review. |
| Evidence | Parent RED, candidate GREEN, CLI input and first return, byte comparison, manifest and Git bundle. |
| Stop, rollback and handoff | Preserve failures, roll back to the pinned parent if needed, deliver frozen DEV evidence for review. VT-93 and RV-63 retain their historical scores. |

## Sales and Catalog checks

| Question or document change | Evidence expected in the CLI first return |
|---|---|
| SG-58, 12 September or earlier | 718 mL on 12 September, based on DC and MQ. Ask for the start date. |
| SG-58, 12 through 14 September | DC/MQ on the 12th, DV blocks the 13th, DC/HQ on the 14th. Catalog checks the missing authority for the 13th. |
| Exclusions or competing marks | Ask which days to exclude or which mark goes with which date. Retain supported color and weight when requested. |
| Relative, reversed or exclusive date range | Ask for the missing or ambiguous date. On clarification, check the reading and authority on every included date. |
| CK-65, fresh DEV | Test a two-day interruption, an expiring release, missing locator, wrong mark or configuration, missing reading, and a later query date different from the effective start. |

The domain checks for the signed reading and for authority apply separately to each day. The customer explanation cites a later release only after a dated claim in the same request has used it. Its effective date comes from the document. A finite interval can cover up to 366 days per request. An unbounded request can establish its explicit inclusive endpoint.

The review archive includes the source, input lock, first stdout/stderr, per-process receipts, parent comparisons, tests, candidate lock and checksum manifest. Independent editorial review is pending. Full application pytest requires dependencies outside the approved stdlib environment.

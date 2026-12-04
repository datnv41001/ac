# AMC-SALES-READING-RECONCILE-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-READING-RECONCILE-01 |
| Background | Six DEV replies for three LA-76 dossiers need changes following the independent review. |
| Business objective | Explain exactly what prevents Sales from quoting a value and give Catalog one actionable reconciliation. |
| Canonical references | SALES-ADVICE/1, READING-DISCREPANCY.md and reviewer scorecard f6651f96994e9e047d5592d3bde759d9fc6a57f7ffc2e123c7088e97444cc718. |
| Baseline | datnv41001/ac, research/amc-sales-reading-discrepancy, 26db15ee550228c0cf5337d5855913bd5021622f. |
| Scope | Dated volume readings, raw-field availability, mixed-only evidence and consolidation of signed-source disputes. |
| Non-scope | Released workflows, existing holdout evidence and production. |
| Functional requirements | Distinguish a pending cell from a readable signed line. Explain both a mismatch and missing separate volume evidence. Settle all relevant sources once and retain independent authority checks. |
| Technical constraints | Python 3.12.14 standard library, same JSON CLI and inputs. Keep unapproved values internal. |
| Acceptance | Test the six reviewed outputs and new product controls. Preserve scope, permission, component claims, decisions and units. |
| Tests | Reproduce defects on the parent; run the full Sales suite and sequential CLI regressions with first returns. |
| Security | Synthetic DEV only, existing filtered-environment process and socket guard. |
| Documentation | Record parent, behavior, evidence and next review in HANDOFF and roadmap. |
| Evidence | Input, source hashes, process receipts, first returns, changed fields, Git bundle and sealed review ZIP. |
| Stop, rollback, handoff | Stop on identity, permission or evidence failure. Roll back to parent. Reviewer decides whether the buyer reply and standalone work orders are usable. |

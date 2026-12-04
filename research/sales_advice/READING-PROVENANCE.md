# AMC-SALES-READING-PROVENANCE-01

| Task field | Decision |
|---|---|
| Task ID | AMC-SALES-READING-PROVENANCE-01 |
| Background | Reviewer accepted six LA-76 repairs and found ten DK-83 outputs needing editorial work in five dossiers. |
| Business objective | Give Catalog one usable ticket and tell Sales what must happen before quoting a volume. |
| Canonical references | SALES-ADVICE/1, READING-RECONCILE.md and reviewer scorecard 57f1ca3c8ee1b8f8470896105511b973b2ab1bff04eed0c4f7fcf4f8ba8303e9. |
| Baseline | datnv41001/ac, research/amc-sales-reading-reconcile, ccf3de2f8012362b36577eac9e5ae83919fcf8de. |
| Scope | Interpret labels on mixed evidence and write customer, Catalog and resumption text on the research branch. |
| Non-scope | Historic studies, released workflows, external publication, provider calls and production. |
| Functional requirements | Preserve the original cell, declared unit, supporting and excluded lines, named restriction and independent permission on the requested date. |
| Technical constraints | Pure standard-library implementation, same CLI JSON contract; a mention cannot authorize a claim. |
| Acceptance criteria | Repair ten scored outputs; preserve claims, decisions and already grounded values. |
| Test requirements | Parent RED, new synthetic product with signed, withdrawn, blank, textual, misleading and mismatched controls, Sales suite, sealed CLI outputs. |
| Security | Existing restricted DEV child, sanitized environment, no real data or services. Only internal staff see disputed operands. |
| Documentation | Update HANDOFF and roadmap with the tested scope, unresolved conditions and next review. |
| Evidence | Frozen commit/tree, source checksum, first returns, subprocess receipts, differences and archive integrity. |
| Stop, rollback and handoff | Stop on source, scope or authority errors. Roll back to parent. Reviewer scores usefulness; real use and time saved are unmeasured. |

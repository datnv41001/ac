# AMC-SALES-NOTE-REVIEW-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-NOTE-REVIEW-01 |
| Background | PV-72 had eight DEV returns needing edits in four profiles, two phrasings each. |
| Business objective | Sales quotes a verified independent reading when authorized. Catalog receives only the missing decision. |
| Canonical references | SALES-ADVICE/1, NOTE-SCOPE.md and reviewer scorecard SHA-256 bc5fa501178a7e201fec9c9a3a7996bc81be23a9315e95f500805ec23c385ba2. |
| Baseline | datnv41001/ac, research/amc-sales-note-scope, db30715042b7d9cd4dcc6cd78917f21ec0d31992. |
| Scope | Determine which paper a review instruction affects. Order field checks and reconcile signed readings once. |
| Non-scope | Released workflows, historic holdouts, model calls and production. |
| Functional requirements | Keep a vague note pending. Once explicitly confined to the mixed paper, use the separate signed reading with date-specific authority. Preserve explicit stops and discrepancies. |
| Constraints | Existing deterministic CLI, standard library and source/policy bindings. |
| Acceptance | Address all eight reviewer slots, preserve accepted customer wording, distinctly test missing/expired permission and conflicting instructions. |
| Tests | RED against parent; GREEN on old and new synthetic products; Sales suite and CLI field comparisons. |
| Security | Existing isolated DEV interpreter and audit guard, synthetic records, stripped environment, no services. |
| Documentation | Update HANDOFF and roadmap with the tested scope and next independent check. |
| Evidence | Store first stdout/stderr, process and field receipts, pinned source bundle, manifest and archive checksum. |
| Stop, rollback and handoff | Stop on unsupported quantities or access violations. Revert to the parent for rollback. Send the locked DEV evidence to the existing reviewer. Business use and time saved remain unmeasured. |

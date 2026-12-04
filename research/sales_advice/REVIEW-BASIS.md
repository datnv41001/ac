# AMC-SALES-REVIEW-BASIS-01

| Field | Task |
|---|---|
| Task ID | AMC-SALES-REVIEW-BASIS-01 |
| Background | AI reviewer found 14 ZT-46 DEV statements requiring edits in seven pairs. |
| Business objective | Give Sales an answer when the signed reading and permission suffice. Give Catalog only the unresolved source check. |
| Canonical references | SALES-ADVICE/1, REVIEW-TARGET.md and scorecard SHA-256 34cb2337d3628ac842e80bbcd6a983a9e13d5a686b2dc6547be2f914488723aa. |
| Baseline | datnv41001/ac, research/amc-sales-review-target, 72604c6c91707bdb18ceb0038cb946445a29795c. |
| Scope | Ancillary revision, authority review, signed row location, rejected lot and undetermined scope of review clauses. |
| Non-scope | Historical holdouts, production, live data, inference and deployment. |
| Functional requirements | Quote verified VK/NM for CM-38 on 8/7 when only HB lacks revision. Differentiate physical possession of NM from permission to use it; specify which reading, date, lot or outstanding instruction Catalog must verify. |
| Constraints | Existing standard-library CLI, scoped signed evidence, dated release and policy. Preserve qualified component facts. |
| Acceptance | Two direct answers and twelve bounded holds/partial answers. Retain every previously accepted field. |
| Tests | RED/GREEN, new synthetic DEV product and controls for changed operands, conflicting instructions and missing permissions, Sales suite and CLI field parity. |
| Security | Existing DEV interpreter and guard, synthetic evidence, no credentials or external services. |
| Documentation | Update handoff and roadmap with tested scope, limitations and next independent review. |
| Evidence | First returns, byte comparisons, receipts, scope and controls, commit/tree and sealed manifest. |
| Stop / rollback / handoff | Stop on unsupported claims or evidence failure, retain parent and originals, hand frozen candidate to the reviewer. Business acceptance and labor savings are unmeasured. |

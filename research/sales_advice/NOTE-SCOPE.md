# AMC-SALES-NOTE-SCOPE-01

| Field | Task |
|---|---|
| Task ID | AMC-SALES-NOTE-SCOPE-01 |
| Background | Review of c657bf59 found twelve GL-57 DEV outputs needing changes, including four missed volume answers. |
| Business objective | Let Sales quote an independently authorized measurement immediately and give Catalog only the missing evidence. |
| Canonical references | SALES-ADVICE/1, SIGNED-LINE.md, reviewer scorecard c7dde1442a54b12bd62251dde239d4fcdd4a9e6ea7ebc6d9c26ef44dc110b18f. |
| Baseline | datnv41001/ac, research/amc-sales-signed-line, c657bf59b6562c1bbb5112a8bd8aee0eb8bece6f. |
| Scope | Mixed-paper notes, signed separate readings, date-specific permission and provenance of an excluded named batch. |
| Non-scope | Historic archives, production, release and model inference. |
| Functional requirements | Separate a local locator check from a stop on another paper; exclude unrelated physical checks from reporting conditions and cite the rejected batch. |
| Technical constraints | Python 3.12.14 stdlib, existing scope, authority and CLI contracts. An unknown restriction remains unresolved. |
| Acceptance | Four 8/6 answers from QL/ER; eight holds with only the relevant work. Preserve source binding and independent responses. |
| Tests | Correct the frozen-parent expectation only in this revision, show RED then GREEN, run the Sales suite, new synthetic inputs and byte-compare the remaining regressions. |
| Security | Existing guarded DEV child, sanitized environment, no real data, network, hosted jobs or paid resources. |
| Documentation | Update handoff and roadmap with tested revision, outcomes and limits. |
| Evidence | First CLI returns, process receipts, manifest, commit, tree, parent scorecard and field-level deltas. |
| Stop, rollback, handoff | Stop on authority or evidence failure. Revert to the parent and preserve each first return. Reviewer decides editorial readiness. |

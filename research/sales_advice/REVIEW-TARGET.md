# AMC-SALES-REVIEW-TARGET-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-REVIEW-TARGET-01 |
| Background | Six KV-84 DEV returns on c5787688 need editing. Four withheld a supported answer, two lacked usable instructions for an unresolved question. |
| Business objective | Let Sales quote an independently authorized quantity immediately and direct Catalog to the unresolved document only. |
| Canonical references | SALES-ADVICE/1, NOTE-REVIEW.md, locked reviewer scorecard SHA-256 d70b19f350248a10cf07bd46a2470321d41ad5962dd5efc798c62dab7c6d8a38. |
| Baseline | datnv41001/ac, research/amc-sales-note-review, c57876888f6db622d19d12b394b0c2a132d2fa8a. |
| Scope | Explicit review target, mixed versus independent document location, and a scope question requiring confirmation. |
| Non-scope | Production, model execution, released workflow behavior and historic holdout evaluation. |
| Functional requirements | Answer from RN/PG when supported. Keep questions open, provide both outcomes and preserve the first source wording. |
| Technical constraints | Standard library, existing admission, record digests, CLI schema, date and authority checks. |
| Acceptance | Four direct answers at 514 mL on 8/4. Two conditional replies preserving partial claims, with the right person and release condition. |
| Tests | Parent RED, corrected DEV expectations, fresh synthetic product with positive and negative controls, all Sales unit tests, CLI field comparison. |
| Security | Synthetic records, approved isolated interpreter, guarded socket/process access and sanitized environment. |
| Documentation | Update HANDOFF and roadmap. Record the actual source of authorization and unmeasured business outcomes. |
| Evidence | Commit, tree, first stdout/stderr, input and process receipts, reviewed target mapping, manifest and checksums. |
| Stop / rollback / handoff | Stop on unsafe release of a number or evidence mismatch. Keep parent intact. Independent Reviewer scores usefulness from sealed outputs. |

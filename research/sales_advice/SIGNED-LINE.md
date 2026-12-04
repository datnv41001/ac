# AMC-SALES-SIGNED-LINE-01

| Field | Decision |
|---|---|
| Task ID | AMC-SALES-SIGNED-LINE-01 |
| Background | At 70e7de7e six TW-61 DEV outputs still needed editorial work across three dossiers. |
| Business objective | Give Sales a defensible answer and Catalog the precise missing evidence for the chosen document. |
| Canonical references | SALES-ADVICE/1, READING-PROVENANCE.md, reviewer scorecard e83a2d7311f4b03b02a1f47fc79eb73839c926d7301c1c44c23855fb2b24040c. |
| Current baseline | datnv41001/ac, research/amc-sales-reading-provenance at 70e7de7e0df458ad586cbe38b1d8b6f34b362bc3. |
| Scope | Work orders for multiple restricted sources and notes requesting the location of the signed line on a mixed paper. |
| Non-scope | Historic studies, live Sales, promotion, hosted jobs and release. |
| Functional requirements | Cite an eligible line already on file, obtain the missing line only for a source that needs it, and explain the two distinct checks on a mixed paper. |
| Technical constraints | Existing Python 3.12.14 standard library, input and output schema, source binding, date/lot/mark checks and authority rules. |
| Acceptance criteria | Six corrections, no value disclosed early; keep valid answers and all previous decisions and claims. |
| Tests | Failing regression first, new DEV product controls, full Sales suite and per-case CLI comparison. |
| Security | Synthetic inputs only in existing approved guarded DEV process. Explicit restrictions and locator requests must be bound to their clause. |
| Documentation | Publish the research handoff in HANDOFF and the roadmap. |
| Required evidence | Local commit/tree, manifest, first returns and independent editorial scorecard. Time saved and real adoption remain unmeasured. |
| Stop, rollback, handoff | Stop on broken authority or evidence. Roll back to the parent; send the sealed DEV outputs to the reviewer. |

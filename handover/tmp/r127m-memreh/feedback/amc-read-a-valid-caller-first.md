---
name: amc-read-a-valid-caller-first
description: AMC tests and closing scripts — read one existing test that calls a
  route with a valid body before writing a new one; take swap anchors from the
  real file, not from a dry-run preview; collected counts grow on both arms
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Before writing a test against an AMC route, read one existing test that already calls it with a valid body and copy its path shape and body fields.

**Why:** run 53 (2026-12-12) lost three test runs and five closing-script dry runs on things one look would have shown: company objectives live under `/api/tenants/<t>/clients/<c>/company-objectives` (no brand segment); a company objective's `subject` is a 36-character id; creating a new revision of an object invalidates the expected sequence/digest of a decision still pending in the same test; a swap anchor typed from the dry-run preview (time label 20:36) did not exist in the written ledger (20:37); a number used in the text (`closed_run`) was never registered with `c.fact()`; the expected collected count was hand-typed as 1084 when two new `api`-fixture tests add four variants (1086).

**How to apply:**
- Path and body shape come from an existing caller, never from guessing.
- Order positive controls so each uses fresh expected values, or re-read the object before deciding on it.
- Take `swap`/anchor text from the written ledger (the real write uses `c.clock()`, so its time label differs from the preview).
- Every number printed in ledger text must be in `c.fact(...)`; derive collected = passed + skipped from the log and assert only the deltas (`added_collected == added_passed + added_skipped`).
- Identifiers in a request body must have the real shape before the lookup sees them (AMC run 55: a 32-hex unknown id got 422 from request validation; real ids are 36-character dashed UUIDs). A 422 is not a measured refusal.
- Do not chain a test run after an Edit in the same step: if the Edit fails ("file modified since read") the run repeats the old code (run 55 wasted a 32-second lab run). Apply, read the Edit result, then run.
- `c.pipe()` appends into the LAST cell of a table row; on the ledger's section-7 item row that is the status cell (`| IN_PROGRESS |`). Use `c.tail(prefix, "| IN_PROGRESS", "; sentence | IN_PROGRESS")` so the sentence lands in the description cell.
- `words()` for Vietnamese run numbers needs «lăm» for units of 5 (55 → «năm mươi lăm»); the run-53 helper produced «năm mươi năm» and tripped its own assertion.
- After a run finishes, the plain `until grep -q "pytest exit="` foreground loop is what waits for the 8-minute default suite without ending the turn with the lock held.

- A positive control is not always "the same request with a fresh id": on the Landing-form route a new request from the same visit is a duplicate lead (409; the lead id is derived from `[landing-form, pid, visit_id]`), so the control was a replay of the flow's original form. Read how the system derives the record id before choosing the control (run 56, one lab run lost; ledger lesson 91).
- Fixture `start()` in `tests/test_video_storyboard.py` cannot run twice for one customer (its business profile already exists → 409); reuse the second customer's world the flow already built (`run_connected_distribution(lab, 2, handles=world)` → `world["other_world"]`). Publishing the registry and activating the policy again for another customer's campaign are accepted.
- The time label that other scripts (memory updater) must match comes from the written ledger row, read back by script — not from the dry-run preview (run 56: preview 22:17, real write 22:18).
- A select wrapped in its label gets an accessible name that includes its option texts: an option «Cả khách hàng» made `get_by_label("Khách hàng")` match two selects and Playwright stopped in strict mode (run 72, one journey attempt). Name options so that no option text contains another label's words.
- In a journey with several parties every successful action re-reads the list, so the step «an action on what the page still shows is refused» must come right after the other party's change and before any action on that page; after reordering steps, assign the locator of a reopened page again (run 72: six attempts lost on step order and a stale locator variable; `for block in locator` needs `.all()` in the Python API).
- Read the handoff's requirements as end-state reads: «the contact reads each revision» only showed that the page listed old revisions without their text when the journey demanded the text of an old revision at its last step (run 72, a page defect).

Related: [[derive-counters-and-silent-checks]], [[mutation-specs-compile-and-keep-logs]], [[amc-rls-writes-and-db-policy-tests]].

Clauses moved from the index line on 2026-12-17:
- take swap anchors from the written ledger, not the preview
- register every printed number with `c.fact`
- two `api`-fixture tests add four collected variants
- a wrapped select's accessible name includes its option texts, and a «stale action refused» step must follow the other party's change (run 72)
- run 120: new controls go outside scopes that old journeys count (exact button lists, substring labels)
- audit every new page state at three widths, light and dark
- grep each literal a closing tool looks for in the page

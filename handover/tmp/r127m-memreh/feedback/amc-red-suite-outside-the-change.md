---
name: amc-red-suite-outside-the-change
description: AMC loop — when the default suite goes red in a file the run did
  not touch, do not re-run until green; reproduce the boundary condition
  deterministically, fix the root, run the whole suite again and record both
  runs; also assert that compared lists are not empty
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

When the AMC default suite goes red in a file the run did not touch, do not simply re-run until it is green.

**Why:** in run 60 (2026-12-13) the first default run failed `tests/test_auto_lab.py::test_run_status_prints_the_lock_line_even_when_the_listing_cannot_be_read` with `age=-1 minutes`: `run-status` in `scripts/auto_lab.py` computed the lock age from the file mtime with floor division, and a freshly written file on Windows can carry an mtime a few milliseconds ahead of the process clock. Re-running would have hidden a flake that makes the "0 errors" floor unreliable.

**How to apply:**
- Read the failing assertion and both sides of the code first; say plainly that the failure is or is not related to the run's own change.
- Reproduce it with a deterministic regression test that forces the boundary (here: `os.utime` setting the lock mtime 20 s ahead) — red before the fix, green after.
- Fix the root in the product/tool code (here: a `lock_age` helper clamped at zero), keep the original test unchanged, check ruff and `auto_runtime_lock.py check`.
- The closing library needs a clean tree for the default-suite log (`tree <commit> uncommitted=0`), so commit the fix and any finished record docs before the second full run; commit the rest of the records after.
- Record both runs in the ledger (journal row, floor row, measure row) with the cause; say in the report that the run ran long because of the re-run.
- `pytest_log` in `$W/tmp/run_close.py` returns no `failed` key — derive it from the summary line for a red log.
- Related habit from the same run: a comparison of two recorded lists passed vacuously when both were empty (with fixture `pool`, `Lab.drain()` dispatches nothing in a fresh lab unless the workers polled with `take()` within ten seconds). Always assert that the recorded items exist (names of the requests) before comparing them.

Second instance, run 90 (2026-12-14): the first default run (on the item commit `e13a8cf`, UI only) failed `tests/test_webhooks.py::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing[sqlite]` with 201 instead of 401. The test sends `int(time.time()) + 301` (whole-second stamp, truncated) while the receiver compares a fractional `datetime.now(timezone.utc)`: the stamp one second beyond the 300 s window is refused only while the check falls before the next whole second. A throwaway probe that pinned the module's `datetime` (subclass with a `now` classmethod via `monkeypatch.setattr(webhooks, "datetime", …)`) at stale+0.0 … +2.0 showed 401 below +1.0 and 201 from +1.0 — the deterministic reproduction. Fix was in the test only (`9f537d1`: `standing_clock(at)` helper, the six refusals and the inside stamp under `monkeypatch.context()`), committed separately, then the whole suite again on the clean tree and both runs recorded (journal, «Sàn test», a measure row, sheet field 11). Rule: any test that compares a truncated or whole-unit stamp against a clock with finer resolution must pin the clock the code reads; a one-unit margin is not a margin.

Related: [[verify-controls-positive-side]], [[derive-counters-and-silent-checks]], [[amc-read-a-valid-caller-first]].

**Run 102 (2026-12-15):** the suite went red in an untouched file and the failure matched a risk already written in ledger section 11 (row «Trên máy có đồng hồ thô», open since run 01:19 on 12/12/2026, owner AD-54): the second meeting. Done under a long-held lock after a stall (so not the full rule): the test alone three times (3 passed), the floor kept (1232 / 758 / 474 / 43), the run recorded as «dưới sàn» in every row that speaks of the suite (floor row, test row, field 11, journal row, archive measure row), the risk row updated to «hai lần», and the root fix made the first work of the next run under AD-54 (sheet before code, fingerprint, lab, the whole suite again, both runs recorded). NOT done: a rerun to get green (it would hide the defect). Also: pytest printed the fixture accounts with their random passwords in the header of the failed test (`--tb=short` avoids that header; the evidence copy withheld them, the guard of the evidence tool caught it). Refinement of the rule: a red that matches a recorded risk is recorded and its root fix scheduled as the next run's first work; a red that matches nothing gets the full rule (reproduce, fix, rerun, record both runs) in the same run when the lock is young. Related: [[amc-schedule-arrivals-stall-a-running-turn]].

Clauses moved from the index line on 2026-12-17:
- assert compared lists are not empty (`Lab.drain()` needs a worker poll first)

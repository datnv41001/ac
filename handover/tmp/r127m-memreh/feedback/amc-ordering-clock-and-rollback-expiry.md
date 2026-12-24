---
name: amc-ordering-clock-and-rollback-expiry
description: AMC run 79 (closing AD-56) — a list ordered by a stamp then a
  random id swaps neighbours when the clock moves in steps; after `rollback()`
  ORM objects are expired and the fresh transaction has lost its
  transaction-scoped proof (500 on PostgreSQL); re-run the item's own journey
  before closing; lessons go through `c.lesson` inside the records write, never
  after the release
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Run 79 (2026-12-14, closing AD-56) found two real defects of the webhook receiver only because the browser journey was run again at the head of the closing run (1 failed: two neighbouring events swapped) — the item had been green in runs 77 and 78. These are my own findings and rules drawn from them; nobody asked for them.

1. **Ordering under a coarse clock.** `order_by(created_at, id)` is not the order of arrival when the clock moves in steps: `utcnow()` on this machine gave 57 distinct values in 834429 calls in 0.2 s (median step 2.0 ms, largest 10.1 ms), so two HTTP deliveries in a row can share a stamp and the random id decides. Measure the clock (model `$W/tmp/r79_clock.py`) before claiming an order; to keep arrival order, stamp each row after the newest one of its scope (`max(created_at)` of that endpoint) and pin clock and ids in the regression test so that the red reproduces (give the later row the smaller id).
2. **Expired objects after rollback.** In an `except IntegrityError` branch the code read `endpoint.id` after `db.rollback()`: the object is expired, the read is a new SELECT, and the new transaction has lost its transaction-scoped settings (`set_config(..., true)` and the signed proof) — on PostgreSQL with RLS the row is invisible (`ObjectDeletedError`) and the server answers 500. Read into plain locals every value needed after the write, before the write; read the answer before `commit()`. Test such a branch by writing the rival through another connection at the moment the lookup has passed and the insert has not run (a patched `webhooks.clock` is read exactly there); SQLite locks the file instead, so the test is PostgreSQL only.
3. **A lab database keeps its rows between runs.** A regression test that pins constant ids meets the rows its own earlier red run left behind (duplicate primary key) — use a random prefix per run; `ids.pop(0)` empties the list, so keep the expected ids apart from it.

**Why:** both defects were invisible to the item's own green runs; one depends on the clock resolution of the machine, the other on a branch that only PostgreSQL reaches. Finding them at the closing run cost far less than shipping them.

**How to apply:** before closing an item, run its journey and its test file again on both branches even when nothing changed. Write the sheet's field 10 BEFORE each code change (a `Closing` with its own tag, trusting the numbers the sheet already carries — `$W/tmp/r79_sheet.py`), then red run, change, `auto_runtime_lock.py check` and `append --reason`, green runs. Lessons for the project file go through `c.lesson` in the records write BEFORE the release: `r72_guard.py` requires the ledger and the archive among the changed files, so a lessons-only write after the release is refused (run 79 left two drafted lessons in `$W/tmp/r79_lessons.py` for the next records write). Count the phrases of a closing preview with a script (`$W/tmp/r79_check.py`: it caught a count taken before the run instead of after it). When the head of the «Sàn test» row is rewritten, keep the «Trước đó, lượt …» chain by repeating the floor of the run before (run 79 dropped the floor of run 78 from it; the number is still in archive part D).

**Run 102 (2026-12-15): the same family is still open elsewhere.** The default suite went red in `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` (got `['approved', 'comment']`, expected `['comment', 'approved']`): the review history of AD-54 sorts same-stamp events by a random id — the risk row «Trên máy có đồng hồ thô» of ledger section 11 (first met at run 01:19 on 12/12/2026). It passes alone; the floor stayed 758 and the run was recorded as «dưới sàn», not rerun. The root fix (rule 1 above: stamp after the newest of the scope or a per-review sequence; pin clock and ids) is the first work of run 103 under `AD-54`, before more page work — the decision is mine, made on the priority order (a functional error ranks before UX).

Related: [[amc-new-table-sqlite-vs-postgres]], [[amc-red-suite-outside-the-change]], [[amc-closing-library-gotchas]], [[amc-browser-journey-import-file-client-fixture]].

Clauses moved from the index line on 2026-12-17:
- after `rollback()` ORM objects are expired and the new transaction lost its proof (500 on PostgreSQL) — keep values in locals, read the answer before commit, inject the rival through a patched clock
- constant pinned ids meet rows left in the lab
- re-run the item's own journey before closing
- lessons only through `c.lesson` before the release
- keep the «Trước đó» chain of «Sàn test»
- run 102: the review history of AD-54 still has the defect (risk row of section 11) — root fix is the first work of run 103

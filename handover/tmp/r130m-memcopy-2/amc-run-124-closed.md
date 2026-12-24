---
name: amc-run-124-closed
description: AMC run 124 (AD-59j) CLOSED 2026-12-17 20:47 — the note of a refund
  decision is kept on the refund row (migration 005, billing line [1..5],
  fingerprint 2d202fae656d no. 222); commits, numbers, the order change against
  the handoff of run 123, what run 125 does
metadata:
  node_type: memory
  type: project
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Run 124 (label `AD-59j`, item `AD-59`, still IN_PROGRESS) closed on 2026-12-17: lock 20:31:30 → released 20:47:13 (943 s). Commits on local `main`: sheet `f338289` (fields 8, 9, 11 before the code), item `2fb45c4` (7 item files + the lock record; +220/−12), records `3ac49c4` (ledger 21 lines, archive +6, lesson 172). HEAD `3ac49c4`, tree clean, backup = HEAD.

What it does: `note` of `POST /refunds/<refund_id>/decide` was accepted and dropped (found by the ledger read of run 123). Now kept on `billing_refunds.decision_note` by `migrations/billing/005_refund_note.sql` (`CREATE OR REPLACE` of `billing_refund_step` — the note is fixed once the refund left «requested» — and of `refund_decide`; billing line `[1, 2, 3, 4, 5]`), returned in `refund_view` (`decision_note`), carried in the audit event (`note`), SQLite mirror in `GUARDS`. Optional as before; the page does NOT show it yet; «a rejection needs a note» stays open.

Order change (a decision row in archive part B and field 15 say it): the note was fixed BEFORE the `except` mutations of part three, because the fix changes the very route (`decide_refund`) the mutations would measure.

Numbers (all from logs): fingerprint `2d202fae656d614d6e3189124c26a2fbcfecff7467e1b67177b6ae666665d256`, record no. 222 (equal to the clone's); the migrate under the lock APPLIED 005 on the real lab → `billing_versions [1, 2, 3, 4, 5]`; targeted SQLite 39 passed / 45 skipped (36.05 s); lab arm 84 passed (104.47 s); ruff clean; default suite on `2fb45c4`: 795 passed, 518 skipped, 43 subtests, 1313 collected (604.32 s) → floor 1313/795/518/43 (was 1310/794/516/43); counters `124 122 2 45 1 25 62 25`; spot check 43 ok, six seeds red; token scan clean (256 457 files); evidence `evidence/AD-59/*-124*`, `agent-124-{read,records}.txt`, `closing-facts-124.json`.

Agents: the first reader and the first code agent died on the 5-hour usage limit at 19:11 (reset 19:43:33; totalTokens null); the main session wrote the code itself; a second reader (5 781 904 tokens, 79 tool uses) and a records agent (14 674 385 tokens, 90 tool uses) ran after the reset and finished before the lock. The reader found two rows to repair (the risk row of section 11 called three lockless arrivals «của lượt 122» — they came before run 122; «Kiểm thử» had one closing parenthesis too many); both repaired in `3ac49c4`. The records agent's texts were written before the reader finished and said the read was not done — patched by the main session before the lock (`tmp/r124m_patch_records1/2/3.py`, rehearsals 2–5).

**Why:** the next arrival must not redo run 124 and must start from its real state.

**How to apply:** run 125 = the `except` mutations of the routes of part three, measured on the changed `decide_refund` route (models: runs 118 and 121 — in-memory mutation, each attempt its own log), then the fixed acceptance journeys of parts two and three, then `docs/BILLING-OPERATIONS.md`; a later page run shows the note of a decision (`app/static/billing-desk.js`, `tests/browser_billing.py`, model `tmp/r120.py`). Review 8 no. 16 and rà 32 no. 4 both at the head of run 131. The «Chỉ báo, chưa sửa» list is carried in «Lượt trước» (seven doubled closing sentences in «Việc kế», the end of stage four, the PostgreSQL rule sentence, field 6 without a page sentence for part two, ten malformed blocker rows, «mục tiêu SQLite»; new: the journal row of run 123 says «4 hành trình … (4 đạt, …)»). G-7 to G-10 still wait for the owner. Related: [[amc-run-123-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-run-preparation-pitfalls]], [[feedback/amc-read-the-preview-not-only-the-lint]].

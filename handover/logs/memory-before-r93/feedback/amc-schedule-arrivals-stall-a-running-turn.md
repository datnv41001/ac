---
name: amc-schedule-arrivals-stall-a-running-turn
description: AMC — a scheduled activation arriving while a run's turn is still
  working can stall that turn for most of an hour while the run lock keeps
  aging; read `date` after taking the lock and before each write, and close
  early when the clock has jumped
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

In the AMC automation loop (one conversation, a prompt every 15 minutes, a run lock with a two-hour limit) the work of a run can stand still without any error: in run 71 (2026-12-13) the lock was taken at 12:09, the ledger was read, and the next tool call of the same turn only ran at 13:09:58, after three scheduled prompts had been appended to the conversation. The lock had aged 62 minutes with no work done. A lock older than two hours makes the next activation report «BLOCKED — khóa cũ cần xác nhận thu hồi» and the loop waits for the owner, so the run was closed as «had the lock, no verified result» instead of starting the page work. This is my own reading of one event; the cause inside the scheduler is not known to me.

Rules that follow:
- Run `date` right after `run-begin` returns 0, before each write to the repo or the ledger, and before starting a change that touches several files. Keep the last reading in mind.
- If the clock has jumped by more than about thirty minutes since the previous reading, do not start a multi-file change: write the records (counters: lock +1, failed +1 when nothing verifiable was produced), commit, release the lock with the run's own token.
- `run_guard.py` accepts only runs with progress; a run without a verified result is checked by `$W/tmp/r71_guard_failed.py` (same checks, the failed count as an argument). Do not edit `run_guard.py` in the run it would judge.
- Reading the ledger in full with a read-only subagent costs about three minutes; do it right after the lock, and take the template files in the same step.

**Why:** a stale lock stops the whole loop until a person confirms it, which costs more than one run without progress.

**How to apply:** at the head of every run, after the lock: `date`; before the first edit: `date`; if the item needs more than one file and less than about forty minutes remain before the two-hour mark, close the run instead.

**Added in runs 74 and 75 (2026-12-13): a schedule that reports itself paused while runs still arrive.** `automation_check.py` printed `enabled: 0 | status: paused` at the head of both runs, although run 74 was activated (after a gap of 344 minutes with no run) and run 75 opened ten minutes after run 74 released its lock. The prompt still read IDENTICAL and the ledger's status line said ĐANG CHẠY, so the runs went on. What to do: record it on the «Lịch» row, name it in the report, never create or change a schedule; the ledger's section 10 already holds the owner's row «Bật lại lịch tự động trên trang Automations», so the fix belongs to the owner. Do not read `enabled: 0` as "no run will come", and do not read a long gap as a stall of the turn. Related: [[amc-project-location-and-env-caveats]], [[amc-closing-library-gotchas]].

**Added in run 90 (2026-12-14, corrected after its release): activations that arrive while MY OWN earlier run still holds the lock.** I had ended a turn with the lock held (run 90, taken 08:32) to wait for the default suite running in the background; two scheduled prompts then arrived as new user messages (09:30:31 and 09:33:07). Handling that matched the rules and run 88: check `$W/lab/RUN.lock` age read-only (file mtime, no `run-status`, no token printed), append `<ISO time> BUSY <item>` to `$W/logs/run-tally.log`, reply with exactly `đang có lượt khác` and nothing else. What I had assumed did NOT hold: the background task's completion notifications did not re-invoke the session by themselves — they were only delivered together with the next activation, and the lock sat idle from 09:29 to 09:33 (60 minutes old at that point; the run closed at 78 minutes, limit 120). So when the lock is mine and a later activation finds me: answer it per rule, but resume the closing in that same turn if the owed work can proceed (the suite verdict was already on disk); never end a turn with the lock held just to wait. To wait for a background suite, use a foreground until-loop of short sleeps (`until grep -q "^ended " log; do sleep 10; done`, timeout 600000 ms) and keep preparing the closing scripts meanwhile. The run that holds the lock folds the BUSY lines in its closing (`c.tally_folded()` asserts line count == `run-tally.folded`): no-lock counter = previous + unfolded lines (run 90: 15 + 2 = 17), rewrite `.folded` at the real write, and update the same number in the check, seed, spotcheck and memory scripts. My own observation.

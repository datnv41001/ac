---
name: amc-lockless-run-tally
description: AMC — a run that ends without a lock consumes no run number; it adds
  one BLOCKED/BUSY line to logs/run-tally.log plus a note, the next closing folds
  it into the «không có khóa» counter, and the review / rà 32 targets do not move
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Rule of the ledger (line under the counters of section 0 and the «Review quản trị» paragraph of section 5): a run without a lock cannot edit the ledger, so before it ends it adds exactly one line to `$W/logs/run-tally.log` (`<ISO time> BUSY|BLOCKED <item code>`); the next run with a lock counts the lines after `$W/logs/run-tally.folded`, adds them to the «không có khóa» counter and writes the new folded number.

Learned in AMC run 122 (2026-12-16, ended lockless because the Docker engine was down):

- My own summary and memory said «the next arrival is run 123» — wrong. A lockless run consumes **no run number**: the counters table says each run updates exactly one kind, and the next lock-taking run is still 122. Check the rule by command before relabelling tools.
- The next review and the next rà 32 do **not** move for a lockless run: the closing library derives the review target from the counters (`run + (8 − counted since review)`). A rehearsal that shifted 123/131 to 124/132 was refused in the dry run.
- Read the unfolded count **before** the write: the real write folds the lines, so a guard reading the count afterwards sees 0.
- Every tool that asserts the six counters must follow the facts file (`27 + facts["tally_delta"]`): r122_c.sh's guard line, the spot check, the messages, evidence and title tools each had the list hard-coded and failed one after another in three rehearsals.
- The closing needs a cause for each unfolded line: each lockless run leaves a note (`$W/tmp/r122-lockless.json`, written by `tmp/r122m_locknote.py <WM> --real "<line>" - BLOCKED "<cause>"`, the time derived from the line); the closing quotes every line in one sentence of the journal row and «Lượt trước».
- The records rehearsal copies the REAL tally log into its workspace, so once a lockless arrival exists it must also copy the real notes file (`tmp/r122m_patch_reh.py` did that for the run-122 runners) — otherwise the dry run refuses on «every unfolded tally line needs one note».
- Each new lockless arrival makes the rehearsal inputs change: re-run the plain rehearsal with the real lines before trusting the closing (run 122: done for two lines, finished mode).
- Arrivals in a stop state are tallied too, with one SHORT shared cause; the closing groups equal causes into one bracket (times together, `r122m_patch_records4.py`), rehearsed with four real + two synthetic lines (`tmp/r122m-rehlock2-finished-9-real.log`). Split that sentence on `; (?=\d\d:\d\d ngày )` — a cause may itself contain «; » (`r122m_show6.py`).
- Confirmed at the closing of run 122 (17/12/2026): 18 unfolded lines (3 environment errors + 15 stop-state arrivals) were folded at once into two brackets by cause, guard `27 + 18 = 45`; the run kept its number and label although its first arrival was a day earlier. After that closing the post-release token scan (`r52_token_scan.py`) reads every file under `tmp`, rehearsal clones included — run 122's scan read 180,194 files in 19 minutes with 43 `rN-records-clone-*` dirs of earlier runs still there: budget that time (or clean old clones with the owner's OK), never assume the tool hung.

Arrivals that come while a run of the SAME session is still in its own preparation or post-release phase (run 129: 08:12 during preparation, 08:32 during the token scan after the release) were used to continue that run: read-only checks only, no lock, NO tally line, and the final report states this as an assumption (my interpretation, not an owner ruling). A lock-free scan can take an hour, so expect such arrivals after every closing while tmp holds rehearsal clones.

**Why:** a lockless run is rare; without this the next closing either goes red on the counter assert or writes wrong numbers into the protected counters.
**How to apply:** when a run ends without a lock, add the tally line and the note as the last step; when writing a closing tool for a run preceded by lockless ones, rehearse the variant with an extra tally line in the rehearsal workspace (`tmp/r122m_rehrun_lockless.sh` is the model). Related: [[amc-run-122-closed]], [[amc-stop-state-resume-signals]], [[amc-closing-library-gotchas]].

Clauses moved from the index line on 2026-12-17:
- the next closing folds it into the «không có khóa» counter (TALLY_DELTA), while the review / rà 32 targets do NOT move (the closing library derives them from the counters)
- read the unfolded count BEFORE the write
- every tool that asserts the six counters must follow the facts file

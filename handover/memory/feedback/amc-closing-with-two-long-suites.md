---
name: amc-closing-with-two-long-suites
description: AMC closing that needs the full PostgreSQL suite and the browser
  journeys — split it into a measurement run and a writing run; journeys are
  outside the default suite and need their own lab arm
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Run 113 (2026-12-15, AD-60) took the lock and then ran the full PostgreSQL suite (about an hour under load) and the browser journeys under it; a closing with documents, DONE row and sheet move could not be written and rehearsed in time, so the run became a measurement run (AD-60 stayed IN_PROGRESS, the writing run followed).

**Why:** the lock was held for more than an hour and a half by test runs alone; the two arms were designed while the first was already running, which cost time twice (a preliminary run without the lab env had to be thrown away).

**How to apply (my reading of run 113; check the ledger rows «Bộ đầy đủ có PostgreSQL» and «Sàn test» for the measured numbers):**
- Plan two runs: a measurement run (both arms under the lock, nothing else) and a writing run (documents, DONE, sheet to archive part E) that reuses the measurements when the code tree is unchanged. Write the closing script of the measurement run while the suites run (`--dry --provisional` reads placeholder numbers to test every anchor before the suites end).
- The default suite does NOT collect `tests/browser_*.py` (AD-38). Of 45 journey files, 8 read `AMC_BROWSER_TEST_URL` at import and only run against a live server in CI; the other 37 collect 56 tests.
- Journeys that need the lab (`postgres_api()`) are RED, not skipped, without the lab env: run the journey arm with the lab env sourced and `AMC_TEST_PG=1`, in ONE sequential process AFTER the PostgreSQL suite (both touch the lab database). Chain the second arm to the exit file of the first (`until [ -f <exit file> ]; do sleep 5; done`) so no minute is lost.
- Do not run four parallel shards as the measurement: a journey failed there and the same journey also failed once in three runs alone (billing, step 4: the stale page's change was accepted) — the parallel run only adds noise; run sequentially and classify a red by running its file alone.
- Journeys write `knowledge-browser-evidence/` into the repository root (not ignored): run `git status` after journeys and move the folder out before the records commit.
- Run the PostgreSQL suite with `--tb=short -rs`; with `-q` alone the skip places stay unnamed (run 113 forgot this) and long tracebacks land in the log.
- Name a failure while the suite runs: map progress characters to the collected ids (`$W/tmp/r113_progress.py <log> <collect-only output>`); keep the list of known failures (AD-44: three tests) to tell new from known at once.

**Run 114 (2026-12-15), the writing run:** the lock was held 58 seconds (22:20:30 to 22:21:28). Part A took the lock, patched the three documents by script, checked them by command (names and statements, before and after the item commit), committed them and ran the dry run; part B ran the pre-write checks, the real write, the shape check, the guard, the records commit, the backup and the release. Everything, part B included, was rehearsed before the lock on a `git clone --shared` with a temporary W whose logs carry the real names. The rehearsal caught a `KeyError` of the messages tool (a `Counter` tally loses the keys that fall to zero when an item closes), two wrong needles of the spot check, and the guard's rule that the archive only gains lines: the planned repair of a committed journal row became an erratum row. Rules: (1) read `$W/tmp/r72_guard.py` before planning any edit of the archive — a changed or removed archive line fails the guard (`numstat` must start with «0 removed»), so a malformed committed row gets an erratum row right below it (`c.journal` twice: the erratum first, the run's row second) and its repair goes on the owner's list; (2) rehearse part B too, not only the dry run: the rehearsal needs a masked lock copy, the model files, a run-begin record with a fictitious hex token, `rNNN-dry-final.out` and a reading file newer than the preview — both again before each rerun, because a real write rewrites the preview; (3) count the cells of every new row of the journal, decision and measurement tables in the spot check (`$W/tmp/r114_shapes.py`); (4) reading the printed lines of the documents found three stale sentences outside the first edit list — read the whole changed line, not only the edit. My own observation of one run.

Related: [[amc-rehearse-before-lock]], [[amc-schedule-arrivals-stall-a-running-turn]], [[feedback-amc-browser-journey-import-file-client-fixture]].

Clauses moved from the index line on 2026-12-17:
- journeys are outside the default suite
- run 114 (the writing run): rehearse part B too, the guard lets the archive only gain lines (an erratum row, never an edit) (8 of 45 files need a live server) and need their own lab arm after the PostgreSQL suite
- check `git status` after journeys
- run the PostgreSQL suite with `--tb=short -rs`

Run 128 (18/12/2026), the measurement of the closing of AD-59: everything was ready BEFORE the lock — the two arm scripts (arm 2 chained to the exit file of arm 1), the collect lists that name a skip or a failure by its position, the closing chain rehearsed in three variants — and the lock was held 3902 s (65 min 2 s) by the two arms alone (arm 1 3022 s, arm 2 about 694,26 s): above the sixty-minute guideline, carried by the precedent of run 113, with an abort rule written down before the lock (arm 1 stopped at 95 minutes: touch the abort file FIRST so arm 2 never starts, then kill the PID file; release before 110). The arm scripts write a PID file, an exit file and a `.times` file; a read-only progress tool (`tmp/r128m_progress.py`) prints the lock age and the progress of both arms between two waits. My reading (main session): a two-arm measurement is the only case where holding the lock past sixty minutes is justified by test time alone — the rule is still to stop at sixty minutes in a consistent state when WORK remains, and here nothing but waiting remained.

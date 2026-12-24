---
name: derive-counters-and-silent-checks
description: In scripted record-keeping (AMC loop closings), derive counters and
  incremented figures by script from the previous record instead of typing them,
  and treat a check tool that printed nothing as not run
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Counters, running totals and "previous + 1" figures that go into a record must be read by script from the previous committed record and incremented, never typed into a generator or passed by hand to a checker. A checker that receives the same hand-typed number as its expectation cannot catch the error.

**Why:** In AMC run 43 (2026-12-12) the ledger counter «lượt có tiến triển từ lần rà 32 gần nhất» was written as 9 after run 43 (the value after run 42; correct was 10) because `spec["counters"]` was typed and the old number was copied; `run_guard.py` was given the same wrong number and passed. I noticed it only while updating memory; the fix needed a second lock, a correction commit (`b911835`) and lesson 78. Same run: `doc_shape_check.py` and `doc_eol_check.py` were called without their file arguments, printed nothing, and exit 0 looked like success until I checked the empty logs.

**How to apply:**
- In every closing or record script, compute counters from the previous records commit (read the row, add one) and pass the derived values to the guard; compare against the row's history when in doubt.
- A check tool with no output is not a check: confirm the tool printed a summary line for each file (pass the file names) before counting it as passed.
- Keep an index/pointer line in checkers in sync: a check designed for one shape (guard asserts the archive changed) does not fit a correction commit — use a check that compares against the records commit instead.
- Cumulative figures in a record (e.g. "routes closed by reason") must be derived as previous total + this run's delta, not from this run's group alone: AMC run 44's first dry-run preview said «0 thao tác đóng bằng lý do» where the cumulative value was 2; caught only by reading the preview, the scan cannot see it. Add a guard assert on the derived tuple.
- Read the dry-run preview for meaning, not just for numbers: the same preview had a clause repeated in one brief field (a shared text block already contained the breakdown).
- Do not state a derived figure from a pytest progress line read by eye: in AMC run 47 I read `.s.s` as "2 passed, 2 skipped because the PostgreSQL variants run later", told the user skips would not rise and wrote that into the closing spec; the summary line was right there (order is [sqlite], [postgres] per test, so a two-function file is +2 passed, +2 skipped). Quote the summary line, and keep typed expectations as assertions so the slip fails loudly (the same run: three typed slips in generator scripts were caught by asserts, and a dry-run cell check caught a sheet row with 7 pipes instead of 5).
- Hand-typed references fail the same way as hand-typed numbers: in AMC run 50 (2026-12-12, review closing script) six dry runs failed on a fact registered but not stored under a name, a library helper's return shape (`Closing.automation()` returns `{'app': …}`; `c.fact(...)` must be assigned), a constant used before its definition, a memory-script anchor typed from recall, and numbers printed through `num()` as «1 070» / «474,3» where the ledger writes «1070» / «474,26». Store helper results in names, read every value from the stored dict, copy anchors from the file, and keep the asserts so these fail loudly before writing.
- Read the preview for classification errors too: a glob over "mutation" log names counted a generator's spec listing as a broken pytest run; the claim was corrected only because the preview sentence was checked against the log tail.
- Never estimate elapsed time in a long run: in run 50 I believed it was about 20:18 when `date` said 19:36, and nearly dropped planned work. Run `date` when deciding how much more to do.
- A wait loop prints its `date` BEFORE waiting: in run 51 that made a 470 s suite look finished in 286 s; read file mtimes when a duration looks impossible.
- Run 51 (2026-12-12, first closing script on `Closing` for a test run, `$W/tmp/r51.py`): nine dry runs, five unclean — a typed collected count (1077 for 1081: new tests add their SQLite and PostgreSQL variants), `c.pytest_log()` returning no `failed` key and the seconds as a string, the backup still holding the previous records commit; four wording slips (doubled word, result stated twice, stale tool note, misread floor row whose single comparison sentence belongs to the latest run) were caught only by reading the preview. Compute every count from the log, and keep typed expectations only as asserts.
- Related: [[never-hand-transcribe-hashes]], [[mutation-specs-compile-and-keep-logs]], [[amc-project-location-and-env-caveats]].

Run 108: the first draft of a module document took step times from another run's numbers (32 to 281 ms for 94 to 218 ms) and wrote execution routes as if they were absolute paths (they are declared relative to the router prefix and open with `/{brief_id}`). A check by script of every name and every number of the document against the code (`$W/tmp/r108_doccheck.py <repo> <W> <out>`) caught both before the commit: 196/226 names, then 220/228, then 228/228 with 17 statement checks.

Run 109: the expected default-suite numbers typed from head arithmetic were wrong twice (27 passed / 27 skipped for the two files, then 1236 collected); the real numbers are 26 / 28 and 1238: each test function of the two influence files collects two items (SQLite and lab), so two new functions add four items — derive the growth from the function count and the parametrization by command (`-rs` for the skipped items), never from a guess, and let the closing script compute the floor from the measured log.

Run 110: a run NUMBER typed as arithmetic in a closing script (`values[0] - 2` for the run that wrote the migration, then `- 1` when correcting it): the lint reported problems 0 and only reading the preview showed «lượt 107» in five rows; derive a run number by a Git lookup (`git log --format=%h -1 --grep='^AD-60 run N records'`) and assert it against a known constant, as for the counters of section 0. A reader's claim about a schedule position («review 14 opens at 116») is checked the same way: read the counter from the records commit of each run — the review run itself has no progress (0 after it), so the window is seven runs with progress plus the review run.

Run 119: before writing «all N new tests come from the new file», count by command: `pytest --collect-only -q <file>` on the clone gave 13 for the new file (my mental count said 12, and I nearly rewrote the reason text for a delta that did not exist) and the inventory file added none. Sheet times come from Git (`git show -s --format=%ci <sheet commit>`): the records of run 116 had written the records time where the sheet time belongs.

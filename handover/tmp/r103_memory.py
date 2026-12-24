"""Run 103, the memory note: the head of the state bullet (the part before «Owner decisions still open:») is rebuilt for run 103;
the sentences that still hold (page plan, owed questions, hazards, closing models) are cut from the old head by their openings,
never retyped. The index line of MEMORY.md stays as it is.
Dry by default (writes r103-memory-dry.txt); --write applies.
Usage: r103_memory.py <memory dir> <W> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[3:]
NOTE = MEM / "amc-project-location-and-env-caveats.md"
MARK = "Owner decisions still open:"
note = NOTE.read_text(encoding="utf-8")
lines = note.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1, hits
old = lines[hits[0]]
assert old.startswith("- Current state after run 102 (15/12/2026 02:43, HEAD `3697ec6`;") and old.count(MARK) == 1
oldhead = old[:old.index(MARK)]
tail = old[old.index(MARK):]
assert " Standing hazards:" not in tail and "run 103" not in tail  # the standing hazards closed the head written at run 102


def between(text, start, end):
    """The sentence group that opens with `start`, up to the sentence group that opens with `end`."""
    assert text.count(start) == 1 and text.count(end) == 1, (start[:40], text.count(start), end[:40], text.count(end))
    i, j = text.index(start), text.index(end)
    assert i < j, (start[:30], end[:30])
    return text[i:j]


PAGE = between(oldhead, "THEN page part four (tasks", "Owed design question before the part-five UI")
assert PAGE.startswith("THEN ")  # the run and the lock code of that step are said by the new sentence
PAGE = PAGE[len("THEN "):]
OWED = between(oldhead, "Owed design question before the part-five UI", "Review findings to carry:")
FINDINGS = between(oldhead, "Review findings to carry:", "Page hazards found in runs 100 to 102")
PAGEHAZ = between(oldhead, "Page hazards found in runs 100 to 102", "EVIDENCE FOLDER OF AD-60 IS SHARED")
SHARED = between(oldhead, "EVIDENCE FOLDER OF AD-60 IS SHARED", "BEFORE THE RECORDS WRITE of a run")
TRACE = between(oldhead, "Run the default suite with tracebacks short", "CLOSING A RUN:")
CLOSING = between(oldhead, "CLOSING A RUN:", "Standing hazards: never leave")
a = "`r102.py` (a run that adds the next part of a page"
assert CLOSING.count(a) == 1
CLOSING = CLOSING.replace(a, "`r103.py` (root fix of a recorded risk with a deterministic regression test: the sheet opened late, a new floor, a new "
                           "fingerprint, two suite runs), " + a)
b = "`r102_evidence.py`, `r102_hash_flow.py`; release:"
assert CLOSING.count(b) == 1
CLOSING = CLOSING.replace(b, "`r102_evidence.py`, `r102_hash_flow.py`, and their run-103 copies `r103_labels.py`, `r103_receipt.py`, `r103_spotcheck.py`, "
                           "`r103_evidence.py`, `r103_hash_flow.py` (a NEW evidence folder needs an empty `tools-sha256.txt` before the first hash run); release:")

HEAD = (
    "- Current state after run 103 (15/12/2026 03:32, HEAD `2b99a1a`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 103 (`AD-54a`, item `AD-54`) FIXED THE ROOT of the coarse-clock ordering of the review history: `append()` in `app/delivery.py` stamps a new "
    "review entry through `next_entry_stamp(db, review)` (later than the newest entry of its review: the later of the clock and «newest + 1 µs»; on PostgreSQL "
    "`pg_advisory_xact_lock(hashtextextended('review_entries:' || id, 54054))` first); no column, no migration. Deterministic regression test "
    "`tests/test_review_lifecycle.py::test_history_keeps_the_order_of_events_that_share_one_clock_tick` (frozen clock, descending ids; red on the old code: "
    "`At index 0 diff: ('approved', '') != ('comment', 'first')`; green on SQLite; the whole file on the PostgreSQL lab 17 passed because three tests of the file "
    "have only the postgres variant); one mutation in memory caught (the first mutant read the clock name of its own module and survived: a mutant reads names "
    "through the module under test); ruff clean; item commit `6dac3ab` (three files: `app/delivery.py`, `tests/test_review_lifecycle.py`, "
    "`migrations/registry-runtime.lock.json`), fingerprint `259476d9cfb0` (214 keys) appended BEFORE the lab migrate. "
    "DEFAULT SUITE run twice on clean trees in this run: before the fix on `3697ec6` 1232 collected, 758 passed, 474 skipped, 43 subtests (ended 03:19:42); "
    "after the fix on `6dac3ab` 1234 / 759 / 475 / 43, 0 failed (637,70 s, ended 03:31:14) = NEW FLOOR 1234 / 759 / 475 / 43; the test that was red at run 102 "
    "passed in both runs. "
    "PROCESS DEVIATION of this run: the 15-field sheet of AD-54 (section 8) was written AFTER the code commit (recorded in the opening line of the sheet, "
    "field 15 and lesson 151); sheet before code remains the rule. "
    "Records `2b99a1a` (ledger 27 rows changed and 7 new rows of the sheet; archive 6 lines: 1 journal row, 1 decision row, 1 fingerprint row in part D, 3 measure "
    "rows; lesson 151). Lock 03:04:49 -> 03:33:58 (29 minutes). The read-only agent read the whole ledger (501 wrapped lines; 1412834 tokens, 15 tool uses, 415 s). "
    "Spot check 47 ok (one check of mine failed first: the label cell «| Lượt trước |» was missing from my expected string). Evidence in a NEW folder "
    "`$W/evidence/AD-54/` (39 files in the hash listing, clean). "
    "Counters: 103 with the lock, 101 with progress, 2 failed (runs 71 and 98), 27 without the lock, 4 since review 12, 4 since ra 32 #3; next review 8 (#13) at "
    "the head of run 107, next ra 32 (#4) at the head of run 131 (each failed or lockless run moves them by one run). Items 62, DONE 23, OPEN 34, "
    "IN_PROGRESS 2 (AD-54, AD-60), BLOCKED-OWNER 3. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page part one (prospects) at `152d649`, part two "
    "(drafts) at `1843293`, part three (agreements) at `68762f4`, NO page for parts four and five, NO module doc. "
    "NEXT (run 104, lock `AD-54`): CLOSE AD-54 AT L3 (model `$W/tmp/r91.py`, a closing by verification): rerun `tests/test_review_lifecycle.py` on SQLite AND on the "
    "PostgreSQL lab (`AMC_TEST_PG=1`, the variables of `$W/lab/auto.env` loaded in a subshell, never printed), check each criterion of field 10 against the test "
    "file by command, write «Thách thức dành cho người phản biện» and the L level reached into the sheet, move the sheet to archive part E and the section 7 row to "
    "DONE; the code does not change, so the default suite is NOT rerun and the record says so. Out of scope of AD-54 (field 7): the list of reviews "
    "(`client_reviews`) is also ordered by `created_at` then `id`. THEN (run 105, lock `AD-60`) " + PAGE
    + OWED + FINDINGS + PAGEHAZ + SHARED
    + "BEFORE THE RECORDS WRITE of a run: print EVERY change of EVERY changed row of the dry-run preview and read it (`$W/tmp/r102_changes.py <repo> <preview> <out>`: "
    "common prefix and suffix cut, the middle printed whole when long; rows whose middle it shows only as passages are printed whole by "
    "`$W/tmp/r103_mids2.py <repo> <preview> <out> <row prefix>…`). The placeholder of `--dry --provisional` must START with the first line the closing script "
    "asserts (`tree <code> uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started `) with the PROVISIONAL marker after it in the same line; the real "
    "preview is then compared with the provisional one (only the write time, the suite end time and the suite seconds may differ). Three sentences of the "
    "provisional preview of run 103 were wrong and only reading found them: a claim of an uncommitted ledger while the suite ran on a clean tree, a test row that "
    "dropped the below-floor run of 102, a checkpoint that named `r103.py` a sheet-before-code model. "
    + TRACE + CLOSING
    + "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3` (pinned "
    "3.12.16 interpreter; Windows paths via `cygpath -m`), derive the counters of ledger section 0 by script, never type them; a scheduled activation can stall a "
    "running turn while the lock ages: when a stalled turn resumes after a long time, close short with the real measures and release, no new work; CronList of the "
    "session showed cronExpr `*/30` (a 30-minute cadence) while the prompt says 15 minutes (seen at run 103, not changed, reported to the owner); items 62, DONE 23. "
)
new = HEAD + tail
dry = [f"state bullet: {len(old)} -> {len(new)} chars (head {len(HEAD)}, carried tail {len(tail)})", HEAD, "----- carried tail (first 300): " + tail[:300]]
out = "\n".join(dry) + "\n"
if WRITE:
    lines[hits[0]] = new
    NOTE.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("memory written: state bullet", len(new), "chars")
else:
    Path(sys.argv[2]).write_text(out, encoding="utf-8", newline="\n")
    print("dry:", dry[0])

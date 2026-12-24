"""Run 113: append the clauses of this run to two feedback notes and update three lines of the memory index (exact anchors, asserted)."""
import sys
from pathlib import Path

M = Path(sys.argv[1])
got = M / "feedback" / "amc-closing-library-gotchas.md"
sched = M / "feedback" / "amc-schedule-arrivals-stall-a-running-turn.md"
index = M / "MEMORY.md"
GOTCHA = ("run 113: `c.journal(row)` does not count cells and neither do the guard or `doc_shape_check.py` (they count unterminated rows only), so a journal row with FIVE cells "
          "for six columns was committed and caught only by the spot check after the release -> the spot check of every run must count the cells of its new rows (a journal row has six "
          "cells, five « | »); a chain `a == b == c + d` compares `b` with `c + d` (a list plus an int: TypeError only on the real facts, the provisional placeholders hid it); `c.fact(...)` "
          "returns only ITS dict, so a number registered in a second `c.fact` call is not in the first dict (`KeyError: 'pg_new'` in three tools); `for line in text` iterates characters; "
          "with `-rs` alone pytest lists the skips only (no `FAILED` lines): name the failures by mapping the progress characters to the collected ids; the summary pattern must accept "
          "`N subtests passed`; after a replace_all that ate the indentation, read the lines and repair them, do not guess with sed\n")
SCHED = ("Run 113 (2026-12-15): the lock was taken at 13:58:00 and held 78 minutes 41 seconds by two test arms (the full PostgreSQL suite 64 minutes, the journeys 8 minutes after it), "
         "not by waiting on an agent; no stall happened while it was held. Rules: (1) a run that needs long suites is a measurement run: nothing else is written under that lock and the "
         "writing run comes next; (2) chain the second arm to the exit file of the first; (3) the reader may answer after the lock when it is started right before run-begin: say so in the "
         "record; (4) rehearse the parsing of REAL log shapes (summary lines, report flags) before the lock: the provisional dry run of run 113 could not see three faults of the script. "
         "My own observation of one run.\n")
for path, paragraph in ((got, GOTCHA), (sched, SCHED)):
    raw = path.read_text(encoding="utf-8")
    assert "run 113:" not in raw and "Run 113 (" not in raw, path.name
    eol = "\r\n" if "\r\n" in raw else "\n"
    body = raw.replace("\r\n", "\n")
    path.write_bytes((body.rstrip("\n") + "\n" + paragraph).replace("\n", eol).encode("utf-8"))
text = index.read_text(encoding="utf-8")
OLD_COUNT = "(per-run detail: 38 further clauses live in the topic file; 38 of them moved from the index on 2026-12-15)"
assert text.count(OLD_COUNT) == 1
text = text.replace(OLD_COUNT, "(per-run detail: 39 further clauses live in the topic file; 39 of them moved from the index on 2026-12-15)")
ANCHOR = "- [AMC read a valid caller first]"
assert text.count(ANCHOR) == 1 and "amc-closing-with-two-long-suites" not in text
NEW_LINE = ("- [AMC closing with two long suites](feedback/amc-closing-with-two-long-suites.md) — measurement run + writing run; journeys are outside the default suite (8 of 45 files need a live server) "
            "and need their own lab arm after the PostgreSQL suite; check `git status` after journeys; run the PostgreSQL suite with `--tb=short -rs`\n")
at = text.index(ANCHOR)
line_start = text.rfind("\n", 0, at) + 1
text = text[:line_start] + NEW_LINE + text[line_start:]
OLD_SCHED = "run 109: another session's video render slowed the suite to 38 min (79-minute hold, no stall)"
assert text.count(OLD_SCHED) == 1
text = text.replace(OLD_SCHED, OLD_SCHED + "; run 113: 78 minutes held by two test arms, no stall — a measurement run, the writing run comes next")
index.write_text(text, encoding="utf-8", newline="\n")
print("feedback notes appended; index updated:", len(text), "bytes")

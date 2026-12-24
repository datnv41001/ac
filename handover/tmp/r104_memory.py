"""Run 104, the memory note: the head of the state bullet (the part before «Owner decisions still open:») is rebuilt for run 104 from
files (Git, the labels, the agent metadata, the spot check); the sentences that still hold (page plan, owed questions, hazards,
closing models) are cut from the old head by their openings, never retyped. The index line of MEMORY.md stays as it is.
Dry by default (writes r104-memory-dry.txt); --write applies.
Usage: r104_memory.py <memory dir> <W> <repo> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W, repo = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
WRITE = "--write" in sys.argv[4:]
NOTE = MEM / "amc-project-location-and-env-caveats.md"
MARK = "Owner decisions still open:"
E = W / "evidence" / "AD-54"
note = NOTE.read_text(encoding="utf-8")
lines = note.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1, hits
old = lines[hits[0]]
assert old.startswith("- Current state after run 103 (15/12/2026 03:32, HEAD `2b99a1a`;") and old.count(MARK) == 1
oldhead = old[:old.index(MARK)]
tail = old[old.index(MARK):]
assert " Standing hazards:" not in tail and "run 104" not in tail  # the standing hazards closed the head written at run 103


def between(text, start, end):
    assert text.count(start) == 1 and text.count(end) == 1, (start[:40], text.count(start), end[:40], text.count(end))
    i, j = text.index(start), text.index(end)
    assert i < j, (start[:30], end[:30])
    return text[i:j]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


labels = dict(part.split("=", 1) for part in (E / "labels-104.txt").read_text(encoding="utf-8").strip().split("\n") if "=" in part)
REC = git("log", "-1", "--format=%h").strip()
assert git("log", "-1", "--format=%s").startswith("AD-54b (lượt 104)")
assert git("rev-parse", "--short", "HEAD~1").strip() == "2b99a1a"
spot = re.search(r"RESULT: spotcheck-104: (\d+) ok, (\d+) failed", (E / "spotcheck-104.txt").read_text(encoding="utf-8"))
assert spot and spot.group(2) == "0", spot and spot.group(0)
meta = json.loads((E / "agent-104-metadata.json").read_text(encoding="utf-8"))
TOKENS, USES, SECS = meta["totalTokens"], meta["totalToolUseCount"], round(meta["totalDurationMs"] / 1000)
facts = json.loads((E / "closing-facts-104.json").read_text(encoding="utf-8"))
NOLOCK = facts["counters_after"][3]

PAGE = between(oldhead, "page part four (tasks: add, reassign, finish) of `#/influence`", "Owed design question before the part-five UI")
OWED = between(oldhead, "Owed design question before the part-five UI", "Review findings to carry:")
FINDINGS = between(oldhead, "Review findings to carry:", "Page hazards found in runs 100 to 102")
PAGEHAZ = between(oldhead, "Page hazards found in runs 100 to 102", "EVIDENCE FOLDER OF AD-60 IS SHARED")
SHARED = between(oldhead, "EVIDENCE FOLDER OF AD-60 IS SHARED", "BEFORE THE RECORDS WRITE of a run:")
BEFORE = between(oldhead, "BEFORE THE RECORDS WRITE of a run:", "Run the default suite with tracebacks short")
TRACE = between(oldhead, "Run the default suite with tracebacks short", "CLOSING A RUN:")
CLOSING = between(oldhead, "CLOSING A RUN:", "Standing hazards: never leave")
a = "`r103.py` (root fix of a recorded risk"
assert CLOSING.count(a) == 1
CLOSING = CLOSING.replace(a, "`r104.py` (an item closed at L3 by verification without a code change: the test file rerun on SQLite and the lab, field 10 "
                           "cross-checked by command, the sheet moved to archive part E with «Kết quả» and «Thách thức dành cho người phản biện»; "
                           "the model of a closing right after a code run), " + a)

HEAD = (
    f"- Current state after run 104 (15/12/2026 {labels['AT']}, HEAD `{REC}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 104 (`AD-54b`, item `AD-54`) CLOSED AD-54 AT L3 IN LAB by verification, a records-only run: the code stays at `6dac3ab` (no commit of code, no fingerprint change: "
    "`259476d9cfb0`, 214 keys); `tests/test_review_lifecycle.py` rerun on the clean tree `2b99a1a`: SQLite 7 passed, 10 skipped; PostgreSQL lab 17 passed (the file collects 17 variants "
    "on both arms: three tests have the postgres variant only); field 10 cross-checked by command 15/15 (`$W/evidence/AD-54/crosscheck-104.txt`, tool `r104_crosscheck.py`); "
    "the default suite NOT rerun because the code did not change since the item commit (floor 1234 / 759 / 475 / 43 measured at run 103). The 15-field sheet (six fields grown "
    "at closing) moved from section 8 to archive part E with a closing paragraph, «Kết quả» and «Thách thức dành cho người phản biện» (six points: one model and one session; the "
    "PostgreSQL-only advisory-lock branch has no mutation and no concurrent-writer test; stamps drift a few microseconds; the regression test pins one case; the sheet was written "
    "after the code; `client_reviews` ordering out of scope); the section 7 row is DONE and the risk row of section 11 says closed. "
    f"Records `{REC}` (ledger 15 rows changed, none new; archive 25 new lines: 1 journal row, 1 decision row, 2 measure rows and the sheet block; lesson 152). "
    f"Lock 04:02:55 -> {labels['RELEASE']}. The read-only agent read the whole ledger (526 wrapped lines; {TOKENS} tokens, {USES} tool uses, {SECS} s). Spot check {spot.group(1)} ok. "
    f"Counters: 104 with the lock, 102 with progress, 2 failed (runs 71 and 98), {NOLOCK} without the lock, 5 since review 12, 5 since ra 32 #3; next review 8 (#13) at the head of "
    "run 107, next ra 32 (#4) at the head of run 131 (each failed or lockless run moves them by one run). Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page part one (prospects) at `152d649`, part two (drafts) at "
    "`1843293`, part three (agreements) at `68762f4`, NO page for parts four and five, NO module doc. "
    "NEXT (run 105, lock `AD-60`): sheet before code for anything that changes a sheet; " + PAGE
    + OWED + FINDINGS + PAGEHAZ + SHARED + BEFORE + TRACE + CLOSING
    + "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3` (pinned 3.12.16 "
    "interpreter; Windows paths via `cygpath -m`), derive the counters of ledger section 0 by script, never type them; a scheduled activation can stall a running turn while the "
    "lock ages: when a stalled turn resumes after a long time, close short with the real measures and release, no new work; CronList of the session showed cronExpr `*/30` (a "
    "30-minute cadence) while the prompt says 15 minutes (seen at run 103, not changed, reported to the owner); items 62, DONE 24. "
)
new = HEAD + tail
dry = [f"state bullet: {len(old)} -> {len(new)} chars (head {len(HEAD)}, carried tail {len(tail)})", HEAD, "----- carried tail (first 300): " + tail[:300]]
out = "\n".join(dry) + "\n"
if WRITE:
    lines[hits[0]] = new
    NOTE.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("memory written: state bullet", len(new), "chars")
else:
    (W / "tmp" / "r104-memory-dry.txt").write_text(out, encoding="utf-8", newline="\n")
    print("dry:", dry[0])

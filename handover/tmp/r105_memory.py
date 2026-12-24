"""Run 105, the memory note: the head of the state bullet (the part before «Owner decisions still open:») is rebuilt for run 105 from
files (Git, the labels, the agent metadata, the closing facts, the spot check when its file exists); the sentences that still hold
(owed questions, review findings, page hazards, the shared evidence folder, how to read a preview, closing models) are cut from the
old head by their openings, never retyped. The tail from «Owner decisions still open:» is carried unchanged. The index line of
MEMORY.md stays as it is. Dry by default (writes r105-memory-dry.txt); --write applies.
Usage: r105_memory.py <memory dir> <W> <repo> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W, repo = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
WRITE = "--write" in sys.argv[4:]
NOTE = MEM / "amc-project-location-and-env-caveats.md"
MARK = "Owner decisions still open:"
E = W / "evidence" / "AD-60"
note = NOTE.read_text(encoding="utf-8")
lines = note.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1, hits
old = lines[hits[0]]
assert old.startswith("- Current state after run 104 (15/12/2026 04:19, HEAD `37be710`;") and old.count(MARK) == 1
oldhead = old[:old.index(MARK)]
tail = old[old.index(MARK):]
assert " Standing hazards:" not in tail


def between(text, start, end):
    assert text.count(start) == 1 and text.count(end) == 1, (start[:40], text.count(start), end[:40], text.count(end))
    i, j = text.index(start), text.index(end)
    assert i < j, (start[:30], end[:30])
    return text[i:j]


def swap(text, a, b):
    assert text.count(a) == 1, (a[:50], text.count(a))
    return text.replace(a, b)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


labels = dict(part.split("=", 1) for part in (E / "labels-105.txt").read_text(encoding="utf-8").strip().split("\n") if "=" in part)
REC = git("log", "-1", "--format=%h").strip()
assert git("log", "-1", "--format=%s").startswith("AD-60 run 105 records")
assert git("rev-parse", "--short", "HEAD~1").strip() == "e7c2ee0"
facts = json.loads((E / "closing-facts-105.json").read_text(encoding="utf-8"))
NOLOCK = facts["counters_after"][3]
PROG, SINCE8, SINCE32 = facts["counters_after"][1], facts["counters_after"][4], facts["counters_after"][5]
FLOOR = facts["floor"]
AGENT = facts["agent"]
TOKENS, USES, SECS = AGENT["agent_tokens"], AGENT["agent_tool_uses"], AGENT["agent_seconds"]
G10, G11 = facts["grown"]["10"], facts["grown"]["11"]
spot_file = E / "spotcheck-105.txt"
spot = re.search(r"RESULT: spotcheck-105: (\d+) ok, (\d+) failed", spot_file.read_text(encoding="utf-8")) if spot_file.exists() else None
assert spot is None or spot.group(2) == "0", spot and spot.group(0)
SPOT = f"Spot check {spot.group(1)} ok. " if spot else ""

OWED = between(oldhead, "Owed design question before the part-five UI", "Review findings to carry:")
FINDINGS = between(oldhead, "Review findings to carry:", "Page hazards found in runs 100 to 102")
PAGEHAZ = between(oldhead, "Page hazards found in runs 100 to 102", "EVIDENCE FOLDER OF AD-60 IS SHARED")
SHARED = between(oldhead, "EVIDENCE FOLDER OF AD-60 IS SHARED", "BEFORE THE RECORDS WRITE of a run:")
BEFORE = between(oldhead, "BEFORE THE RECORDS WRITE of a run:", "Run the default suite with tracebacks short")
TRACE = between(oldhead, "Run the default suite with tracebacks short", "CLOSING A RUN:")
CLOSING = between(oldhead, "CLOSING A RUN:", "Standing hazards: never leave")
GENERIC = between(oldhead, "read the routes of the part in `app/influence_execution.py`", "Owed design question before the part-five UI")
GENERIC = swap(GENERIC, "(new constants must not reuse names already in the file), run red",
               "(new constants must not reuse names already in the file; read the date format of an existing tag before writing an expectation: "
               "the page prints «09:30 20/12/26», hour first and a two-digit year), run red")
GENERIC = swap(GENERIC, "(model `$W/tmp/r102.py`; `$W/tmp/r101.py`, `$W/tmp/r100.py` for the earlier parts)",
               "(closing model `$W/tmp/r105.py`; `$W/tmp/r102.py`, `$W/tmp/r101.py`, `$W/tmp/r100.py` for the earlier parts; the page code of part four is in "
               "`app/static/influence-desk.js`: `people`, `inCharge`, `addTask`, `taskCard`)")
GENERIC = swap(GENERIC, "then part five, `docs/INFLUENCE-OPERATIONS.md`", "then `docs/INFLUENCE-OPERATIONS.md`")
BEFORE += ("The prefix/suffix cut can HIDE a duplication: when the new text ends with the words that begin the kept suffix, the doubled part lies "
           "outside the printed middle (my run-104 write left «dựng giao diện phần bốn dựng giao diện phần bốn» in «Hạng mục đang làm» and «Việc kế»; "
           "found by the full read of run 105, repaired in its records), so read the words AFTER each middle too, and count a phrase that a rewrite "
           "touches. Anchors typed from a summary fail: two anchors of the run-105 closing script did not match the committed file (the clause of «Kiểm thử» after "
           "«sửa gốc»; a models entry of the checkpoint that never existed: the recent models sit in the «mẫu:» list of «Việc ưu tiên», not in the big list of "
           "«Khâu chốt») — print each anchor from the file first (`r105_anchors.py`). ")
CLOSING = swap(CLOSING, "`r104.py` (an item closed at L3 by verification",
               "`r105.py` (a run that adds the next page part, repairs a doubled phrase in two ledger rows and updates a risk row: the floor keeps its numbers, "
               "five sheet fields grow, journey measures; `c.pytest_log` cannot read a red `-q` journey log, parse it with `summary_of` of `run_docs_lib`), "
               "`r104.py` (an item closed at L3 by verification")
CLOSING = swap(CLOSING, "(a NEW evidence folder needs an empty `tools-sha256.txt` before the first hash run)",
               "(a NEW evidence folder needs an empty `tools-sha256.txt` before the first hash run), `r105_labels.py`, `r105_receipt.py`, `r105_spotcheck.py`, "
               "`r105_evidence.py`, `r105_hash_flow.py`")

NEXT = ("NEXT (run 106, lock `AD-60`): DECIDE FIRST the owed design question below (field 15: no path to correct a declared figure before it is "
        "reconciled) and write the decision into the sheet before any code; if a route is added, sheet before code; then page part five (outcomes: a "
        "declared figure with its source and date, reconciliation by receipt digest, totals read at load) of `#/influence` by the table in archive part B: "
        + GENERIC + "Limit carried from part four: no member-list API exists for an editor, so the assignee control offers the people the brief names plus "
        "«Nhân viên khác (nhập mã)» (field 15). ")
HEAD = (
    f"- Current state after run 105 (15/12/2026 {labels['AT']}, HEAD `{REC}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 105 (`AD-60l`, item `AD-60`) PAGE PART FOUR (event tasks) of `#/influence` at `e7c2ee0` (item commit of 04:41:22: `app/static/influence-desk.js`, "
    "`app/static/influence-desk.css`, `tests/browser_influence_execution.py`; no Python, no fingerprint change: `259476d9cfb0`, 214 keys): the fourth block of "
    "the execution panel of a handed-over brief: staff from the editor role add a task (title, deadline, staff in charge), reassign from the version read, "
    "finish once; an overdue task says so at load; the client contact reads only. Journey `test_staff_plan_event_tasks_and_finish_them_from_the_page` red on "
    "the old page (1 failed), green on the new page (one earlier red run was my own expectation of the date format); all four journeys of the file 4 passed "
    f"in 52,62 s; the brief journey 1 passed. Default suite on the clean tree `e7c2ee0`: {FLOOR[0]} collected, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} "
    "subtests, exit 0 (633,17 s): the floor keeps its numbers. "
    f"Records `{REC}` (ledger 19 rows changed, none new; archive 3 new lines: 1 journal row, 2 measure rows; lesson 153): five sheet fields grow (field 10 "
    f"+{G10}, field 11 +{G11}, under the caps of review 12); REPAIRED the doubled phrase «dựng giao diện phần bốn dựng giao diện phần bốn» that my run-104 write "
    "left in «Hạng mục đang làm» and «Việc kế» (hidden by the prefix/suffix cut of the change tool; found by the full read of run 105); the MKT-14 risk row of "
    f"section 11 now names the four page commits. Lock 04:32:47 -> {labels['RELEASE']}. The read-only agent read the whole ledger (502 wrapped lines; {TOKENS} "
    f"tokens, {USES} tool uses, {SECS} s); the main session did not read the ledger itself (identity by delta, each row to edit read whole). {SPOT}"
    f"Counters: 105 with the lock, {PROG} with progress, 2 failed (runs 71 and 98), {NOLOCK} without the lock, {SINCE8} since review 12, {SINCE32} since ra 32 #3; "
    "next review 8 (#13) at the head of run 107, next ra 32 (#4) at the head of run 131 (each failed or lockless run moves them by one run). Items 62, DONE 24, "
    "OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), "
    "page part one (prospects) at `152d649`, part two (drafts) at `1843293`, part three (agreements) at `68762f4`, part four (event tasks) at `e7c2ee0`, NO page "
    + "for part five, NO module doc. " + NEXT + OWED + FINDINGS + PAGEHAZ + SHARED + BEFORE + TRACE + CLOSING
    + "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3` "
    "(pinned 3.12.16 interpreter; Windows paths via `cygpath -m`), derive the counters of ledger section 0 by script, never type them; a scheduled activation can "
    "stall a running turn while the lock ages: when a stalled turn resumes after a long time, close short with the real measures and release, no new work; "
    "CronList of the session showed cronExpr `*/30` (a 30-minute cadence) while the prompt says 15 minutes (seen at run 103, not changed, reported to the owner); "
    "items 62, DONE 24. "
)
new = HEAD + tail
dry = [f"state bullet: {len(old)} -> {len(new)} chars (head {len(HEAD)}, carried tail {len(tail)}); spot sentence: {bool(SPOT)}", HEAD, "----- carried tail (first 300): " + tail[:300]]
out = "\n".join(dry) + "\n"
if WRITE:
    lines[hits[0]] = new
    NOTE.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("memory written: state bullet", len(new), "chars; spot sentence:", bool(SPOT))
else:
    (W / "tmp" / "r105-memory-dry.txt").write_text(out, encoding="utf-8", newline="\n")
    print("dry:", dry[0])

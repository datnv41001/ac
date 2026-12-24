"""Run 99, the memory note: replace the head of the compact state bullet (the part before «Owner decisions still open:» is rebuilt, the
carried part kept), replace the order line, and update the MEMORY.md index pointer (the state block before the standing rule) and the
hook of the closing-library note. Dry by default (writes r99-memory-dry.txt); --write applies.
Usage: r99_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
F = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[4]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, PREV = sys.argv[5:7]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 98 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
assert last == [HEAD, PREV] and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7] == HEAD, last
assert F["run"] == 99 and F["item"] == "AD-60" and F["counters_after"] == [99, 97, 2, 27, 0, 0] and F["counters_before"] == [98, 96, 2, 27, 7, 31]
assert (F["review"]["review_no"], F["next_review_run"], F["next_r32"], F["stale_rows"], F["lines_read"], F["agent_age"], F["model_runs"]) == (12, 107, 131, 8, 413, 5, 40)
assert F["floors"]["now"] == ["26253da", 1232, 758, 474, 43] and (F["items"]["total"], F["items"]["done"]) == (62, 23) and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
assert (W / "logs" / "memory-before-r99").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-99.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 40 ok, 0 failed", SPOT
HELD = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / "AD-60h-release.log").read_text(encoding="utf-8")).group(1))
CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
W8, W32 = F["windows"]["w8"], F["windows"]["w32"]
STATE = (
    f"- Current state after run 99 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 99 (`AD-60h`, item `AD-60`) OK: review 8 #12 and the third 32-run review written at the head of the run (model `$W/tmp/r99.py`: the review note in archive part A as a flat list of 12 lines, the ra-32 block in ledger section 9 after the second one, two decision rows, one journal row, one lesson), "
    f"both review counters reset to 0, eight stale ledger rows fixed by asserted swaps after printing each verbatim; lock {F['lock']} -> {LABELS['RELEASE']} ({HELD} minutes); no code, no test run (code tree = floor tree `26253da`), 0 model calls. "
    f"The read-only agent that read the whole ledger was launched and the session kept working in the foreground with `date` at every step: the agent returned at lock age {F['agent_age']} minutes, no scheduled activation arrived during the hold. "
    f"Records `{HEAD}` (ledger 17 rows changed + 2 lines inserted; archive 16 lines; lesson 147). Counters: 99 with the lock, 97 with progress, 2 failed (runs 71 and 98), 27 without the lock, 0 since review 12, 0 since ra 32 #3; "
    f"next review 8 (#13) at the head of run {F['next_review_run']}, next ra 32 (#4) at the head of run {F['next_r32']} (each failed or lockless run moves them by one run). Items 62, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), NO page, NO module doc; fingerprint `f10c9a788240` (213 keys). "
    "NEXT (run 100, lock `AD-60`): the page `#/influence` of all five parts — FIRST write a screen <-> route <-> role table from the server code for the 29 routes of `app/influence_execution.py` (decision of run 99 in archive part B; regulation (f) of review 11), then draw and write expectations from that table; "
    "one part of the page a run is enough: a run that still has work when the lock is 60 minutes old stops at a consistent state and stays IN_PROGRESS (models `$W/tmp/r78.py` page-only, `$W/tmp/r83.py`); "
    "then `docs/INFLUENCE-OPERATIONS.md` (after `docs/PR16-ONBOARDING.md`), then close AD-60 at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73; four migration families added since); after AD-60: AD-59, AD-61. "
    "Owed design question before the part-five UI: no path to correct a declared figure before it is reconciled (field 15). Review findings to carry: mean lock time tripled in the last window ({W8['mean']} vs 20 minutes), 29 routes without a page, 0 model calls in the {F['model_runs']} most recent measured runs, journeys of earlier modules not rerun since the shared static changed. "
    "Stale rows reported and NOT edited: AD-52 is OPEN while the whole item waits for the owner; AD-29 asks for verification «on GitHub main» while nothing is pushed until the owner asks. "
    + CARRIED
)
old_order = next(line for line in lines if line.startswith("- Next run order written in the ledger after run 98 ("))
assert "OPENS WITH TWO REVIEWS" in old_order
ORDER = (f"- Next run order written in the ledger after run 99 (two reviews, no code): records `{HEAD}`; run 100 takes the lock with `AD-60` and builds the page `#/influence` of the five parts after a screen <-> route <-> role table for 29 routes "
         "(one part of the page a run; stop at a consistent state at 60 minutes), then `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab with ALL journeys and the FULL PostgreSQL suite rerun; after AD-60: AD-59, AD-61; "
         f"next review 8 (#13) at the head of run {F['next_review_run']}, next ra 32 (#4) at the head of run {F['next_r32']}; schedule active (`enabled: 1`), never create a schedule; never wait idle on a background agent while holding the lock (run 99 kept working and the agent came back at lock age 5 minutes)")
new_lines = [ORDER if line is old_order else STATE if line is OLD_STATE else line for line in lines]
assert new_lines.count(STATE) == 1 and new_lines.count(ORDER) == 1 and sum(1 for line in new_lines if line.startswith("- Next run order written in the ledger after run ")) == 1
assert [line for line in new_lines if line not in (STATE, ORDER)] == [line for line in lines if line not in (OLD_STATE, old_order)]
text = "\n".join(new_lines)

itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1 and "state after run 98 (" in old_pointer and 1400 <= old_pointer.index(STAND) <= 1700
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run 99 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`): RUN 99 OK — review 8 #12 and ra 32 #3 written at the head of the run, both counters reset to 0, eight stale rows fixed (lock {F['lock']} -> {LABELS['RELEASE']}, {HELD} minutes; no code, 0 model calls); "
    "AD-60 IN_PROGRESS with code for all five parts (last `26253da`), NO page, NO module doc; default-suite floor 1232 collected / 758 passed / 474 skipped / 43 subtests on `26253da`; fingerprint `f10c9a788240` (213 keys); "
    "**RUN 100: THE PAGE `#/influence` OF THE FIVE PARTS** (first a screen <-> route <-> role table from the server code for the 29 routes of `app/influence_execution.py`; one part of the page a run; stop at a consistent state at 60 minutes; model `r78.py`), "
    "then `docs/INFLUENCE-OPERATIONS.md`, close AD-60 at L3 in lab rerunning ALL browser journeys and the FULL PostgreSQL suite (models `r79.py`, `r86.py`); then AD-59, AD-61; "
    f"next review 8 #13 at the head of run {F['next_review_run']}, next ra 32 #4 at the head of run {F['next_r32']} (counters 99 with lock, 2 failed, 97 with progress, 27 without lock, 0 and 0 since the reviews); "
    "closing model of a run with both reviews: `r99.py`; review-12 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write); G-10 awaits owner; "
    "stale rows reported, not edited: AD-52 OPEN while it waits for the owner, AD-29 needs GitHub main while nothing is pushed, the «Chờ chủ dự án» row still says G-10 is «trước AD-58, AD-57, AD-60, AD-59»; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
CLOSE = "- [AMC closing library gotchas](feedback/amc-closing-library-gotchas.md)"
assert itext.count(CLOSE) == 1
ADD = ("; run 99: `r99.py` is the model of a run that holds review 8 and ra 32 together (review note = flat list of 12 lines above the older notes and ABOVE the run table; second decision row lands above the first; `NEXT review = RUN + 8`, `NEXT ra 32 = RUN + 32`), "
       "`r70_model_after.py` overwrote the before file when the after measurement was given its path again, the floor row names the tree first («trên cây [sạch]») and gives the counts at the END of the bracket, "
       "a spot check must build ledger dates as dd/mm/yyyy (labels carry ISO), and the facts behind a failed check are printed before the record is blamed (13 failed lines, all the check's own)")
cline = [n for n, l in enumerate(itext.split("\n")) if l.startswith(CLOSE)]
assert len(cline) == 1
parts = itext.split("\n")
parts[cline[0]] = parts[cline[0]].rstrip() + ADD
itext = "\n".join(parts)
assert f"state after run 99 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 98 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r99-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")

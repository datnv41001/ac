"""Run 98, the memory note: replace the compact state bullet, move the history/order lines, and update the MEMORY.md
index pointer (the state hook and the hook of the schedule-stall note). Dry by default (writes r98-memory-dry.txt); --write applies.
Usage: r98_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> <spot ok count> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 97 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
assert last == [HEAD, PREV] and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7] == HEAD, last
assert F["run"] == 98 and F["kind"].startswith("failed") and F["counters_after"] == [98, 96, 2, 27, 7, 31] and F["arrivals"] == 7
assert (F["held_minutes"], F["stall_minutes"], F["reviews_moved_to"]) == (156, 145, 99), (F["held_minutes"], F["stall_minutes"])
assert (F["items"]["total"], F["items"]["done"], F["lines_read"], F["fact_lines"]) == (62, 23, 490, 127)
assert (W / "logs" / "memory-before-r98").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-98.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 29 ok, 0 failed", SPOT
CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
CA = F["counters_after"]
STATE = (
    f"- Current state after run 98 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 98 (`AD-60g`, item `AD-60`) FAILED BY THE CLOCK: took the lock {F['lock']} and released {LABELS['RELEASE']} ({F['held_minutes']} minutes, past the two-hour limit); no code, no test, 0 model calls. "
    f"Cause: the turn stalled {F['stall_minutes']} minutes (clock {F['stall_clocks'][0]} before, {F['stall_clocks'][1]} after) while it WAITED for a background read-only subagent that read the whole ledger; {F['arrivals']} scheduled activations arrived in that time and were recorded as BUSY (that number was read from the prompts of the turn, not measured by a tool). "
    f"The two reviews due at the start of run 98 (review 8 #12 and the third 32-run review) were NOT written: the counters since review 8 ({CA[4]}) and since rà 32 ({CA[5]}) are unchanged, so run {F['reviews_moved_to']} opens with both. "
    f"Records `{HEAD}` (ledger 9 lines, archive 1 journal row, lesson 146: never wait on a background agent while holding the lock without reading `date` before and after; lock over 60 minutes at a respection -> close at once with the short model `$W/tmp/r98.py`: counters, «Lịch», «Lượt trước», next-work rows, checkpoint, one journal row, one lesson; dry run once, read the preview, write, guard `98 96 2 27 7 31 62 23`, commit, backup, release). "
    f"Counters: {CA[0]} with the lock, {CA[1]} with progress, {CA[2]} failed (runs 71 and 98), {CA[3]} without the lock, {CA[4]} since review 11, {CA[5]} since rà 32. Items 62, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3. "
    "AD-60 IN_PROGRESS: all five parts have code (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), no page and no module doc yet; default-suite floor 1232/758/474/43 on `26253da`; fingerprint `f10c9a788240` (213 keys). "
    f"NEXT (run {F['reviews_moved_to']}, lock `AD-60`): write the TWO REVIEWS FIRST — review 8 #12 (model `$W/tmp/r82.py`) and the third 32-run review (model `$W/tmp/r65.py`; its block goes into ledger section 9 after «**Rà 32 (lần thứ hai» with `c.after`, plus one decision row; `c.review(lines)` inserts the note above the earlier «**Review quản trị» blocks of archive A: header line, «Phạm vi», points 1 to 10); reset BOTH counters to 0 only after the reviews; the facts are already collected in `$W/tmp/r98-review-facts.txt` (`r98_review_facts.py`; a copy in `$W/evidence/AD-60/review-facts-98.txt`): runs 91 to 97 held the lock 435 minutes (mean 62, longest 131 at run 93; AD-60 x6, AD-57 x1; +43 tests, no line under `app/static`), runs 66 to 97 held 1212 minutes (mean 38), 7 items closed at L3 in lab in that window, 0 model calls in the whole window; stale rows to fix with asserted swaps: the Milestone row 00:11 against 00:10 for AD-36, the AGY-03 and SAA-05 rows of section 11, old «Sàn test» sentences citing AD-57 and AD-58 «ở mục 8», the M3 block of section 9 still naming AD-55 as remaining, the «Việc kế» tail «AD-59 theo review 8 lần thứ 11», AD-52 OPEN although it waits for the owner. Read the ledger (281 KB, 490 wrapped lines) in the MAIN context in parts of at most 60 lines, or keep working while a subagent reads and read `date` the moment it returns. "
    "THEN the page `#/influence` of the five parts (Chromium journeys at 1440/820/390 px, light and dark, keyboard; import the `client` fixture of `tests/browser_c3_content_gate.py`; wait for animations under reduced motion), `docs/INFLUENCE-OPERATIONS.md` after `docs/PR16-ONBOARDING.md`, close AD-60 at L3 in lab (models `$W/tmp/r79.py`, `r86.py`); owed design question to decide before the page: no path to correct a declared figure before it is reconciled. After AD-60: AD-59, AD-61. "
    + CARRIED
)
STATE = STATE.replace("at a respection", "at a resumption")
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 97 (") == 1 and old_history.count("memory-before-r97/") == 1, old_history[:200]
HISTORY = old_history.replace("removed after run 97 (", "removed after run 98 (").replace("memory-before-r97/", "memory-before-r98/")
ORDER = (f"- Next run order written in the ledger after run 98 (failed by the clock, no code): records `{HEAD}`; run {F['reviews_moved_to']} takes the lock with `AD-60` and OPENS WITH TWO REVIEWS "
         "(review 8 #12 and the third 32-run review; facts already collected in `$W/tmp/r98-review-facts.txt`), then the page `#/influence` of the five parts, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; "
         "after AD-60: AD-59, AD-61; schedule active (`enabled: 1`), never create a schedule; never wait idle on a background agent while holding the lock")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 97 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)

itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1 and "state after run 97 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run 98 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`): **RUN 98 FAILED BY THE CLOCK** (lock {F['lock']} -> {LABELS['RELEASE']}, {F['held_minutes']} minutes: the turn stalled {F['stall_minutes']} minutes while WAITING for a background read-only subagent; no code, no test, 0 model calls; {F['arrivals']} BUSY activations) — the two reviews due at its start were NOT written; AD-60 IN_PROGRESS with code for all five parts (last `26253da`), no page, no module doc yet; "
    "default-suite floor 1232 collected / 758 passed / 474 skipped / 43 subtests on `26253da`; fingerprint `f10c9a788240` (213 keys); "
    f"**RUN {F['reviews_moved_to']} OPENS WITH TWO REVIEWS: REVIEW 8 #12 AND THE THIRD 32-RUN REVIEW** (counters still 7 and 31; reset both to 0 only after them; models `r82.py` and `r65.py`; facts already in `$W/tmp/r98-review-facts.txt` — do not collect them again); review-10 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write; keep field 11 of AD-60 to a pointer); G-10 awaits owner. "
    f"Run {F['reviews_moved_to']} (lock `AD-60`): the two reviews first, then the page `#/influence` of the five parts, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; NEVER wait idle on a background agent while holding the lock — read the ledger in the main context in parts, or read `date` the moment a subagent returns and close at once with `$W/tmp/r98.py` when the lock is over 60 minutes (short-closing model); "
    f"counters {CA[0]} with lock ({CA[2]} failed), {CA[1]} with progress, {CA[3]} without lock, {CA[4]} since review 11, {CA[5]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
STALL_LINE = "- [AMC schedule arrivals stall a running turn](feedback/amc-schedule-arrivals-stall-a-running-turn.md)"
assert itext.count(STALL_LINE) == 1
itext = itext.replace(STALL_LINE, STALL_LINE + " — **run 98: waiting on a background subagent stalled the turn 145 minutes, lock 156 minutes, two reviews lost**; never wait idle on a background agent while holding the lock", 1)
assert f"state after run 98 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 97 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r98-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")

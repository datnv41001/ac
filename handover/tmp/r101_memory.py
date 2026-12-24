"""Run 101, the memory note: replace the head of the compact state bullet (the part before «Owner decisions still open:» is rebuilt; in the
carried part the field-11 sentence gets this run's numbers and the ISO date of this run's decision row is listed), replace the order line,
and update four lines of MEMORY.md. The record defect of this run (the «Trước đó» link of the floor row) is written as an owed fix.
Dry by default (writes r101-memory-dry.txt); --write applies.
Usage: r101_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 100 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
assert last == [HEAD, PREV] and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7] == HEAD, last
N, CA, CB, FL, G, SB, T = F["review"], F["counters_after"], F["counters_before"], F["floor"], F["grown"], F["sheet_before"], F["facts"]
assert F["run"] == 101 and F["item"] == "AD-60" and CA == [101, 99, 2, 27, 2, 2] and CB == [100, 98, 2, 27, 1, 1]
assert (N["review_no"], N["next_review_run"], N["next_r32"], N["lines"], N["pg_run"]) == (12, 107, 131, 496, 73)
assert FL == [1232, 758, 474, 43] and (F["items"]["total"], F["items"]["done"]) == (62, 23) and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
assert (T["part"], T["draft_routes"], T["draft_writes"], T["page_defects"], T["test_faults"]) == (2, 6, 4, 0, 2)
assert (W / "logs" / "memory-before-r101").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-101.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: 49 ok, 1 failed"), SPOT[:60]
HELD = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / "AD-60j-release.log").read_text(encoding="utf-8")).group(1))
SUMMARY = (W / "evidence" / "AD-60" / "summary-lines-101.txt").read_text(encoding="utf-8")
age = re.search(r"back (\d+) s later when the lock was (\d+) minutes (\d+) seconds old; (\d+) tokens, (\d+) tool uses", SUMMARY)
assert age and (age.group(4), age.group(5)) == ("562451", "12"), age
floor = next(r for r in (W / "main" / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if r.startswith("| Sàn test |"))
LOST = "Trước đó, lượt giao diện phần một của AD-60: `app/static/influence-desk.js`"
L100 = dict(line.split("=", 1) for line in (W / "evidence" / "AD-60" / "labels-100.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
BACK = "Trước đó, lượt " + L100["AT"] + " ngày 14/12/2026 trên cây sạch `152d649` (giao diện phần một của AD-60: `app/static/influence-desk.js`"
assert floor.count(LOST) == 1 and BACK not in floor and L100["AT"] == "22:52"
VDAY = F["day"]
SECS = F["default"]["seconds"].replace(".", ",")
CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
F11_OLD = f"Run 100 added 302 to field 11 (2760 in total) and 532 to field 10 (3985 in total)."
assert CARRIED.count(F11_OLD) == 1 and SB["11"] == 2760 and SB["10"] == 3985
CARRIED = CARRIED.replace(F11_OLD, F11_OLD + f" Run 101 added {G['11']} to field 11 ({SB['11'] + G['11']} in total) and {G['10']} to field 10 ({SB['10'] + G['10']} in total).", 1)
KNOWN_OLD = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert CARRIED.count(KNOWN_OLD) == 1
CARRIED = CARRIED.replace(KNOWN_OLD, KNOWN_OLD + " The decision row of run 101 carries an ISO date where the decision rows before it carry dd/mm/yyyy (archive part B mixes both; not edited: the archive only gains lines).", 1)
Q = chr(34)
STATE = (
    f"- Current state after run 101 ({VDAY} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 {Q}^- Current state after run{Q} <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 101 (`AD-60j`, item `AD-60`) OK with one defect of its record: page part two of AD-60 on `#/influence` (the drafts block of the execution panel of a handed-over brief: staff from the editor role add a draft, make a new revision from the revision number and digest shown, run the rule-based scope check, mark «đã kiểm» only when the current revision is within scope; the client's contact reads and gets no form) with its Chromium journey "
    f"(red on the old page; {T['journey_runs']} runs on the new page, {T['red_runs']} red = {T['page_defects']} page defects + {T['test_faults']} test faults; both journeys of the file passed; 42 pictures at 1440, 820 and 390 px, light and dark); item commit `{PREV}` (three files); lock {F['lock']} -> {LABELS['RELEASE']} ({HELD} minutes); no Python change, no fingerprint, 0 model calls. "
    f"The read-only agent read the whole ledger ({N['lines']} wrapped lines; back at lock age {age.group(2)} minutes {age.group(3)} seconds; {N['agent_tokens']} tokens, {N['agent_tool_uses']} tool uses) while the session kept working; no scheduled activation was tallied during the hold. "
    f"Records `{HEAD}` (ledger 17 rows changed; archive 5 lines: 1 journal row, 1 decision row, 3 measure rows; lesson 149). Counters: 101 with the lock, 99 with progress, 2 failed (runs 71 and 98), 27 without the lock, 2 since review 12, 2 since ra 32 #3; "
    f"next review 8 (#13) at the head of run {N['next_review_run']}, next ra 32 (#4) at the head of run {N['next_r32']} (each failed or lockless run moves them by one run). Items 62, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page part one (prospects) at `152d649`, part two (drafts) at `" + PREV + "`, NO page for parts three to five, NO module doc; "
    f"default-suite floor {FL[0]} collected / {FL[1]} passed / {FL[2]} skipped / {FL[3]} subtests, last measured on `{PREV}` ({SECS} s); fingerprint `f10c9a788240` (213 keys). "
    "**OWED FIX at the first records write of run 102** (defect of the record of run 101, found by its spot check after the commit): in the row «Sàn test» of the ledger the closing script of run 101 replaced the whole earlier head where it meant to replace its opening, so the «Trước đó» link of the floor of run 100 lost its time and tree. "
    "Swap (print the row first, assert count 1): «" + LOST + "» -> «" + BACK + "». When the script of run 102 demotes the head of run 101, its new text must END with the whole old head («Trước đó, lượt " + LABELS["AT"] + " ngày " + VDAY + " trên cây sạch `" + PREV + "` (»), and the floor row is compared as a whole string in the DRY RUN, not only in the spot check (the region printout skips it). "
    "NEXT (run 102, lock `AD-60`): page part three (agreements) of `#/influence` by the table in archive part B — read the routes of the part in `app/influence_execution.py`, ADD a journey to `tests/browser_influence_execution.py` with its function `tools(browser, origin, problems, out, readings, title, tenant)`, run red on the old page first, then draw; "
    "one part of the page a run is enough; a run that still has work when the lock is 60 minutes old stops at a consistent state and stays IN_PROGRESS (model `$W/tmp/r101.py`; `$W/tmp/r100.py` for the first part); "
    "then parts four and five, `docs/INFLUENCE-OPERATIONS.md` (after `docs/PR16-ONBOARDING.md`), then close AD-60 at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73); after AD-60: AD-59, AD-61. "
    "Owed design question before the part-five UI: no path to correct a declared figure before it is reconciled (field 15). Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check and the page shows them under «Số liệu». "
    f"Review findings to carry: mean lock time tripled in the review-12 window (62 vs 20 minutes; runs 91 to 97), 0 model calls in the 40 most recent measured runs, journeys of earlier modules not rerun since the shared static changed; ruff on the whole tree reports {T['ruff_repo']} findings in `engineering/ops-cloud` and `research/sales_advice` (not touched; the changed file is clean). "
    "Page hazards found in runs 100 and 101: in Chromium a button inside a closed `<details>` keeps `offsetParent` (ask `closest('details:not([open])')` before returning focus); the form helper sets `required` on every field (`required=false` for a conditional one); the POST of a brief item returns the brief view (read the item from `GET place`); text of a closed `<details>` is read with `text_content()` (`inner_text()` is empty); an assertion about the blocks of a panel goes after the panel opens and after the expectation that waits for its load. "
    "Stale rows reported and NOT edited: AD-52 is OPEN while the whole item waits for the owner; AD-29 asks for verification «on GitHub main» while nothing is pushed until the owner asks. "
    + CARRIED
)
head_part = STATE.split(CARRIED_ANCHOR)[0]
assert "{" not in head_part[120:], "placeholder brace left in the rebuilt head"
old_order = next(line for line in lines if line.startswith("- Next run order written in the ledger after run 100 ("))
assert "builds page part two (drafts)" in old_order
ORDER = ("- Next run order written in the ledger after run 101 (page part two; one defect of the record to fix first): records `" + HEAD + "`; run 102 takes the lock with `AD-60`, and its records write FIRST restores the «Trước đó» link of the floor row (strings in the state bullet above), then builds page part three (agreements) of `#/influence` by the screen <-> route <-> role table (decision row of run 100 in archive part B; "
         "a new journey in `tests/browser_influence_execution.py` through `tools`, red on the old page first), then parts four and five, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab with ALL journeys and the FULL PostgreSQL suite rerun; after AD-60: AD-59, AD-61; "
         f"next review 8 (#13) at the head of run {N['next_review_run']}, next ra 32 (#4) at the head of run {N['next_r32']}; schedule active (`enabled: 1`), never create a schedule; never wait idle on a background agent while holding the lock "
         f"(run 101 kept working: the agent came back at lock age {age.group(2)} minutes, the lock was released after {HELD} minutes)")
new_lines = [ORDER if line is old_order else STATE if line is OLD_STATE else line for line in lines]
assert new_lines.count(STATE) == 1 and new_lines.count(ORDER) == 1 and sum(1 for line in new_lines if line.startswith("- Next run order written in the ledger after run ")) == 1
assert [line for line in new_lines if line not in (STATE, ORDER)] == [line for line in lines if line not in (OLD_STATE, old_order)]
text = "\n".join(new_lines)

itext = index.decode("utf-8")
parts = itext.split("\n")
iline = [n for n, line in enumerate(parts) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
line = parts[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1 and "state after run 100 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
MODELS_OLD = "a screen <-> route <-> role decision row); items 62, DONE 23 "
assert kept_pointer.count(MODELS_OLD) == 1
kept_pointer = kept_pointer.replace(MODELS_OLD, "a screen <-> route <-> role decision row; `r101.py` of a run that adds the next part of a page: the journeys' helpers in one function `tools`, a decision row for the block, the floor row compared as a whole string BEFORE the write); items 62, DONE 23 ", 1)
POINTER = (
    f" state after run 101 ({VDAY} {LABELS['AT']}, HEAD `{HEAD}`): RUN 101 OK with one defect of its record — page part two of AD-60 on `#/influence` (drafts block in the execution panel: add, revise by digest, scope check naming what is not approved, mark checked only for a current revision within scope; the client's contact reads; Chromium journey red on the old page then green; both journeys of `tests/browser_influence_execution.py` passed), "
    f"item commit `{PREV}`, lock {F['lock']} -> {LABELS['RELEASE']} ({HELD} minutes; no Python change, 0 model calls); "
    f"**OWED FIX at the first records write of run 102: in «Sàn test» swap «{LOST}» -> «{BACK}»** (the closing script of run 101 dropped the time and tree of the «Trước đó» link; found by the spot check after the commit; when demoting a head the new text must END with the whole old head; compare the floor row in the dry run); "
    "AD-60 IN_PROGRESS: code of five parts (last `26253da`) + page parts one (`152d649`) and two (`" + PREV + "`), parts three to five of the page and the module doc still missing; default-suite floor 1232 collected / 758 passed / 474 skipped / 43 subtests (last measured on `" + PREV + "`); fingerprint `f10c9a788240` (213 keys); "
    "**RUN 102: THE FLOOR-LINK FIX IN THE RECORDS WRITE, THEN PAGE PART THREE (AGREEMENTS) OF `#/influence`** (lock `AD-60`; read the routes of the part in `app/influence_execution.py` and the table in archive part B; ADD a journey to `tests/browser_influence_execution.py` through `tools`, red on the old page first, then draw; one part a run; stop at a consistent state at 60 minutes; model `r101.py`), "
    "then parts four and five, `docs/INFLUENCE-OPERATIONS.md`, close AD-60 at L3 in lab rerunning ALL browser journeys and the FULL PostgreSQL suite (models `r79.py`, `r86.py`); then AD-59, AD-61; "
    f"next review 8 #13 at the head of run {N['next_review_run']}, next ra 32 #4 at the head of run {N['next_r32']} (counters 101 with lock, 2 failed, 99 with progress, 27 without lock, 2 and 2 since the reviews); "
    f"review-12 caps active (<=700 field 10, <=500 field 11 per run; run 101 added {G['10']} and {G['11']}: keep field 11 to a pointer and measure by script); G-10 awaits owner; "
    "stale rows reported, not edited: AD-52 OPEN while it waits for the owner, AD-29 needs GitHub main while nothing is pushed, the «Chờ chủ dự án» row still says G-10 is «trước AD-58, AD-57, AD-60, AD-59»; " + kept_pointer
)
parts[iline[0]] = line[:start] + POINTER + line[end:]


def extend(prefix, addition, must_hold):
    hits = [n for n, l in enumerate(parts) if l.startswith(prefix)]
    assert len(hits) == 1 and must_hold in parts[hits[0]] and addition not in parts[hits[0]], (prefix, len(hits))
    parts[hits[0]] = parts[hits[0]].rstrip() + addition


extend("- [AMC closing library gotchas](", "; run 101: demoting the previous head of «Sàn test» — the new text must END with the WHOLE old head «Trước đó, lượt <time> ngày <date> trên cây sạch `<tree>` (» (run 101 dropped the time and tree of the link; found by the spot check after the commit: compare the floor row as a whole string in the DRY RUN), "
       "decision rows take dd/mm/yyyy (`c.decision(f\"| {VDAY} | …\")`; journal rows ISO — run 101's decision row has an ISO date), a pytest verdict line can hold two counts («1 failed, 1 deselected in 4.38s»: match with an optional «, M other» part), "
       "the real dry-run preview can be diffed against the provisional one (only the write time and the suite seconds may differ), and a helper shared by journeys takes the `with` variable (`origin`) as a parameter", "`&` in a sed replacement is the whole match")
extend("- [AMC browser journeys: import the file client fixture](", "; run 101: text of a closed `<details>` is read with `text_content()` (`inner_text()` is empty), an assertion about a panel's blocks goes after `open_panel` and after the expectation that waits for its load, "
       "shared helpers live in one function `tools(browser, origin, problems, out, readings, title, tenant)` of `tests/browser_influence_execution.py`", "do not reassign the page variable that helper closures use")
extend("- [Read the preview, not only the lint](", "; run 101: the region printout skips the rows left to the spot check, which runs after the commit — a lost «Trước đó» label reached the commit; every changed row is compared or read BEFORE the write", "a citation in a draft is checked against the archive before the write")
itext = "\n".join(parts)
assert f"state after run 101 ({VDAY} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 100 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r101-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")

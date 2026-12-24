"""Run 100, the memory note: replace the head of the compact state bullet (the part before «Owner decisions still open:» is rebuilt; in the
carried part three stale clauses that run 99 fixed are replaced by asserted swaps and the field-11 sentence gets this run's numbers),
replace the order line, and update four lines of MEMORY.md. Dry by default (writes r100-memory-dry.txt); --write applies.
Usage: r100_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 99 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
assert last == [HEAD, PREV] and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7] == HEAD, last
N, CA, CB, FL, G, SB, T = F["review"], F["counters_after"], F["counters_before"], F["floor"], F["grown"], F["sheet_before"], F["facts"]
assert F["run"] == 100 and F["item"] == "AD-60" and CA == [100, 98, 2, 27, 1, 1] and CB == [99, 97, 2, 27, 0, 0]
assert (N["review_no"], N["next_review_run"], N["next_r32"], N["lines"], N["pg_run"]) == (12, 107, 131, 493, 73)
assert FL == [1232, 758, 474, 43] and (F["items"]["total"], F["items"]["done"]) == (62, 23) and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
assert (G["10"], G["11"]) == (532, 302) and (T["routes"], T["reads"], T["staff"], T["client"]) == (29, 11, 16, 2)
assert (W / "logs" / "memory-before-r100").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-100.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 48 ok, 0 failed", SPOT
HELD = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / "AD-60i-release.log").read_text(encoding="utf-8")).group(1))
SUMMARY = (W / "evidence" / "AD-60" / "summary-lines-100.txt").read_text(encoding="utf-8")
age = re.search(r"back (\d+) s later when the lock was (\d+) minutes (\d+) seconds old; (\d+) tokens, (\d+) tool uses", SUMMARY)
assert age and age.group(1) == "165", age
F99 = json.loads((W / "evidence" / "AD-60" / "closing-facts-99.json").read_text(encoding="utf-8"))
W8MEAN, MODEL_RUNS = F99["windows"]["w8"]["mean"], F99["model_runs"]
CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
FIXED_OLD = ("AD-36 close time 00:11 against 00:10 (the Milestone row against the M2 line of section 9); the AGY-03 and SAA-05 rows of section 11 do not say that AD-58 closed and that AD-59 exists; "
             "old «Sàn test» sentences cite the sheets AD-57 and AD-58 «ở mục 8» although they moved to archive part E (these three listed in the checkpoint of run 97 for the reviews)")
FIXED_NEW = ("fixed in run 99 by asserted swaps after printing each row (eight rows: the AD-36 close time in «Milestone», the AGY-03 and SAA-05 rows of section 11, six old «Sàn test» sentences, "
             "the M3 block, the AD-05 row and bullet, the review clause of «Việc kế»)")
assert CARRIED.count(FIXED_OLD) == 1, CARRIED.count(FIXED_OLD)
CARRIED = CARRIED.replace(FIXED_OLD, FIXED_NEW, 1)
F11_OLD = "Field 11 of the AD-60 sheet grew 371 of the 500 characters a run may add in run 97 (2458 in total; 400 in run 96, 311 in run 95, 496 in run 94): keep field 11 to a pointer plus the essentials and put numbers in the measurement rows."
assert CARRIED.count(F11_OLD) == 1 and SB["11"] == 2458 and SB["10"] == 3453
CARRIED = CARRIED.replace(F11_OLD, F11_OLD + f" Run 100 added {G['11']} to field 11 ({SB['11'] + G['11']} in total) and {G['10']} to field 10 ({SB['10'] + G['10']} in total).", 1)
Q = chr(34)
STATE = (
    f"- Current state after run 100 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 {Q}^- Current state after run{Q} <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 100 (`AD-60i`, item `AD-60`) OK: page part one of AD-60 on `#/influence` (the execution panel inside the card of a handed-over brief: prospects of the research list and the shortlist — staff from the editor role add, edit by version, move between the lists, record outcomes outside the system; "
    "the client's contact approves or rejects with a reason by the version and digest shown; 409 -> the page reads the list again; reader roles see no form) with the Chromium journey `tests/browser_influence_execution.py` "
    f"(red on the old page; {T['journey_runs']} runs on the new page, {T['red_runs']} red = {T['page_defects']} page defects + {T['test_faults']} test faults; evidence run 1 passed; 24 pictures at 1440, 820 and 390 px, light and dark); item commit `{PREV}` (three files); "
    f"screen <-> route <-> role table for the {T['routes']} routes ({T['reads']} reads, {T['staff']} staff writes, {T['client']} client decisions) written as a decision row in archive part B (cites review 11 point 8 clause f); "
    f"lock {F['lock']} -> {LABELS['RELEASE']} ({HELD} minutes); no Python change, no fingerprint, 0 model calls. "
    f"The read-only agent read the whole ledger while the session kept working in the foreground with `date` at every step: it returned at lock age {age.group(2)} minutes {age.group(3)} seconds; no scheduled activation was tallied during the hold. "
    f"Records `{HEAD}` (ledger 18 rows changed; archive 5 lines: 1 journal row, 1 decision row, 3 measure rows; lesson 148). Counters: 100 with the lock, 98 with progress, 2 failed (runs 71 and 98), 27 without the lock, 1 since review 12, 1 since ra 32 #3; "
    f"next review 8 (#13) at the head of run {N['next_review_run']}, next ra 32 (#4) at the head of run {N['next_r32']} (each failed or lockless run moves them by one run). Items 62, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page part one (prospects) at `" + PREV + "`, NO page for parts two to five, NO module doc; "
    f"default-suite floor {FL[0]} collected / {FL[1]} passed / {FL[2]} skipped / {FL[3]} subtests, last measured on `{PREV}`; fingerprint `f10c9a788240` (213 keys). "
    "NEXT (run 101, lock `AD-60`): page part two (drafts) of `#/influence` by the table in archive part B — read the routes of the part in `app/influence_execution.py`, ADD the new steps to `tests/browser_influence_execution.py` (helpers `named`, `open_panel`, `audit`, `confirm`, `fill`), run red on the old page first, then draw; "
    "one part of the page a run is enough; a run that still has work when the lock is 60 minutes old stops at a consistent state and stays IN_PROGRESS (model `$W/tmp/r100.py`; older page-only models `$W/tmp/r78.py`, `r83.py`); "
    "then parts three to five, `docs/INFLUENCE-OPERATIONS.md` (after `docs/PR16-ONBOARDING.md`), then close AD-60 at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73; four migration families added since); after AD-60: AD-59, AD-61. "
    f"Owed design question before the part-five UI: no path to correct a declared figure before it is reconciled (field 15). Review findings to carry: mean lock time tripled in the review-12 window ({W8MEAN} vs 20 minutes; runs 91 to 97), the 29 routes had no page before run 100 (the page now covers the prospect routes only), 0 model calls in the {MODEL_RUNS} most recent measured runs, journeys of earlier modules not rerun since the shared static changed. "
    "Page hazards found in run 100: in Chromium a button inside a closed `<details>` keeps `offsetParent` (ask `closest('details:not([open])')` before returning focus); the form helper sets `required` on every field (set `required=false` right after creating a conditionally required one); the POST of a brief item returns the brief view (read the item view from `GET place`), and `item_id` is not the brief id. "
    "Stale rows reported and NOT edited: AD-52 is OPEN while the whole item waits for the owner; AD-29 asks for verification «on GitHub main» while nothing is pushed until the owner asks. "
    + CARRIED
)
assert "{" not in STATE.split(CARRIED_ANCHOR)[0][120:], "placeholder brace left in the rebuilt head"
old_order = next(line for line in lines if line.startswith("- Next run order written in the ledger after run 99 ("))
assert "builds the page `#/influence` of the five parts" in old_order
ORDER = ("- Next run order written in the ledger after run 100 (page part one): records `" + HEAD + "`; run 101 takes the lock with `AD-60` and builds page part two (drafts) of `#/influence` by the screen <-> route <-> role table (decision row of run 100 in archive part B; "
         "new steps in `tests/browser_influence_execution.py`, red on the old page first), then parts three to five, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab with ALL journeys and the FULL PostgreSQL suite rerun; after AD-60: AD-59, AD-61; "
         f"next review 8 (#13) at the head of run {N['next_review_run']}, next ra 32 (#4) at the head of run {N['next_r32']}; schedule active (`enabled: 1`), never create a schedule; never wait idle on a background agent while holding the lock "
         f"(run 100 kept working: the agent came back at lock age {age.group(2)} minutes, the lock was released after {HELD} minutes)")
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
assert old_pointer.count(STAND) == 1 and "state after run 99 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
MODELS_OLD = "`r82.py` of a review-8 run with archive re-check, stale section-0 fixes and item work); items 62, DONE 23 "
assert kept_pointer.count(MODELS_OLD) == 1
kept_pointer = kept_pointer.replace(MODELS_OLD, "`r82.py` of a review-8 run with archive re-check, stale section-0 fixes and item work; `r100.py` of a page-part run: provisional dry run against a placeholder suite log, whole-row comparison of the preview, a screen <-> route <-> role decision row); items 62, DONE 23 ", 1)
POINTER = (
    f" state after run 100 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`): RUN 100 OK — page part one of AD-60 on `#/influence` (execution panel of a handed-over brief: prospects; staff add, edit by version, shortlist, record outcomes; the client's contact decides by version and digest; Chromium journey `tests/browser_influence_execution.py` red on the old page then green; "
    f"screen <-> route <-> role table for {T['routes']} routes = {T['reads']} reads + {T['staff']} staff writes + {T['client']} client decisions, a decision row in archive part B), item commit `{PREV}`, lock {F['lock']} -> {LABELS['RELEASE']} ({HELD} minutes; no Python change, 0 model calls); "
    "AD-60 IN_PROGRESS: code of five parts (last `26253da`) + page part one, parts two to five of the page and the module doc still missing; default-suite floor 1232 collected / 758 passed / 474 skipped / 43 subtests (last measured on `" + PREV + "`); fingerprint `f10c9a788240` (213 keys); "
    "**RUN 101: PAGE PART TWO (DRAFTS) OF `#/influence`** (lock `AD-60`; read the routes of the part in `app/influence_execution.py` and the table in archive part B; ADD steps to `tests/browser_influence_execution.py`, red on the old page first, then draw; one part a run; stop at a consistent state at 60 minutes; model `r100.py`), "
    "then parts three to five, `docs/INFLUENCE-OPERATIONS.md`, close AD-60 at L3 in lab rerunning ALL browser journeys and the FULL PostgreSQL suite (models `r79.py`, `r86.py`); then AD-59, AD-61; "
    f"next review 8 #13 at the head of run {N['next_review_run']}, next ra 32 #4 at the head of run {N['next_r32']} (counters 100 with lock, 2 failed, 98 with progress, 27 without lock, 1 and 1 since the reviews); "
    f"review-12 caps active (<=700 field 10, <=500 field 11 per run; run 100 added {G['10']} and {G['11']}: keep field 11 to a pointer and measure by script); G-10 awaits owner; "
    "stale rows reported, not edited: AD-52 OPEN while it waits for the owner, AD-29 needs GitHub main while nothing is pushed, the «Chờ chủ dự án» row still says G-10 is «trước AD-58, AD-57, AD-60, AD-59»; " + kept_pointer
)
parts[iline[0]] = line[:start] + POINTER + line[end:]


def extend(prefix, addition, must_hold):
    hits = [n for n, l in enumerate(parts) if l.startswith(prefix)]
    assert len(hits) == 1 and must_hold in parts[hits[0]] and addition not in parts[hits[0]], (prefix, len(hits))
    parts[hits[0]] = parts[hits[0]].rstrip() + addition


extend("- [AMC closing library gotchas](", "; run 100: `release_text.py … @<PATH of the title file>` (the title text itself stops the tool before anything is released), a dry run may read a PLACEHOLDER of the default-suite log while the suite runs (`--dry --provisional`), "
       "the preview holds only the changed lines (compare rows that just gain a sentence as whole strings with `git show HEAD:`; read the changed region of a long row whole), `c.brief()` needs `trust_text(row)` first when the row already holds numbers, "
       "facts keys come back as strings (`J['runs'][str(n)]`), helper scripts take arguments (an argument-less heredoc fails), and `&` in a sed replacement is the whole match", "(13 failed lines, all the check's own)")
extend("- [AMC browser journeys: import the file client fixture](", "; run 100: a button inside a closed `<details>` keeps `offsetParent` (ask `closest('details:not([open])')` before returning focus), the form helper sets `required` on every field (`required=false` for a conditional one), "
       "the POST of a brief item returns the brief view (read the item from `GET place`), do not reassign the page variable that helper closures use", "a route outside a role answers 404 here, not 403")
extend("- [Read the preview, not only the lint](", "; run 100: whole-string comparison of the rows that only gain a sentence plus the changed region of each long row read whole caught a parenthetical left on the wrong phrase after a rewrite; "
       "typed counts of my own checks were wrong three times (list the rows, never count them by hand); a citation in a draft is checked against the archive before the write", "re-read the changed sentences from the real preview")
itext = "\n".join(parts)
assert f"state after run 100 ({F['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 99 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r100-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")

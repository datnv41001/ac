"""Run 110: replace the head of the state bullet of the memory note (the part before «Review findings to carry:») with the state after
run 110; the tail from that anchor on is kept byte for byte. Numbers come from the closing facts, the spot check, Git and the logs.
Backups of the note and of the index go to $W/logs/memory-before-r110/. MEMORY.md is not changed.
Usage: r110_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-110.json").read_text(encoding="utf-8"))
assert F["run"] == 110 and F["counters_after"] == [110, 108, 2, 27, 3, 11] and F["code"] == "4161326" and F["sheet"] == "3831068"
spot = re.search(r"RESULT: spotcheck-110: (\d+) ok, (\d+) failed", (E / "spotcheck-110.txt").read_text(encoding="utf-8"))
seeded = re.search(r"RESULT: seeded clone: (\d+) failed = (\d+) caused by the four seeds \+ (\d+) commit identity; True", (E / "spotcheck-110-seeded.txt").read_text(encoding="utf-8"))
assert spot and seeded, (spot, seeded)
labels = dict(line.split("=", 1) for line in (E / "labels-110.txt").read_text(encoding="utf-8").strip().split("\n"))
assert labels["DAY"] == "2026-12-15" and labels["STARTED"] == "09:42" and labels["AT"] == "10:31" and labels["RELEASE"] == "10:34:53", labels
day = f"{labels['DAY'][8:10]}/{labels['DAY'][5:7]}/{labels['DAY'][:4]}"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


head = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 110 records:"), head
L = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
size = {n: len([line for line in L if line.startswith(f"| {n}. ")][-1]) for n in (8, 10, 11, 14, 15)}
grow = F["total_growth"]
assert (size[10] - 619, size[11] - 407) == (len([line for line in git("show", "4c389db:docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if line.startswith("| 10. ")][-1]), len([line for line in git("show", "4c389db:docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if line.startswith("| 11. ")][-1])), (size, grow)
T, D, N, AG = F["tests"], F["default"], F["facts"], F["agent"]
C = F["counters_after"]
assert D["passed"] == 761 and D["skipped"] == 477 and D["subtests"] == 43 and F["floor"] == F["old_floor"] and D["seconds"] == "1045.40"
assert (T["red"][0], T["journey"][1], T["all"][1], T["brief"][1]) == ("1", "1", "5", "1") and (T["red"][4], T["journey"][4], T["all"][4], T["brief"][4]) == ("48,22", "155,32", "252,89", "199,31")
assert AG == {"agent_tokens": 360877, "agent_tool_uses": 5, "agent_seconds": 1060} and N["agent_age"] == 19 and N["lines"] == 513 and T["pictures"] == 90
obs = T["timing"]
assert obs == {"add_outcome_to_card_ms": 218, "reconcile_to_card_ms": 250, "stale_reconcile_to_card_ms": 172, "withdraw_to_card_ms": 235, "stale_withdraw_to_card_ms": 157}
dries = sorted(p.name for p in (W / "logs").glob("AD-60q-dry-*.out"))
ran = [n for n in dries if "dry run complete" in (W / "logs" / n).read_text(encoding="utf-8")]
assert len(dries) == 8 and [int(re.search(r"dry-(\d+)", n).group(1)) for n in ran] == [4, 6, 7, 8], (dries, ran)
since = f"{C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 13, {C[5]} since ra 32 #3"
text = (
    f"- Current state after run 110 ({day} {labels['AT']}, HEAD `{head}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 110 (`AD-60q`, item `AD-60`) DREW THE PAGE BUTTON «Rút lại» on the outcomes block of `#/influence`: sheet commit `{F['sheet']}` wrote the requirement into fields 8 and 11 BEFORE the code; item commit `{F['code']}` (2 files: `app/static/influence-desk.js`, `tests/browser_influence_execution.py`) adds inside `if(mayWrite() && o.status==='declared')` a `<details class=\"influence-outcome-withdraw\">` holding a form (textarea reason, maxLength 240, submit «Rút lại») that sends `PUT place+'/withdraw'` with `reason` and `expected_version:o.version` through `sendRun` (a 409 shows the refusal and reloads the run, focus back to the card head `h5`); the card head now names three statuses (reconciled «Đã đối soát», withdrawn «Đã rút lại», else declared); a withdrawn card shows a line with time, author and reason and no button; the note under the declaration form says a wrong outcome is withdrawn and declared again. "
    f"Journey `test_staff_declare_outcomes_and_reconcile_one_with_a_receipt_from_the_page` gained steps 7 to 11 (withdraw `quan` from the keyboard: head «… · Đã rút lại», reason line, «Phiên bản: 2 ·», no button, notice, declared total back to 0, audit `outcome-withdrawn`, timing `withdraw_to_card_ms`; the stale page `other` refused «already withdrawn» and re-read, `stale_withdraw_to_card_ms`; declare again; the client reads the withdrawn card with no form; a stranger). "
    f"PAGE HAZARD (lesson 158): the card label treated everything not `reconciled` as declared, so the new status `withdrawn` would have shown wrong with the button alone -> when a model gains a status, sweep every two-status comparison of the page (fixed in the same commit). "
    f"Tests: journey RED on the old page ({T['red'][0]} failed in the withdraw part, {T['red'][4]} s), green with the button ({T['journey'][1]} passed, {T['journey'][4]} s); all five journeys of the file {T['all'][1]} passed ({T['all'][4]} s); brief journey {T['brief'][1]} passed ({T['brief'][4]} s); {T['pictures']} pictures + 5 observation JSON in `$W/evidence/AD-60/screens-110/` (the three outcome cards at 1440, 820 and 390 px, light and dark = 18 pictures; 4 opened: declared with the part at 1440 light and 390 dark, withdrawn at 1440 light and 820 dark; timings add {obs['add_outcome_to_card_ms']}, reconcile {obs['reconcile_to_card_ms']}, stale reconcile {obs['stale_reconcile_to_card_ms']}, withdraw {obs['withdraw_to_card_ms']}, stale withdraw {obs['stale_withdraw_to_card_ms']} ms); ruff ok; default suite on the clean tree `{F['code']}` {F['floor'][0]} collected, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests in {D['seconds']} s (floor unchanged: a page run; slow again, another session ran three video processes `compare_r1.py` x2 and `scan_video.py`: 5 % at 10:07, 100 % at 10:22). No migration, no fingerprint. "
    f"Record repairs from the full read (two true): the checkpoint still said PR & Influence at level 6 (the lab is at 7 since run 109); the «Lab» row lacked the migration measurement of run 109. Reader finding NOT held («review 14 opens at 116»): the counter since review 13 reads 0 after the review run 107 (a review run has no progress), 1 after 108, 2 after 109, {C[4]} after 110; review 13 opened at 107 when the counter read 7 after 106, so four runs with progress bring it to 7 and #14 opens run {N['next_review_run']}. "
    f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} failed (seeded clone: {seeded.group(1)} failed = {seeded.group(2)} from the four seeds + {seeded.group(3)} commit identity). Counters now {since}. NEXT review 8 (#14) OPENS run {N['next_review_run']}, next ra 32 (#4) at the head of run {N['next_r32']} (each failed or lockless run moves them by one run). Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. Lock {labels['STARTED']}:08 -> {labels['RELEASE']} (run-end with the token of this run). Reader agent (Explore): {N['lines']} wrapped lines, {AG['agent_tokens']} tokens, {AG['agent_tool_uses']} tool uses, {AG['agent_seconds']} s (lock {N['agent_age']} minutes old). "
    f"Closing model for a page run that adds a button to an existing page (sheet commit before the code, no migration): `$W/tmp/r110.py <repo> <W> [--dry] [--provisional]` ({len(dries)} dry runs in `$W/logs/AD-60q-dry-*.out`: 1, 2, 3, 5 stopped on checks of the script, 4 provisional, 6, 7, 8 real; the real write differed from the last read dry run by the write time only, compared through the reading files `r106_readdelta.py` + `r109_wspans.py`). "
    f"CLOSING-SCRIPT DEFECTS THAT ONLY READING THE PREVIEW FOUND (the lint said problems 0): run numbers typed as arithmetic (`values[0] - 2` = 107 where the migration run 109 was meant; the correction `- 1` was wrong too and an assert on the derived value caught it) -> name a run by a Git lookup (`git log --grep='^AD-60 run N records'`) and assert, never by an offset typed from memory; seconds printed with a dot where the ledger writes commas (the page numbers keep the dot in prose: `{N['lines']}`, 1045.40). "
    f"Caps of review 12 hold: field 10 grew {grow['10']} and field 11 grew {grow['11']} characters this run (field 11 includes {F['pre_code_growth']['11']} written before the code); sizes now: 8 = {size[8]}, 10 = {size[10]}, 11 = {size[11]}, 14 = {size[14]}, 15 = {size[15]}. "
    "Post-release tools of run 110: `r110_prewrite.py` (checks before the real write; suite mode done|partial), `r110_labels.py`, `r110_receipt.py`, `r110_spotcheck.py <repo> <W> <records commit> <out>` (reads the three documents at a commit, so it runs on a clone; the ledger holds TWO sheets: pick a field row as the LAST row of its label), `r110_seed.py` + `r110_seeded.py` (four seeded errors in a temporary shared clone, removed after the check), `r110_evidence.py`, `r110_hash_flow.py`. "
    "Spot-check expectations of this run that were wrong and were corrected (not record defects): a timing key counted twice because the stale key contains it; the observation JSON keeps the timings under `steps`; a new field row = the old row without its final `|` + the appended text + `|`; the floor row's new head replaces the words «chạy lại ở» and ends with «Trước đó,»; measure rows are inserted above older ones, so compare the archive without its three new rows. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`, module document at `6af8fca` (STALE for the withdrawal path: 29 routes, [1..6], node id `at_version_6`), withdrawal code at `aa8953a`, page button at `4161326`. "
    "LEFT: the module document update (routes 30, migrations 7, status `withdrawn`, the node ids incl. the startup test renamed for version 7) with a doccheck on the model of `$W/tmp/r108_doccheck.py`, committed on its own before the guard; the MKT-14 line in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`; the closing at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73; the lab arm of run 109 ran the two influence test files only); after AD-60: AD-59, AD-61. "
    f"NEXT (run {N['next_run']}, lock `AD-60`): the module document update. Field 8 of the AD-60 sheet holds the page-button requirement since `{F['sheet']}` (written before the code). Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time; the cadence (CronList shows */30 where the prompt says 15 minutes). Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
    "Review findings to carry:"
)
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 109 ("), hits
old = lines[hits[0]]
assert old.count("Review findings to carry:") == 1 and old.count("Owner decisions still open:") == 1
PARTS = re.search(r"code of five parts \([^)]*\)", old).group(0)  # the five code commits copied from the state of run 109, never typed
assert PARTS in text and "089d402" not in text, PARTS
tail = old[old.index("Review findings to carry:"):]
assert tail.count("Owner decisions still open:") == 1 and "r110" not in old
backup = W / "logs" / "memory-before-r110"
assert not backup.exists(), backup
backup.mkdir()
(backup / "memory-index").mkdir()
shutil.copy2(note, backup / "amc-project-location-and-env-caveats.md")
shutil.copy2(MEM / "MEMORY.md", backup / "memory-index" / "MEMORY.md")
index_before = (MEM / "MEMORY.md").read_bytes()
lines[hits[0]] = text + tail
new = eol.join(lines).encode("utf-8")
note.write_bytes(new)
after = note.read_bytes().decode("utf-8").split(eol)
check = [line for line in after if line.startswith("- Current state after run ")]
assert len(check) == 1 and check[0].endswith(tail) and check[0].index("Review findings to carry:") == len(text) - len("Review findings to carry:") and "\n" not in check[0] and "\r" not in check[0]
assert len(after) == len(lines) and (MEM / "MEMORY.md").read_bytes() == index_before
(W / "tmp" / "r110-memory-head.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"state bullet: {len(old)} -> {len(check[0])} chars (head {len(text)}, tail {len(tail)} kept) | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(lines)} | index {len(index_before)} bytes unchanged | backup {backup.name}")

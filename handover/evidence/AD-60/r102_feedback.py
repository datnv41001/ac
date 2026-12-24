"""Run 102: append what this run taught to five memory notes (append-only; each file must not hold its marker yet).
Dry by default (prints the lengths); --write applies. Usage: r102_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
MARK = "**Run 102 (2026-12-15):**"
ADDITIONS = {
    "amc-red-suite-outside-the-change.md": MARK + " the suite went red in an untouched file and the failure matched a risk already written in ledger section 11 (row «Trên máy có đồng hồ thô», open since run 01:19 on 12/12/2026, owner AD-54): the second meeting. "
    "Done under a long-held lock after a stall (so not the full rule): the test alone three times (3 passed), the floor kept (1232 / 758 / 474 / 43), the run recorded as «dưới sàn» in every row that speaks of the suite (floor row, test row, field 11, journal row, archive measure row), "
    "the risk row updated to «hai lần», and the root fix made the first work of the next run under AD-54 (sheet before code, fingerprint, lab, the whole suite again, both runs recorded). NOT done: a rerun to get green (it would hide the defect). "
    "Also: pytest printed the fixture accounts with their random passwords in the header of the failed test (`--tb=short` avoids that header; the evidence copy withheld them, the guard of the evidence tool caught it). "
    "Refinement of the rule: a red that matches a recorded risk is recorded and its root fix scheduled as the next run's first work; a red that matches nothing gets the full rule (reproduce, fix, rerun, record both runs) in the same run when the lock is young. "
    "Related: [[amc-schedule-arrivals-stall-a-running-turn]].",
    "amc-closing-library-gotchas.md": "(91) Run 102: a tool that prints changes must not match ledger rows by their first 24 characters alone: the sheet rows («| 10. Acceptance criteria |» and 11, 14, 15) open every sheet; take the committed row with the longest common prefix and suffix (`$W/tmp/r102_changes.py`), cut the common prefix and suffix and read the middle whole. "
    "(92) An anchor at the end of a Python line: read the bytes first (the line ended with a backtick after `)`, a double quote and a paren); two typed variants cost two refused patches, and the refusal left the file unchanged. "
    "(93) A number computed inside an f-string (seconds in comma form) is not a registered fact: register it with `c.fact` or the lint refuses it (three refusals in one dry run). "
    "(94) A run that crosses midnight or stalls: the journal cell and `labels` DAY carry the lock day (`2026-12-14, 23:44 đến 02:43`), `WRITTEN` the day of the write (dd/mm/yyyy); the floor row, the test row and the suite's measure row name the hour the suite ENDED (`suite end`), the other rows the hour of the write; the minutes the lock was held grow between the last dry run and the write, so that one archive row differs by them too. "
    "(95) The evidence folder of an item is shared by its runs: a copy named without the run label overwrites the earlier run's file. The evidence tools of runs 101 and 102 wrote `journey-N.log` over six files of run 100; restored from the untouched logs in `$W/logs` (`r102_restore_evidence.py`, `r102_restore_evidence2.py`): now `journey-101-*.log`, `journey-102-*.log`, the files of run 100 are byte copies of `AD-60i-journey-*.log`. Always prefix a copy with its run number, and read the log of the hash flow (it names the files whose content changed). "
    "(96) The hash listing (`r41_hashes.py`, `rNN_hash_flow.py`): a renamed file leaves a line for an absent name (remove that one line by hand and say so in the log), and the flow needs at least one name a pass; with none left, run the three steps by hand: verify, write the verify file, `--write hashes-verify-NN.txt`, verify again. "
    "(97) The receipt tool takes the first `=== ` heading of the release log as its own; a title starting with «Lượt …» broke the older rule that skipped «=== Lượt » headings. "
    "(98) The model-count file «before» was written from the «after» template in runs 100 to 102 (it said «after … end of the run»); corrected in run 102 before the evidence copy, number unchanged; write the two files from two templates.",
    "amc-schedule-arrivals-stall-a-running-turn.md": MARK + " the stall came back and cost the longest hold so far. The turn stopped at about 00:10 with the lock 25 minutes old (the last outputs were the failure lines of the default suite; four scheduled prompts queued up) and resumed at 02:32 on the next activation with the lock 169 minutes old. "
    "The repo was clean (the item commit existed, the records were not written), so the run was closed short in 12 minutes: records with the real measures (suite below the floor by one, lock minutes 177 at the write time), lock released at 02:44:27 (179 minutes). No other activation could write in between, because a lock older than two hours makes every other run back off. "
    "Rules: (1) when a stalled turn resumes, read `date` first, prove the lock is still yours (`run-status`, the token compared by a script), then close short: no new work, no evidence extras before the release; (2) the plan that held in runs 100 and 101 (suite in the background, closing script in the foreground) does not protect against a stall that begins right after the suite result: the records write follows the suite result at once, with a closing script that already accepts a red suite (read the suite's verdict before the first dry run, never assume exit 0); "
    "(3) a prompt that arrives while the turn is stalled is not a new run: finish the stalled run first and report it.",
    "amc-browser-journey-import-file-client-fixture.md": "(f) Run 102: constants of a new journey in a multi-journey file must not reuse names: `FEE, FEE2, FEE3` clobbered the `FEE` of the journey of part one, which failed on its first assertion while the page had no defect; prefix them per part (`LINE_FEE…`). Rerun the file only after the patch script exits 0: a refused patch leaves the file unchanged, and one run was wasted on an unpatched file.",
    "amc-read-the-preview-not-only-the-lint.md": MARK + " a tool that prints EVERY change of EVERY changed row of the dry-run preview was written and used before the write (`$W/tmp/r102_changes.py`: common prefix and suffix cut against the committed row, the middle printed whole); all 18 changed rows, the 5 archive lines and the lesson were read in the last complete dry run, and the preview of the write differed from it in 9 of 37 lines (eight by the hour of the write, the archive journal row also by the minutes the lock was held). "
    "The reading caught: two parentheticals dropped from the checkpoint (the browser rules of runs 100 and 101 had lost the run whose fault taught them), a stutter («trước trước»), and a wrong run count («3 lần chạy» for four runs). The repair of the floor link of run 101 was seen in the dry run and again in the spot check (whole-row comparison, 30 ok). "
    "Trap of the tool's first version: it matched the sheet rows by their 24-character label and compared field 10 with the field-10 row of another sheet (fixed: longest common prefix and suffix).",
}
sizes = []
for name, text in ADDITIONS.items():
    path = MEM / "feedback" / name
    body = path.read_text(encoding="utf-8")
    assert body.endswith("\n") and chr(13) not in body, name
    marker = "(91) Run 102:" if name == "amc-closing-library-gotchas.md" else ("(f) Run 102:" if name.startswith("amc-browser") else MARK)
    assert body.count(marker) == 0, (name, body.count(marker))
    assert marker in text
    sizes.append((name, len(body), len(text)))
    if WRITE:
        path.write_text(body + "\n" + text + "\n", encoding="utf-8", newline="\n")
print("written" if WRITE else "dry", sizes)

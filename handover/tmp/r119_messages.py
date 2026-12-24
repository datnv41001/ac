"""Run 119: the message of the records commit, from the write log and the facts file of this run (closing-facts-119.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59e-write.out); the message
goes to <W>/tmp/r119-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r119_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-119.json").read_text(encoding="utf-8"))
assert F["run"] == 119 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r119: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part two code:"), "the records go on top of the item commit"
I, C, T, FP, SHEETF = F["items"], F["counters_after"], F["tests"], F["fingerprint"], F["sheet"]
A = F["agents"]
assert C == [119, 117, 2, 27, 4, 20] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert FP["count"] == 220 and FP["draft"] is False, FP
agents_body = ""
if A.get("reader"):
    agents_body = (f"Agents on scratch copies (tokens, tool uses): reader {A['reader']['agent_tokens']}/{A['reader']['agent_tools']}"
                   + (f", code {A['code']['code_tokens']}/{A['code']['code_tools']}" if A.get("code") else "")
                   + (f", records {A['records']['records_tokens']}/{A['records']['records_tools']}" if A.get("records") else "")
                   + "; the main session reviewed every script line by line against the real order of the lock phase before the real repository was touched. ")
else:
    agents_body = "The ledger was read in full by a reader agent on a scratch copy; its usage file was not there when the records were written. "
if A.get("code"):
    pass
elif (A.get("failed") or {}).get("code"):
    agents_body += (f"The code of part two was written by an agent on a scratch copy that stopped before its report (usage file: status {A['failed']['code']['status']}; "
                    "no token totals exist for it); the main session reviewed the code file by file, added the registration of migration 003 in "
                    "migrations/apply.py that the design brief had omitted, and ran the SQLite tests and the lab rehearsal on the clone before the lock. ")
else:
    agents_body += ("The code of part two was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session copied the item files from that clone. ")
if not A.get("records"):
    agents_body += ("The closing script was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session reviewed, patched and rehearsed it before the lock. ")
if F["mode"] == "finished":
    D = F["default"]
    tail_subject = f"new floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}"
    tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                 f"a NEW floor, moved by the new test file of part two (a delta of {D['delta_collected']} collected read from the logs), and the reason is written in sheet field 11 and in the floor row; "
                 f"the old floor head ({D['old_floor'][0]}/{D['old_floor'][1]}/{D['old_floor'][2]}/{D['old_floor'][3]} at {D['old_head']}) moved behind «Trước đó, …» in full.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 119 records: code of part two at {F['head']} (proration preview, trial and credits; migration 003_balance.sql to versions [1, 2, 3]; "
           f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']}, "
           f"the migrate after the append found the lab already at level 3, first applied in the pre-lock rehearsal), sheet amended before the code at {F['sheet_commit']}, fields 5, 10, 11, 14 and 15 grew within the caps; {tail_subject}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count'] - 1} item files plus the lock record the append wrote) "
        f"sits on the sheet amendment commit ({F['sheet_commit']}, fields 8, 9 and 11 before any code), both on the records of run 118 ({F['prev']}). "
        f"The lock was taken {F['gap']} minutes after run 118 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file) and the migrate ran after it; that migrate found the lab already at the "
        f"billing line level 3 because the pre-lock rehearsal on the scratch clone had applied 003_balance.sql first (said in the ledger). "
        f"Repairs of this run's full read of the ledger, each counted by command: {len(F['fixes'])}; their numbers are in the facts file. "
        f"Targeted tests on SQLite ({T['sqlite_seconds']} s) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 118 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500 "
        f"(the amendment of field 11 measured {SHEETF['amend11']}, leaving {SHEETF['note_budget']} characters for the progress note). "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        + agents_body +
        f"Facts in $W/evidence/AD-59/closing-facts-119.json; logs $W/logs/AD-59e-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the page of part two — amend field 8 for the page BEFORE the page, then the Chromium journey; "
        f"the mutations of the `except` branches and the fixed acceptance journey of part two come in a later run, then part three"
        + (f"; it records the result of the default suite of run 119 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], T["sqlite"][0], T["sqlite"][1], T["lab"][0], FP["appended"],
               F["gap"], len(F["fixes"]), F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], SHEETF["amend11"], SHEETF["note_budget"],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r119-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

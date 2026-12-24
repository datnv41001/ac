"""Run 120: the message of the records commit, from the write log and the facts file of this run (closing-facts-120.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59f-write.out); the message
goes to <W>/tmp/r120-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r120_messages.py records <repo> <write log>"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-120.json").read_text(encoding="utf-8"))
assert F["run"] == 120 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r120: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part two page:"), "the records go on top of the item commit"
I, C, T, FP, SHEETF = F["items"], F["counters_after"], F["tests"], F["fingerprint"], F["sheet"]
A = F["agents"]
assert C == [120, 118, 2, 27, 5, 21] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert FP["recorded"] is False and FP["append"] is False and FP["count"] == 220, FP
assert F["files_count"] == 4 and sorted(F["files"]) == ["app/static/billing-desk.css", "app/static/billing-desk.js", "app/static/index.html", "tests/browser_billing.py"], F["files"]
agents_body = ""
if A.get("reader"):
    agents_body = (f"Agents on scratch copies (tokens, tool uses): reader {A['reader']['agent_tokens']}/{A['reader']['agent_tools']}"
                   + (f", page {A['page']['page_tokens']}/{A['page']['page_tools']}" if A.get("page") else "")
                   + (f", records {A['records']['records_tokens']}/{A['records']['records_tools']}" if A.get("records") else "")
                   + "; the main session reviewed every script line by line against the real order of the lock phase before the real repository was touched. ")
else:
    agents_body = "The ledger was read in full by a reader agent on a scratch copy; its usage file was not there when the records were written. "
if A.get("page"):
    pass
elif (A.get("failed") or {}).get("page"):
    agents_body += (f"The page of part two was written by an agent on a scratch copy that stopped before its report (usage file: status {A['failed']['page']['status']}; "
                    "no token totals exist for it); the main session reviewed the page file by file, ran the journey red on the old page and green on the new, "
                    "and rehearsed the whole lock phase on a scratch clone before the lock. ")
else:
    agents_body += ("The page of part two was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session copied the item files from that clone. ")
if not A.get("records"):
    agents_body += ("The closing script was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session reviewed, patched and rehearsed it before the lock. ")
JR, JG = F["tests"]["journey_red"], F["tests"]["journey_green"]
if F["mode"] == "finished":
    D = F["default"]
    assert D["floor_unchanged"] is True and [D["collected"], D["passed"], D["skipped"], D["subtests"]] == [1270, 776, 494, 43], D
    tail_subject = f"default suite kept the floor 1270/776/494/43"
    tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                 f"the floor KEPT its numbers (sàn không đổi số — the page and the journey add no default-suite test) and the head of the floor row still names {D['old_head']} from run 119.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 120 records: page of part two at {F['head']} (trial input, proration preview and credits ledger on #/billing, third Chromium journey; "
           f"NO fingerprint — static files and tests lie outside it, the record keeps {FP['count']} with {FP['fp']} the newest; "
           f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; "
           f"sheet amended before the page at {F['sheet_commit']}, fields 8 and 11; {tail_subject}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count']} files: the three static files and the journey file) "
        f"sits on the sheet amendment commit ({F['sheet_commit']}, fields 8 and 11 before the page), both on the records of run 119 ({F['prev']}). "
        f"The lock was taken {F['gap']} minutes after run 119 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"NO fingerprint was recorded and no migrate ran: auto_runtime_lock.py check answered APPROVED at the head, on the copied tree and on the committed tree; "
        f"no append log exists; the lock record keeps {FP['count']} fingerprints with {FP['full'][:12]} the newest (read from the record). "
        f"The third Chromium journey ran red against the old page ({JR[0]} failed, {JR[2]} s) and green under the lock ({JG[0]} passed, {JG[1]} s); "
        f"timings {F['tests']['timings']['preview_ms']} ms (preview to lines) and {F['tests']['timings']['credit_ms']} ms (credit to ledger), "
        f"{F['tests']['read_n']} contrast readings across {len(F['tests']['readings'])} stages, {F['tests']['pictures_balance']} balance screenshots in screens-120. "
        f"Targeted tests on SQLite ({T['sqlite_seconds']} s) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"Repairs of this run's full read of the ledger, each counted by command: {len(F['fixes'])}; their numbers are in the facts file. "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 119 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500 "
        f"(the amendment of field 11 measured {SHEETF['amend11']}, leaving {SHEETF['note_budget']} characters for the progress note). "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        + agents_body +
        f"Facts in $W/evidence/AD-59/closing-facts-120.json; logs $W/logs/AD-59f-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the except mutations of the part-two routes (the preview, the credits) and the fixed acceptance journey of part two, "
        f"then part three (004_payments.sql)"
        + (f"; it records the result of the default suite of run 120 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], T["sqlite"][0], T["sqlite"][1], T["lab"][0], JR[0], JG[0],
               F["tests"]["timings"]["preview_ms"], F["tests"]["timings"]["credit_ms"], F["tests"]["read_n"], F["tests"]["pictures_balance"],
               F["gap"], len(F["fixes"]), F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], SHEETF["amend11"], SHEETF["note_budget"],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r120-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

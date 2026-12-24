"""Run 115: the message of the records commit and the title of the release, from the write log and the facts file of this run.
No hash or number is typed by hand.
Usage: r115_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
E = T.parent / "evidence" / "AD-59"
assert sys.argv[1] == "records", "mode records"
repo, WLOG = sys.argv[2], Path(sys.argv[3])


def git(*args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r115: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
F = json.loads((E / "closing-facts-115.json").read_text(encoding="utf-8"))
assert F["run"] == 115 and F["item"] == "AD-59" and HEAD == F["head"]["head"], (F["run"], F["item"], HEAD)
RV, V, I, C, R = F["review"], F["facts"], F["items"], F["counters_after"], F["ra32"]
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 114 records"), "the records of this run go on top of the records of run 114"
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62 and PROGRESS == 1 and C == [115, 113, 2, 27, 0, 16], (OPEN, PROGRESS, BLOCKED, I, C)
subject = (f"AD-59 run 115 records: management review 14 (runs {V['first']}..{V['last']} held the lock {V['total']} minutes, numbers by script and checked by a second script), "
           f"AD-59 opened by its 15-field sheet in section 8 before code ({F['decisions']} design decisions in archive part B, {F['sources']} sources in part C), "
           f"one sentence of the ra-32 block of section 9 repaired; item IN_PROGRESS ({PROGRESS} of {I['total']}), counter «từ review 8» reset; no code, no test, no model call")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The review covers the eight lock-holding runs {V['first']} to {V['last']}, all under AD-60: {V['total']} minutes by the journal rows "
        f"and {V['hold_sum']} from lock to release (longest {V['longest']}, shortest {V['shortest']}); {V['commits']} commits ({V['code_commits']} touching app/ or migrations/). "
        f"Every number of the review comes from $W/evidence/AD-60/review14-facts.json and was verified by r115_verify.py, which shares no code with the facts script "
        f"(result: $W/evidence/AD-59/verify-115.json). Three remarks of the read-only ledger reader were checked by command: the stall of run 114 (366 minutes) is right by two clock readings with seconds; "
        f"review 9 explains its own early date; one sentence of the ra-32 block in section 9 named 31 runs with a total that belongs to the {R['ra32_rows']} lock-holding runs, repaired by a checked swap.\n"
        f"Item AD-59 (SAA-05 beyond its acceptance signal) is opened before any code: the sheet ({F['sheet']['sheet_chars']} characters; field 10 {F['sheet']['field10']}, field 11 {F['sheet']['field11']} characters, "
        f"within 700 and 500) splits it into three sandbox parts (assumed prices and invoices with tax as data; proration preview with trial and credit; a sandbox payment port with refunds and dunning) and two parts "
        f"that wait for the owner (the /operator/* plan console; wiring the work gate into the real orchestration). The item count: {I['total']} items, DONE {I['done']}, OPEN {OPEN}, IN_PROGRESS {PROGRESS}, BLOCKED-OWNER {BLOCKED}. "
        f"No file under app/, migrations/ or tests/ changed; no test ran; the model was not called.\n"
        f"Next run: 116 takes the lock as AD-59 and writes the code of part one (migration 002_invoicing.sql, tests first).")
for number in (V["first"], V["last"], V["total"], V["hold_sum"], V["longest"], V["shortest"], V["commits"], V["code_commits"], F["decisions"], F["sources"], R["ra32_rows"], F["sheet"]["sheet_chars"], F["sheet"]["field10"], F["sheet"]["field11"]):
    assert str(number) in subject + body, number
(T / "r115-commit-msg-records.txt").write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
title = (f"Run 115: review 8 no. 14 (runs {V['first']}..{V['last']} held the lock {V['total']} minutes; numbers by script, verified by a second script), AD-59 opened by its 15-field sheet before code "
         f"({F['decisions']} decisions, {F['sources']} sources), one sentence of section 9 repaired; no code, no test, no model call; {I['done']} of {I['total']} items DONE, {PROGRESS} in progress; "
         f"next run 116: code of part one of AD-59")
(T / "r115-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | title {len(title)} chars | head {HEAD}")

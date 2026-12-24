"""Run 118: the message of the records commit, from the write log and the facts file of this run (closing-facts-118.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59d-write.out); the message
goes to <W>/tmp/r118-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r118_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-118.json").read_text(encoding="utf-8"))
assert F["run"] == 118 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r118: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part one tests:"), "the records go on top of the item commit"
I, C, T, MU, FP = F["items"], F["counters_after"], F["tests"], F["mutations"], F["fingerprint"]
A = F["agents"]
assert C == [118, 116, 2, 27, 3, 19] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert MU["killed"] == MU["total"] == 10 and MU["controls_green"] == MU["controls_total"] == 3, MU
assert FP["unchanged"] and FP["count"] == 219, FP
agents_body = ""
if A.get("reader"):
    agents_body = (f"Agents on scratch copies (tokens, tool uses): reader {A['reader']['agent_tokens']}/{A['reader']['agent_tools']}"
                   + (f", records {A['records']['records_tokens']}/{A['records']['records_tools']}" if A.get("records") else "")
                   + "; the main session reviewed every change by command before the real repository was touched. ")
elif A.get("records"):
    agents_body = (f"The closing script was written by an agent on a scratch copy ({A['records']['records_tokens']} tokens, {A['records']['records_tools']} tool uses); "
                   "the main session reviewed every change by command before the real repository was touched. ")
if not A.get("records"):
    agents_body = agents_body + ("The closing script was written by an agent on a scratch copy and stopped before its rehearsal ended (its usage file has no totals); "
                                "the main session reviewed, patched and rehearsed that script before the lock. ")
if F["mode"] == "finished":
    D = F["default"]
    tail_subject = f"new floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}"
    tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                 f"a NEW floor whose skipped count is higher by {T['new_funcs']} — the four lab-only functions skip on SQLite — and the reason is written in sheet field 11 and in the floor row; "
                 f"the old floor head moved behind «Trước đó, …» in full.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 118 records: mutations of the except branches measured ({MU['killed']} of {MU['total']} killed) and the acceptance journey of part one fixed; "
           f"tests of part one at {F['head']} (four lab-only functions: a lost race answered 409 with nothing recorded, a failure of another kind not turned into a 409; "
           f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; no app change, fingerprint {FP['fp']} no. {FP['count']} stays), "
           f"sheet fields 5, 10, 11, 14 and 15 grew within the caps; {tail_subject}; item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit carries exactly one file (tests/test_billing_invoicing.py, "
        f"{T['new_funcs']} new lab-only test functions through the new fixture lab: the PostgreSQL arm alone) and sits directly on the records of run 117 ({F['prev']}); "
        f"there is NO sheet commit in this run (field 11 already asked for these tests) and NO fingerprint append and NO migrate, because nothing under app/ or migrations/ changed — "
        f"auto_runtime_lock.py check answered APPROVED at the head of the run and again before the lab arm. "
        f"The lock was taken {F['gap']} minutes after run 117 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"Targeted tests on SQLite ({T['sqlite_seconds']} s; the skips grew by {T['new_funcs']} for the lab-only functions) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"The ten mutations of the three except branches of the writing routes (four in add_tax_rate, three in issue_invoice, three in void_invoice) were applied in memory by probe_mutate.py and measured on the lab: "
        f"{MU['killed']} killed, and {MU['controls_green']} null-mutation controls stayed green (replay, race, lost-issue); the tree was the same before and after. "
        f"The fixed acceptance journey of part one went into archive part B as one decision row (decided 15/12/2026: each part closes with one fixed journey). "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 117: field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        + agents_body +
        f"Facts in $W/evidence/AD-59/closing-facts-118.json; logs $W/logs/AD-59d-* (the token-bearing files excluded); the mutation logs and traces of the real run are copied into evidence by r118_evidence.py.\n"
        f"Next run {F['next_run']}: part two of AD-59 — amend sheet fields 8, 9 and 11 BEFORE any code (table, function and test-file names), migration 003_balance.sql raises the billing line to [1, 2, 3], "
        f"fingerprint, the lab arm, then its page" + (f"; it records the result of the default suite of run 118 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["prev"], FP["fp"], FP["count"], T["sqlite"][0], T["sqlite"][1], T["lab"][0], T["new_funcs"], MU["killed"], MU["total"], MU["controls_green"], MU["controls_total"],
               F["gap"], F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"],
               C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r118-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

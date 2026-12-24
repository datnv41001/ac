"""Run 123: the message of the records commit, from the write log and the facts file of this run (closing-facts-123.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59i-write.out); the message
goes to <W>/tmp/r123-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r123_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-123.json").read_text(encoding="utf-8"))
assert F["run"] == 123 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r123: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part three page:"), "the records go on top of the item commit"
I, C, T, FP, SHEETF, RV, ER = F["items"], F["counters_after"], F["tests"], F["fingerprint"], F["sheet"], F["review"], F["erratum"]
assert C == [123, 121, 2, 45 + F["tally_delta"], 0, 24] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
AGT, RP = F["agents"], F["repairs"]
assert set(AGT) == {"reader", "page", "records"} and RP["places"] == len(RP["repaired"]) and all(RP["repaired"].values()), (AGT, RP)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert FP["count"] == 221 and FP["recorded"] is False, FP
assert RV["no"] == 15 and RV["next_no"] == 16 and RV["next_run"] == 131 and RV["numbers"] >= 100, RV
assert ER["total"] == 12 and ER["mod_tests"] == ["tests/test_billing.py"], ER
if F["mode"] == "finished":
    D = F["default"]
    assert D["floor_unchanged"] is True and [D["collected"], D["passed"], D["skipped"], D["subtests"]] == [1310, 794, 516, 43], D
    tail_subject = "default suite kept the floor 1310/794/516/43"
    tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                 f"the floor KEEPS its numbers (the page adds no test to the default suite) and the head of «Sàn test» stays at {D['old_head']}; the archive row says «sàn không đổi số».")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 123 records: review 8 no. 15 at the head of the run (counter «từ review 8» reset, review 16 opens at run 131) and the page of part three at {F['head']} "
           f"(sections Thanh toán giả định, Hoàn tiền, Nhắc nợ; the fourth Chromium journey; targeted journeys green on SQLite; NO fingerprint — static files and tests are outside it, "
           f"the record keeps {FP['count']} with {FP['fp']}), sheet amended before the page at {F['sheet_commit']}, fields 5, 8, 10, 11, 14 and 15 grew within the caps; "
           f"erratum row for the journal row of run 122 (one existing test file modified, one added, {ER['total']} files); {tail_subject}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count']} item files, no lock record) "
        f"sits on the sheet amendment commit ({F['sheet_commit']}, fields 8 and 11 before the page), both on the records of run 122 ({F['prev']}). "
        f"The lock was taken {F['gap']} minutes after run 122 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"Review 15 (written by the main session's tool from the facts JSON, {RV['numbers']} named numbers registered one by one): the window row of part D sits directly above review 14's, "
        f"the counter «từ review 8» reads 0 and «Lịch», the checkpoint and «Việc kế» open review 16 at run {RV['next_run']} (the fourth 32-run scan keeps its run). "
        f"Erratum: the journal row of run 122 said «hai tệp phép thử đã có»; `git show --name-status c054c7b` shows {ER['total']} files, {ER['added']} added and {ER['modified']} modified, "
        f"exactly {len(ER['mod_tests'])} existing test file modified (tests/test_billing.py); the committed row is not edited — the archive only gains lines. "
        f"The four journeys ran on SQLite ({T['journey_green'][1]} s) after ruff; ruff clean; no migrate. "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 122 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500 "
        f"(the amendment of field 11 measured {SHEETF['amend11']}, leaving {SHEETF['note_budget']} characters for the progress note). "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"Three subagents of one working session finished before the lock (ledger reader {AGT['reader']['tokens']} tokens and {AGT['reader']['tool_uses']} tool uses; page {AGT['page']['tokens']} and {AGT['page']['tool_uses']}; "
        f"closing tools {AGT['records']['tokens']} and {AGT['records']['tool_uses']}), named in «Lượt trước» from their metadata copies; the main session read every script line by line against the real order of the lock phase, "
        f"patched it and rehearsed it on a scratch copy with the real item files before the real repository was touched. "
        f"Repairs of the full read of the ledger ({RP['places']} places outside the protected sections: «Lab», «Sàn test», the checkpoint, «Hạng mục đang làm»); the open reports of run 122 are carried on with their counts taken again by command. "
        f"Finding not fixed, handed to the next run through fields 8 and 15: the note of a refund decision is accepted and then dropped (no column, not in the audit event, not in the view). "
        f"Facts in $W/evidence/AD-59/closing-facts-123.json; logs $W/logs/AD-59i-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the `except`-branch mutations of part three, the fixed acceptance journeys of parts two and three into field 10 and archive part B, "
        f"and the module documentation docs/BILLING-OPERATIONS.md (read fields 15 and 6 of the sheet for the wording)"
        + (f"; it records the result of the default suite of run 123 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], T["journey_green"][0], T["journey_green"][1], ER["total"], len(ER["mod_tests"]),
               F["gap"], F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], SHEETF["amend11"], SHEETF["note_budget"],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], RV["numbers"], RV["next_run"], M.group(1), M.group(2), M.group(3),
               RP["places"], AGT["reader"]["tokens"], AGT["reader"]["tool_uses"], AGT["page"]["tokens"], AGT["page"]["tool_uses"], AGT["records"]["tokens"], AGT["records"]["tool_uses"]):
    assert str(number) in subject + body, number
out = W / "tmp" / "r123-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

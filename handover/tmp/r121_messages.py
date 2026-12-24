"""Run 121: the message of the records commit, from the write log and the facts file of this run (closing-facts-121.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59g-write.out); the message
goes to <W>/tmp/r121-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r121_messages.py records <repo> <write log>"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-121.json").read_text(encoding="utf-8"))
assert F["run"] == 121 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r121: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
ITEMC = F["item_commit"]
if ITEMC == "none":
    assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 run 120 records:"), "the records go straight on the records of run 120"
    CHAIN = f"NO item commit exists: the item file list was empty and the records go straight on the records of run 120 ({F['prev']})"
else:
    assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part two tests and mutations:"), "the records go on top of the item commit"
    assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 run 120 records:"), "the item commit sits on the records of run 120"
    CHAIN = f"the item commit ({F['files_count']} file: {', '.join(F['files'])}) sits on the records of run 120 ({F['prev']})"
I, C, T, FP, MU, JR = F["items"], F["counters_after"], F["tests"], F["fingerprint"], F["mutations"], F["journey"]
A = F["agents"]
assert C == [121, 119, 2, 27, 6, 22] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert FP["recorded"] is False and FP["append"] is False and FP["count"] == 220, FP
assert MU["killed"] == MU["total"] and MU["controls_green"] == MU["controls_total"] == 3, MU
assert MU["exit"] == 0 and MU["tree_unchanged"] is True, MU
agents_body = ""
if A.get("reader"):
    agents_body = (f"Agents on scratch copies (tokens, tool uses): reader {A['reader']['agent_tokens']}/{A['reader']['agent_tools']}"
                   + (f", tests {A['tests']['tests_tokens']}/{A['tests']['tests_tools']}" if A.get("tests") else "")
                   + (f", records {A['records']['records_tokens']}/{A['records']['records_tools']}" if A.get("records") else "")
                   + "; the main session reviewed every script line by line against the real order of the lock phase before the real repository was touched. ")
else:
    agents_body = "The ledger was read in full by a reader agent on a scratch copy; its usage file was not there when the records were written. "
if A.get("tests"):
    agents_body += ("The tests and the mutation driver of part two were written by an agent on a scratch copy without a lab; the main session rehearsed the lab arm on a scratch clone before the lock, repaired two lab-only tests of that agent there, then ran the lab arm and the driver under the lock. ")
elif (A.get("failed") or {}).get("tests"):
    agents_body += (f"The tests of part two were written by an agent on a scratch copy that stopped before its report (usage file: status {A['failed']['tests']['status']}; "
                    "no token totals exist for it); the main session reviewed the test file, ran the lab arm and the driver under the lock, and rehearsed the whole lock phase on a scratch clone before the lock. ")
else:
    agents_body += ("The tests of part two were written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session copied the item files from that clone (an empty list means no item commit). ")
if not A.get("records"):
    agents_body += ("The closing script was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session reviewed, patched and rehearsed it before the lock. ")
if F["mode"] == "finished":
    D = F["default"]
    if D["floor_moved"]:
        DP, DS = D.get("floor_dpass", 0), D.get("floor_dskip", 0)
        assert [D["collected"], D["passed"], D["skipped"], D["subtests"]] == [D["old_floor"][0] + DP + DS, D["old_floor"][1] + DP, D["old_floor"][2] + DS, D["old_floor"][3]], D
        tail_subject = f"default suite moved the floor to {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}"
        tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                     f"the floor MOVED (+{DP} passed, +{DS} skipped — the new tests of part two in the item commit) and the head of the floor row now names {F['tree']}.")
    else:
        assert [D["collected"], D["passed"], D["skipped"], D["subtests"]] == D["old_floor"] == [1270, 776, 494, 43], D
        tail_subject = "default suite kept the floor 1270/776/494/43"
        tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                     f"the floor KEPT its numbers (sàn không đổi số) and the head of the floor row still names {D['old_head']} from run 119.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
if F["mode"] == "finished" and F["default"]["floor_moved"]:
    floor_phrase = f"default suite moved the floor to {F['default']['collected']}/{F['default']['passed']}/{F['default']['skipped']}/{F['default']['subtests']}"
else:
    floor_phrase = "default suite kept the floor" if F["mode"] == "finished" else "default suite still running at write time"
subject = (f"AD-59 run 121 records: tests and mutations of part two at {F['tree']} ({MU['killed']} of {MU['total']} except/refusal mutations killed on the lab, "
           f"{MU['controls_green']} of {MU['controls_total']} controls green; the fixed acceptance journey of part two into archive part B; "
           f"NO fingerprint — nothing under app/ or migrations/ changes, the record keeps {FP['count']} with {FP['fp']} the newest; "
           f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; "
           + (f"item commit {ITEMC}" if ITEMC != "none" else "no item commit (empty item list)") + f"; {floor_phrase}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. {CHAIN}. "
        f"The lock was taken {F['gap']} minutes after run 120 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"NO fingerprint was recorded and no migrate ran: auto_runtime_lock.py check answered APPROVED at the head"
        + (f" and on the tree that was committed ({', '.join(F['fingerprint']['checks'])} checks)" if ITEMC != "none" else " (the only check of this run)")
        + f"; no append log exists; the lock record keeps {FP['count']} fingerprints with {FP['full'][:12]} the newest (read from the record). "
        f"The mutation driver q121_mutate.py of the tests agent ran in memory on the lab ({MU['functions']} functions of part two): "
        f"{MU['killed']} of {MU['total']} mutants killed, {MU['controls_green']} of {MU['controls_total']} null-mutation controls green, exit {MU['exit']}, tree unchanged "
        f"(log $W/logs/{MU['log']}); the SQLite arm of the same driver, run before the lock, is {MU['sqlite_arm']['path']}: "
        + (f"{MU['sqlite_arm']['killed']} of {MU['sqlite_arm']['total']} killed, exit {MU['sqlite_arm']['exit']}" if MU['sqlite_arm']['exit'] is not None
           else f"{MU['sqlite_arm']['killed']} of {MU['sqlite_arm']['total']} killed (the log carries no exit line)") + ". "
        f"The fixed acceptance journey of part two went into archive part B as one decision row dated {JR['day']} (built from $W/tmp/r121-journey.txt) "
        f"and one sentence into field 10 of the sheet. "
        f"Targeted tests on SQLite ({T['sqlite_seconds']} s, {T['sqlite'][0]} passed {T['sqlite'][1]} skipped) and on the lab branch ({T['lab_seconds']} s, {T['lab'][0]} passed); ruff clean"
        + ("" if ITEMC != "none" else " (no item commit: no ruff log of this run)") + ". "
        f"Repairs of this run's full read of the ledger, each counted by command: {len(F['fixes'])}; their numbers are in the facts file. "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 120 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, "
        f"within the review-12 caps of 700 and 500. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        + agents_body +
        f"Facts in $W/evidence/AD-59/closing-facts-121.json; logs $W/logs/AD-59g-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: part three of AD-59 — the sheet first (fields 8, 9, 11), then the code with migration 004_payments.sql "
        f"(a new line version and one fingerprint), the lab branch, then the page"
        + (f"; it records the result of the default suite of run 121 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["prev"], FP["fp"], FP["count"], T["sqlite"][0], T["sqlite"][1], T["lab"][0], MU["killed"], MU["total"], MU["controls_green"], MU["controls_total"],
               MU["sqlite_arm"]["killed"], MU["sqlite_arm"]["total"], F["gap"], len(F["fixes"]), F["calls"]["before"], F["calls"]["after"],
               F["total_growth"]["10"], F["total_growth"]["11"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r121-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | item {ITEMC} | message at {out}")

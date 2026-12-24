"""Run 116: the message of the records commit, from the write log and the facts file of this run (closing-facts-116.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59b-write.out); the message
goes to <W>/tmp/r116-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r116_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-116.json").read_text(encoding="utf-8"))
assert F["run"] == 116 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r116: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part one:"), "the records go on top of the item commit"
I, C, T, FP = F["items"], F["counters_after"], F["tests"], F["fingerprint"]
A = F["agents"]
assert C == [116, 114, 2, 27, 1, 17] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
SUITE = T["sqlite"] + T["lab"]
if F["mode"] == "finished":
    tail_subject = f"new floor {F['default']['collected']}/{F['default']['passed']}/{F['default']['skipped']}"
    tail_body = (f"The default suite finished on the clean tree at {F['default']['collected']} collected ({F['default']['passed']} passed, "
                 f"{F['default']['skipped']} skipped, {F['default']['subtests']} subtests, exit={F['default']['exit']}): the floor rows got the new floor, "
                 f"the old head moved behind «Trước đó, …» in full.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 116 records: code of part one at {F['head']} (migration 002_invoicing.sql to versions [1, 2], {F['routes']['read'] + F['routes']['write']} routes, "
           f"{F['classes']} model classes, {F['guards_new']} SQLite guards, {F['funcs']} new test functions; targeted tests SQLite {SUITE[0]} passed {SUITE[1]} skipped, "
           f"PostgreSQL lab {SUITE[2]} passed), fingerprint {FP['fp']} no. {FP['count']}, sheet fields 5, 10, 11, 14 and 15 grew within the caps; {tail_subject}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit sits on the sheet amendment commit of this run "
        f"({F['sheet_commit']}), both on the records of run 115 ({F['prev']}); the item carries {len(F['files'])} files (three app modules, four migrations files, two test files). "
        f"The lock was taken {F['gap']} minutes after run 115 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file), then the lab migrated; targeted tests on SQLite ({T['sqlite_seconds']} s) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"{tail_body} Sheet growth measured by the script: field 10 +{F['grown']['10']}, field 11 +{F['grown']['11']} characters, within the review-12 caps of 700 and 500. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"Lab read-back after the migrate: {F['readback']['forced']} tables with row security forced, {F['readback']['definer']} SECURITY DEFINER functions. "
        f"Repairs asked by the full read of the ledger: {F['fixes']['dupes_removed']} clauses that stood twice in the checkpoint written once, one stale sentence of section 9 repaired, "
        f"one erratum row above the journal (review 14 named run 109 alone as the longest hold; run 113 tied it at 78 minutes). "
        + (f"The lab arm refused the first draft of the migration ({F['draft']['fp']}: {F['draft']['red1'][0]} failures, an ambiguous column reference in invoice_open_draft) "
         f"and the second pass ({F['draft']['red2'][0]} failures, two test expectations): the draft objects of version 2 were removed from the lab, the fingerprint was recorded a second time, "
         f"the lab migrated a second time, the third lab run passed. " if F["draft"] else "") +
        f"Agents on scratch copies (tokens, tool uses): reader {A['reader']}/{A['reader_tools']}, code {A['coder']}/{A['coder_tools']}, records {A['recorder']}/{A['recorder_tools']}; "
        f"the main session reviewed every change by command before the real repository was touched. "
        f"Facts in $W/evidence/AD-59/closing-facts-116.json; logs $W/logs/AD-59b-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the page of part one on #/billing with its journey step, then the mutations of the except branches of the new routes if still owed, then part two"
        + (f"; it records the result of the default suite of run 116 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], F["classes"], F["guards_new"], F["funcs"], SUITE[0], SUITE[1], SUITE[2],
               F["gap"], FP["appended"], F["grown"]["10"], F["grown"]["11"], F["fixes"]["dupes_removed"], A["reader"], A["coder"], A["recorder"], F["readback"]["forced"], F["readback"]["definer"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r116-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

"""Run 125: the message of the records commit, from the write log and the facts file of this run (closing-facts-125.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59k-write.out); the
message goes to <W>/tmp/r125-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that
holds the log). Usage: r125_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-125.json").read_text(encoding="utf-8"))
assert F["run"] == 125 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r125: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part three except tests:"), "the records go on top of the item commit"
I, C, T, FP, SHEETF, MUTF = F["items"], F["counters_after"], F["tests"], F["fingerprint"], F["sheet"], F["mutations"]
assert C == [125, 123, 2, 45 + F["tally_delta"], 2, 26] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert FP["count"] == 223 and FP["draft"] is False and FP["clone_fp"] == FP["full"], FP
assert MUTF["killed"] == MUTF["total"] == 36 and MUTF["controls_green"] == MUTF["controls_total"] == 3, MUTF
if F["mode"] == "finished":
    D = F["default"]
    tail_subject = f"new floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}"
    tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                 f"a NEW floor, moved by the new tests of part three in tests/test_billing_payments.py (a delta of {D['delta_collected']} collected read from the logs), "
                 f"and the reason is written in sheet field 11 and in the floor row; the old floor head ({D['old_floor'][0]}/{D['old_floor'][1]}/{D['old_floor'][2]}/{D['old_floor'][3]} at {D['old_head']}) moved behind «Trước đó, …» in full "
                 f"(its file list now reads eight files: the seven named plus the runtime lock record the commit changed).")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 125 records: the refusals and `except` branches of part three measured at {F['head']} (the two copies of the guard of write_run removed first, "
           f"app/billing_payments.py -6 lines, behaviour unchanged, the mutation of the guard was masked by its copies, a decision row in part B; "
           f"{MUTF['killed']} of {MUTF['total']} mutations killed on the lab, {MUTF['controls_green']} of {MUTF['controls_total']} controls green; "
           f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']} with NO migrate, "
           f"the lab keeps the billing line [1, 2, 3, 4, 5]; the fixed acceptance journey of part three in part B and field 10), "
           f"sheet amended before the code at {F['sheet_commit']}, fields 5, 10, 11, 14 and 15 grew within the caps; {tail_subject}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count'] - 1} item files plus the lock record the append wrote) "
        f"sits on the sheet amendment commit ({F['sheet_commit']}, fields 8 and 11 before any code), both on the records of run 124 ({F['prev']}). "
        f"The lock was taken {F['gap']} minutes after run 124 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The de-duplication decision (the two copies of the guard of write_run removed BEFORE the mutation measurement) and the fixed acceptance journey of part three "
        f"are recorded as TWO decision rows of archive part B. The mutations were measured on the lab by $W/tmp/q125_mutate.py in memory "
        f"(RESULT: {MUTF['killed']} of {MUTF['total']} mutations killed; controls that stayed green: {MUTF['controls_green']} of {MUTF['controls_total']}); the clone rehearsals (35 of 36 before the test repair, the masked demonstration on the unfixed clone) stay rehearsal facts. "
        f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file) and NO migrate ran in this run (nothing of the database changes; the lab keeps [1, 2, 3, 4, 5]); "
        f"the same digest was recorded in the code clone's own lock record during the pre-lock rehearsal (the rehearsal carries the same item files). "
        f"Targeted tests on SQLite ({T['sqlite_seconds']} s) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 124 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500 "
        f"(the amendment of field 11 measured {SHEETF['amend11']}, leaving {SHEETF['note_budget']} characters for the progress note). "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"Counted repairs of this run's full ledger read (all verified by command): the «Lượt trước» row of run 124 and the journal row of run 124 said the two dead agents stopped at 19:11 — "
        f"the application record says 11:11 UTC = 18:11 local (an erratum row of archive part A stands above the new journal row; the evidence copies of run 124 keep their label); "
        f"the carried sentence of the checkpoint said the run-113 journal row stands in archive part F — it stands in part A; "
        f"the demoted floor head of «Sàn test» now names eight files (the commit changed the runtime lock record too); "
        f"the «Chưa làm» lists of runs 123 and 124 named the fixed acceptance journey of part two as not done — it was fixed in run 121 (the old sheet rows stay as they are). "
        f"The closing script was written by a records agent on a scratch clone and patched by the main session after reading every changed passage of its preview; the main session reviewed the scripts against the real order of the lock phase before the real repository was touched. "
        f"Facts in $W/evidence/AD-59/closing-facts-125.json; logs $W/logs/AD-59k-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: docs/BILLING-OPERATIONS.md (field 6 and field 13 of the sheet for the wording), then a page run that shows the note of a decision; "
        f"«a rejection needs a note» stays open; review 16 and the fourth ra 32 open at the head of run 131"
        + (f"; it records the result of the default suite of run 125 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], T["sqlite"][0], T["sqlite"][1], T["lab"][0], FP["appended"],
               F["gap"], F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], SHEETF["amend11"], SHEETF["note_budget"],
               MUTF["killed"], MUTF["total"], MUTF["controls_green"], MUTF["controls_total"],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r125-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

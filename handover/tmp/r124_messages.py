"""Run 124: the message of the records commit, from the write log and the facts file of this run (closing-facts-124.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59j-write.out); the
message goes to <W>/tmp/r124-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that
holds the log). Usage: r124_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-124.json").read_text(encoding="utf-8"))
assert F["run"] == 124 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r124: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 decision note code:"), "the records go on top of the item commit"
I, C, T, FP, SHEETF = F["items"], F["counters_after"], F["tests"], F["fingerprint"], F["sheet"]
assert C == [124, 122, 2, 45 + F["tally_delta"], 1, 25] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert FP["count"] == 222 and FP["draft"] is False and FP["clone_fp"] == FP["full"], FP
if F["mode"] == "finished":
    D = F["default"]
    tail_subject = f"new floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}"
    tail_body = (f"The default suite finished on the clean tree at {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests, exit={D['exit']}): "
                 f"a NEW floor, moved by the new tests of the refund decision note in tests/test_billing_payments.py (a delta of {D['delta_collected']} collected read from the logs), "
                 f"and the reason is written in sheet field 11 and in the floor row; the old floor head ({D['old_floor'][0]}/{D['old_floor'][1]}/{D['old_floor'][2]}/{D['old_floor'][3]} at {D['old_head']}) moved behind «Trước đó, …» in full.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
subject = (f"AD-59 run 124 records: the note of a refund decision kept at {F['head']} (column decision_note of billing_refunds; "
           f"migration 005_refund_note.sql to versions [1, 2, 3, 4, 5]; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; "
           f"fingerprint {FP['fp']} no. {FP['count']}, recorded BEFORE the migrate that APPLIED 005 on the real lab; the order changed against the run-123 handoff, a decision row in part B), "
           f"sheet amended before the code at {F['sheet_commit']}, fields 5, 10, 11, 14 and 15 grew within the caps; {tail_subject}; "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count'] - 1} item files plus the lock record the append wrote) "
        f"sits on the sheet amendment commit ({F['sheet_commit']}, fields 8, 9 and 11 before any code), both on the records of run 123 ({F['prev']}). "
        f"The lock was taken {F['gap']} minutes after run 123 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"ORDER CHANGE against the handoff of run 123: the note is fixed BEFORE the except mutations of part three (the fix modifies the very route the mutations would measure); "
        f"the mutations, the fixed acceptance journeys of parts two and three and docs/BILLING-OPERATIONS.md move to later runs; recorded as a decision row of archive part B. "
        f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file) BEFORE the migrate; the migrate APPLIED 005_refund_note.sql on the real lab "
        f"(the lab stood at [1, 2, 3, 4]; the lab then answers {F['lab']['version_after_migrate']}); the same digest was recorded in the code clone's own lock record during the pre-lock rehearsal "
        f"(the rehearsal carries the same item files). Both first-preparation agents died on the model usage limit (totalTokens null); "
        f"a second reader and a records agent ran after the reset and finished before the lock: the full ledger read of this run is done (its coverage is read from the reader's report) and two of its repairs are in the records; "
        f"the code was written by the main session on the clone, tests-first (red on the old code, red SQLite-mirror test, then green). "
        f"Targeted tests on SQLite ({T['sqlite_seconds']} s) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 123 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500 "
        f"(the amendment of field 11 measured {SHEETF['amend11']}, leaving {SHEETF['note_budget']} characters for the progress note). "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"The closing script was written by a records agent on a scratch clone and patched by the main session after reading every changed passage of its preview; the main session reviewed the scripts against the real order of the lock phase before the real repository was touched. "
        f"Facts in $W/evidence/AD-59/closing-facts-124.json; logs $W/logs/AD-59j-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the except mutations of part three measured on the changed decide_refund route, then the fixed acceptance journeys of parts two and three, docs/BILLING-OPERATIONS.md; "
        f"a later page run shows the note of a decision; «a rejection needs a note» stays open"
        + (f"; it records the result of the default suite of run 124 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], T["sqlite"][0], T["sqlite"][1], T["lab"][0], FP["appended"],
               F["gap"], F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], SHEETF["amend11"], SHEETF["note_budget"],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r124-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

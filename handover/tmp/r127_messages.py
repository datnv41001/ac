"""Run 127: the message of the records commit, from the write log and the facts file of this run (closing-facts-127.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59m-write.out); the
message goes to <W>/tmp/r127-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that
holds the log). Usage: r127_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-127.json").read_text(encoding="utf-8"))
assert F["run"] == 127 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r127: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 page of the decision note:"), "the records go on top of the item commit"
I, C, D, FP, J, SU, SHEETF = F["items"], F["counters_after"], F["doccheck"], F["fingerprint"], F["journeys"], F["default"], F["sheet_commit"]
assert C == [127, 125, 2, 45 + F["tally_delta"], 4, 28] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert D["names_ok"] == D["names_total"] and D["statements_failed"] == 0, D
assert F["calls"]["before"] == F["calls"]["after"] == 0, F["calls"]
assert FP["count"] == 223 and FP["no_append"] is True and FP["full"][:12] == FP["fp"], FP
assert int(J["red"][0]) >= 1 and int(J["green"][0]) == 5, J
assert SU["floor_unchanged"] is True and [SU["collected"], SU["passed"], SU["skipped"], SU["subtests"]] == SU["old_floor"], (SU,)
subject = (f"AD-59 run 127 records: the page shows the note of a refund decision at {F['head']} (app/static/billing-desk.js, one helper decisionNote with two uses, textContent; "
           f"the fifth Chromium journey red on the old page then five green on SQLite; sheet amended before the page at {SHEETF}, fields 8 and 11; "
           f"docs/BILLING-OPERATIONS.md, docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md repaired in the same item commit; "
           f"the document check names {D['names_ok']} of {D['names_total']} names and {D['statements_ok']} statement checks ok, the same on the working and the committed tree; "
           f"NO fingerprint — app/static and tests/ are outside its scope, the record keeps {FP['count']} with {FP['fp']}; no migrate, no model call; "
           f"the default suite kept the floor {SU['collected']}/{SU['passed']}/{SU['skipped']}/{SU['subtests']}; item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count']} files: "
        f"{', '.join(F['files'])}) sits on the sheet commit ({SHEETF}, fields 8 and 11 before the page), both on the records of run 126 ({F['prev']}). "
        f"The lock was taken {F['gap']} minutes after run 126 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The fifth Chromium journey was red on the old page ({J['red'][0]} failed, {J['red'][4]} s, on a clone before the lock) and five journeys passed under the lock "
        f"({J['green'][0]} passed, {J['green'][1]} s); {J['screens']} note screenshots in $W/evidence/AD-59/screens-127/. "
        f"Ruff ran with the item commit; no migrate. The default suite finished on the clean tree at {SU['collected']} collected ({SU['passed']} passed, "
        f"{SU['skipped']} skipped, {SU['subtests']} subtests, exit={SU['exit']}): the floor KEEPS its numbers (the page and the journey add no test to the default suite; "
        f"pytest never collects tests/browser_*.py) and the head of «Sàn test» now carries this run's measurement with the run-125 head demoted behind it. "
        f"No fingerprint was appended; the head, the copied-tree and the committed-tree checks all return APPROVED at fingerprint {FP['fp']} no. {FP['count']}. "
        f"The «Lượt trước» row carries the open reports of run 126 with every count re-read by command (2/2/2 twice, 2, 1, 1, 2, ten blocker rows of 4 cells for 5 columns, "
        f"{F['decisions']['before']} part-B rows named AD-59 = {F['decisions']['prev']} + the two of run 125 while the row carries {F['decisions']['row_carried']}); "
        f"this run's full read found NO new counted fault. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"The full ledger read of run 127 ran before the lock (agent-127-read.txt: {F['reader']['lines']} ledger lines, {F['reader']['chars']} content characters reconciled by wc/grep). "
        f"The closing script was written by a records agent and rehearsed on a scratch clone with the rehearsal variables of the main session's item-commit script. "
        f"Facts in $W/evidence/AD-59/closing-facts-127.json; logs $W/logs/AD-59m-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the closing run of the item AD-59 — the full journeys and the full PostgreSQL suite again on the lab branch, the field-10 criteria compared by command, "
        f"the sheet to archive part E; «a rejection needs a note» stays open; review 16 and the fourth ra 32 open at the head of run {F['next_r32']}.")
for number in (F["head"], SHEETF, F["prev"], FP["fp"], FP["count"], J["green"][0], J["green"][1], J["red"][4], SU["collected"], SU["passed"], SU["skipped"], SU["subtests"], SU["exit"],
               F["gap"], F["calls"]["before"], F["calls"]["after"], D["names_ok"], D["names_total"], D["statements_ok"],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], F["next_r32"], M.group(1), M.group(2), M.group(3),
               F["decisions"]["before"], F["decisions"]["prev"], F["decisions"]["row_carried"], F["reader"]["lines"], F["reader"]["chars"]):
    assert str(number) in subject + body, number
out = W / "tmp" / "r127-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

"""Run 126: the message of the records commit, from the write log and the facts file of this run (closing-facts-126.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59l-write.out); the
message goes to <W>/tmp/r126-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that
holds the log). Usage: r126_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-126.json").read_text(encoding="utf-8"))
assert F["run"] == 126 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r126: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 billing operations document:"), "the records go on top of the item commit"
I, C, D, FP = F["items"], F["counters_after"], F["doccheck"], F["fingerprint"]
assert C == [126, 124, 2, 45 + F["tally_delta"], 3, 27] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert D["names_ok"] == D["names_total"] and D["statements_failed"] == 0, D
assert F["calls"]["before"] == F["calls"]["after"] == 0, F["calls"]
assert FP["count"] == 223 and FP["no_append"] is True and FP["full"][:12] == FP["fp"], FP
subject = (f"AD-59 run 126 records: the operations handbook docs/BILLING-OPERATIONS.md and the SAA-05 lines of the two status documents at {F['head']} "
           f"(a documentation run: no code change, no fingerprint — docs/ is outside its scope, no migrate, no suite, no model call; "
           f"{D['names_ok']} of {D['names_total']} names found and {D['statements_ok']} statement checks ok, the same on the working and the committed tree; "
           f"the floor stays {F['floor'][0]}/{F['floor'][1]}/{F['floor'][2]}/{F['floor'][3]} on {F['floor_tree']}; "
           f"the counted repair of the «Sàn test» head adds migrations/registry-runtime.lock.json to the file list of {F['floor_tree']}); "
           f"item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({F['files_count']} documents: "
        f"{', '.join(F['files'])}) sits directly on the records of run 125 ({F['prev']}); the code tree still equals the tree of the floor "
        f"{F['floor_tree']} (every file changed since it is under docs/). "
        f"The lock was taken {F['gap']} minutes after run 125 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The document check ran on the working tree before the item commit and on the committed tree after it; the two outputs are identical from line 2 on "
        f"({D['names_ok']} of {D['names_total']} names, {D['statements_ok']} statement checks ok). No fingerprint was appended (docs/ is outside the fingerprint scope); "
        f"the head and the committed-tree checks both return APPROVED at fingerprint {FP['fp']} no. {FP['count']} (the newest record, from run 125). "
        f"NO suite ran, nothing migrated, the floor rows «Kiểm thử», «Fingerprint runtime», «Lab» and «Bộ đầy đủ có PostgreSQL» stand as they were; "
        f"the floor is the floor of run 125: {F['floor'][0]} collected ({F['floor'][1]} passed, {F['floor'][2]} skipped, {F['floor'][3]} subtests) on tree {F['floor_tree']}. "
        f"Counted repair of this run's full ledger read (asserted by command before the swap): the head of «Sàn test» named two files of the floor commit "
        f"while git show --name-only names three — the file list now names migrations/registry-runtime.lock.json too. "
        f"The carried «Chỉ báo, chưa sửa» list of the «Lượt trước» row is carried with its counts re-read by command; its decision item now reads "
        f"13 part-B rows (11 before run 125's two) while the row's own 12 stands; one new wording item records the three end labels of the run-113 full PostgreSQL measurement. "
        f"Counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"The full ledger read of run 126 ran before the lock (agent-126-read.txt: {F['reader']['lines']} ledger lines). "
        f"The closing script was written by a records agent and rehearsed on a scratch clone with the rehearsal variables of the main session's item-commit script. "
        f"Facts in $W/evidence/AD-59/closing-facts-126.json; logs $W/logs/AD-59l-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: a page run that shows the note of the refund decision (app/static/billing-desk.js, tests/browser_billing.py) and repairs the sentence of the handbook "
        f"that says the page does not show it yet; then the closing run of the item; «a rejection needs a note» stays open; review 16 and the fourth ra 32 open at the head of run 131.")
for number in (F["head"], F["prev"], F["floor_tree"], FP["fp"], FP["count"], F["gap"], F["calls"]["before"], F["calls"]["after"],
               D["names_ok"], D["names_total"], D["statements_ok"], F["floor"][0], F["floor"][1], F["floor"][2], F["floor"][3],
               F["files_count"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r126-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

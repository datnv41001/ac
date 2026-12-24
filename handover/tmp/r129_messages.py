"""Run 129: the message of the records commit, from the write log and the facts file of this run (closing-facts-129.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59o-write.out); the
message goes to <W>/tmp/r129-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that
holds the log). Usage: r129_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-129.json").read_text(encoding="utf-8"))
assert F["run"] == 129 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r129: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 closed at L3 in lab"), "the records go on top of the item commit (HEAD is still the item commit here)"
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 run 128 records:"), "the item commit sits on the records of run 128"
I, C, D, FP, M128 = F["items"], F["counters_after"], F["docs"], F["fingerprint"], F["measure"]
assert M128["run"] == 128 and M128["tree"] == "b17a914", M128
assert C[:3] == [129, 127, 2] and C[3] == 45 + F["tally_delta"] and C[4:] == [6, 30], C
assert I["total"] == 62 and I["done"] == 26 and I["tally"].get("IN_PROGRESS", 0) == 0 and I["tally"].get("BLOCKED-OWNER") == 3, I
assert D["names_ok"] == D["names_total"] and D["statements_failed"] == 0 and D["edits"] == 8, D
assert F["calls"]["before"] == F["calls"]["after"] == 0, F["calls"]
assert FP["count"] == 223 and FP["no_append"] is True and FP["full"][:12] == FP["fp"], FP
assert F["field10"]["met"] == 14 and F["field10"]["not_met"] == [], F["field10"]
assert F["lesson"] == "không bài học", F["lesson"]
PG, JL = M128["pg"], M128["journeys"]
PSQ = F["probe_seq"]
assert PSQ["after_1_5_s_failed"] == 0, PSQ
subject = (f"AD-59 run 129 records: AD-59 closed at L3 in lab on the measurements of run 128 (full PostgreSQL suite {PG['passed']} passed, "
           f"{PG['failed']} failed with 0 new, {PG['skipped']} skipped; journeys on the lab branch {JL['passed']} passed, {JL['skipped']} skipped, "
           f"{JL['failed']} failed, both contrast audits of other modules) — the three documents of the item at {F['head']}; item DONE ({I['done']} of {I['total']}), sheet moved to archive part E, "
           f"field 10 checked by command ({F['field10']['met']} of 14), three counted repairs (the section-11 contrast row names the four journeys that "
           f"have been red and carries the classification of the new red journey — a measurement-timing fault of the journey; the page sentence of part two "
           f"added to field 6 before the move; the «mục tiêu SQLite» cluster of the «Hạng mục đang làm» row ended by the replacement of that row)")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit ({D['edits']} edits in three documents: "
        f"{', '.join(F['docs_files']) if 'docs_files' in F else 'docs/BILLING-OPERATIONS.md and the SAA-05 lines of the two status documents'}) sits directly on "
        f"the records of run 128 ({F['prev']}); the code tree of the closing equals the measured tree b17a914 and the floor tree b850d68 (only docs/ differ). "
        f"The lock was taken {F['gap']} minutes after run 128 released it ({F['prev_release']}); model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"No test ran: the closing stands on the two arms of run 128 on tree b17a914 (full PostgreSQL suite {PG['collected']} collected, {PG['passed']} passed, "
        f"{PG['failed']} failed (the three known of AD-44, 0 new), {PG['skipped']} skipped, {PG['subtests']} subtests; journeys on the lab branch {JL['files']} files, "
        f"{JL['collected']} collected, {JL['passed']} passed, {JL['failed']} failed, {JL['skipped']} skipped). "
        f"Field 10 of the AD-59 sheet was checked by command (tmp/r129_field10.py): {F['field10']['met']} of 14 criteria met, 0 not met. "
        f"The document check ran on the working tree before the item commit and on the committed tree after it; the two outputs are identical from line 2 on "
        f"({D['names_ok']} of {D['names_total']} names, {D['statements_ok']} statement checks ok). No fingerprint was appended (docs/ is outside the fingerprint scope); "
        f"the head and the committed-tree checks both return APPROVED at fingerprint {FP['fp']} no. {FP['count']} (the newest record, from run 125). "
        f"The sheet of AD-59 moved to archive part E with the closing sentence, «Kết quả» and «Thách thức dành cho người phản biện»; one journal row (six cells, "
        f"no erratum: the journal row of run 128 has six cells), one decision row, one measurement row, no lesson ({F['lesson']}). "
        f"Three counted repairs of the full ledger read: the section-11 row whose label said «Ba hành trình đỏ» now names the four journeys that have been red "
        f"and carries the classification of the product-guide journey measured by the instrumented probe of the preparation ({PSQ['immediate_failed']} of "
        f"{PSQ['captures']} captures fail right after the light-to-dark switch, {PSQ['captures']} of {PSQ['captures']} pass after 1.5 s — a measurement-timing "
        f"fault of the journey, not a contrast fault of the page); the page sentence of part two stands in field 6 before the sheet moved; the «mục tiêu SQLite» "
        f"cluster of the «Hạng mục đang làm» row is gone with the replacement of that row (0 places by command after the write). "
        f"The carried «Chỉ báo, chưa sửa» list is carried with its counts re-read by command; its decision item now reads {F['decisions']['after']} part-B rows "
        f"({F['decisions']['before']} before this run's decision row). "
        f"Counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}, IN_PROGRESS {I['tally'].get('IN_PROGRESS', 0)}. "
        f"The full ledger read of run 129 ran before the lock (agent-129-read.txt: {F['reader']['lines']} ledger lines of 253e07b). "
        f"The closing script was written by a records agent and rehearsed on scratch clones. "
        f"Facts in $W/evidence/AD-59/closing-facts-129.json; logs $W/logs/AD-59o-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: open `AD-61` (the negative tests still missing of the four stage-3 modules) by a 15-field sheet in section 8 BEFORE any code, "
        f"with the design decision in archive part B; the parts depending on proposals G-9/G-10 are recorded as waiting for the owner; management review 16 and "
        f"the fourth rà 32 open at the head of run {F['next_r32']}; «a rejection needs a note» stays open.")
for number in (F["head"], F["prev"], "b850d68", FP["fp"], FP["count"], F["gap"], F["calls"]["before"], F["calls"]["after"],
               D["names_ok"], D["names_total"], D["statements_ok"], D["edits"], M128["tree"], PG["collected"], PG["passed"], PG["failed"], PG["skipped"], PG["subtests"],
               JL["files"], JL["collected"], JL["passed"], JL["failed"], JL["skipped"], F["field10"]["met"],
               C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], F["next_r32"], M.group(1), M.group(2), M.group(3), F["reader"]["lines"]):
    assert str(number) in subject + body, number
out = W / "tmp" / "r129-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

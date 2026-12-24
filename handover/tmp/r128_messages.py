"""Run 128: the message of the records commit, from the write log and the facts file of this run (closing-facts-128.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59n-write.out); the
message goes to <W>/tmp/r128-commit-msg-records.txt. Usage: r128_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F["run"] == 128 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r128: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"] == F["prev"], (HEAD, F["head"], F["prev"])  # no item commit in this run: the records sit directly on b17a914
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 run 127 records:"), "the records go on top of the records of run 127"
I, C, FP, PG, J = F["items"], F["counters_after"], F["fingerprint"], F["pg"], F["journeys"]
assert C == [128, 126, 2, 45 + F["tally_delta"], 5, 29] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
assert F["calls"]["before"] == F["calls"]["after"] == 0, F["calls"]
assert FP["count"] == 223 and FP["no_append"] is True and FP["full"][:12] == FP["fp"], FP
assert F["default_suite_run"] is False and F["floor_tree"] == "b850d68", (F["default_suite_run"], F["floor_tree"])
subject = (f"AD-59 run 128 records: measurement of the closing arms on tree {F['head']}: full PostgreSQL suite {PG['passed']} passed, {PG['failed']} failed "
           f"({len(PG['known_failed'])} known of AD-44, {len(PG['new_failed'])} new), {PG['skipped']} skipped; {J['files']} browser journey files on the lab branch "
           f"{J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped; no code change, no item commit; item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. NO code change, no document change outside the ledger and the archive, no item commit: "
        f"the records commit sits directly on the records of run 127 ({F['prev']}). The lock was taken {F['gap']} minutes after run 127 released it "
        f"(release at {F['prev_release']}); model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"Arm 1, the full PostgreSQL suite on the lab (`AMC_TEST_PG=1`, lab env sourced, `--tb=short -rfs --no-fold-skipped`): {PG['collected']} collected, {PG['passed']} passed, {PG['failed']} failed "
        f"({len(PG['known_failed'])} known of AD-44, {len(PG['new_failed'])} new), {PG['skipped']} skipped, {PG['subtests']} subtests passed ({PG['seconds']} s by pytest, {PG['wall']} s by the clock, "
        f"from the .times file; exit={PG['exit']}); the failed and skipped ids are mapped from the progress characters to the collect list. "
        f"Arm 2, {J['files']} browser journey files on the lab branch in one sequential process after arm 1: {J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped ({J['seconds']} s); "
        f"the knowledge-browser-evidence folder written by the journeys was moved out of the repo root. "
        f"The default suite did NOT run (the code tree equals the floor tree {F['floor_tree']}); the floor keeps its numbers. "
        f"No fingerprint was appended; the head check returns APPROVED at fingerprint {FP['fp']} no. {FP['count']}. "
        f"The «Lượt trước» row carries the open reports of run 127 with every count re-read by command ({F['decisions']['before']} part-B rows named AD-59); "
        f"this run's full read found NO new counted fault. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"The full ledger read of run 128 ran before the lock (agent-128-read.txt: {F['reader']['lines']} ledger lines, {F['reader']['chars']} content characters reconciled by wc/grep). "
        f"The closing script was written by a records agent on its own clone, then read line by line by the main session, which corrected the pytest "
        f"report flags of the two arms and the form of the skip summary and rehearsed the chain again in three variants (journeys green; red as in run 113; one billing journey red). "
        f"Facts in $W/evidence/AD-59/closing-facts-128.json; logs $W/logs/AD-59n-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: the WRITING run of the closing of AD-59 — lock with the code `AD-59`, close at L3 in the lab on the two measurements of run {F['run']}, "
        f"no re-run of the two arms when the code tree is unchanged; the sheet to archive part E; «a rejection needs a note» stays open; review 16 and the fourth ra 32 open at the head of run {F['next_r32']}.")
for number in (F["head"], F["prev"], FP["fp"], FP["count"], PG["collected"], PG["passed"], PG["failed"], PG["skipped"], PG["subtests"], PG["wall"], PG["exit"],
               J["files"], J["passed"], J["failed"], J["skipped"], F["gap"], F["calls"]["before"], F["calls"]["after"],
               C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], F["next_r32"], M.group(1), M.group(2), M.group(3),
               F["decisions"]["before"], F["reader"]["lines"], F["reader"]["chars"]):
    assert str(number) in subject + body, number
out = W / "tmp" / "r128-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")

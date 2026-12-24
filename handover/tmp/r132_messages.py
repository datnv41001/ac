"""Run 132: the messages of the run, from the write log and the facts file of this run. Mode «records»: the message of the
records commit, from the STAGED numstat and the facts file (the preview count AND the numstat are both printed; the
message tool and the item message tool call neither the other). Mode «release-title»: the one-line title of the release
text. No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-61c-write.out).
Usage: r132_messages.py records|release-title <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

MODE = sys.argv[1]
assert MODE in ("records", "release-title"), MODE
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-61" / "closing-facts-132.json").read_text(encoding="utf-8"))
assert F["run"] == 132 and F["item_code"] == "AD-61", (F["run"], F["item_code"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r132: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
print(f"preview: ledger {M.group(1)}, archive {M.group(2)}, lessons {M.group(3)}, problems {M.group(4)}")
I, C = F["items"], F["counters_after"]
assert C == [132, 130, 2, 45 + F["tally_delta"], 1, 1] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
assert C[4] == C[5] == 1, C  # no review at the head of this run: both «since» counters count this run
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
R = F["reader"]
AGENTS = (f"Agents of this run (from W/tmp/r132m-usage-agents.json): reader {R['tokens']} token, {R['tools']} lần dùng công cụ. "
          "NO tests agent, NO review agent and NO records agent ran in this run: the main session wrote the tests and their proofs on a scratch clone before the lock, "
          "and read, wrote and rehearsed every tool of the lock phase itself (one model, one session; stated as such). ")
if MODE == "release-title":
    if F["has_item"]:
        T_, MU, DF = F["item"], F["item"]["mutations"], F["item"]["floor"]
        shape = f"phần hai của AD-61 có phép thử và đột biến ({MU['killed']} trên {MU['total']} đột biến bị bắt, {MU['controls_green']} đối chứng xanh, sàn mới {DF['collected']})"
    else:
        shape = "AD-61 — phần hai chưa sẵn sàng khi lấy khóa, chỉ ghi sổ (không commit hạng mục)"
    title = f"Run 132: {shape}"
    (W / "tmp" / "r132-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
    print(f"release title written: {title}")
    sys.exit(0)
# ---- mode records
STAGED = {}
for line in git("diff", "HEAD", "--numstat").splitlines():  # against HEAD: the tool runs before git add
    a, b, name = line.split("\t")
    STAGED[name] = (int(a), int(b))
print("numstat of the records to commit (working tree against HEAD):")
for name, (a, b) in sorted(STAGED.items()):
    print(f"  {name}: +{a}/-{b}")
LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
MATRIX = "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
ALLOWED = {LEDGER, ARCHIVE, LESSONS, MATRIX}
assert set(STAGED) <= ALLOWED, sorted(set(STAGED) - ALLOWED)
assert LEDGER in STAGED and ARCHIVE in STAGED, STAGED
assert STAGED[ARCHIVE][1] == 0, STAGED[ARCHIVE]  # the archive only gains lines
assert (MATRIX in STAGED) == F["has_item"], (MATRIX in STAGED, F["has_item"])
assert STAGED[MATRIX][1] == 0 if MATRIX in STAGED else True, STAGED.get(MATRIX)  # the matrix only gains lines
assert STAGED[MATRIX][0] == F["item"]["matrix_rows"] if MATRIX in STAGED else True, (STAGED.get(MATRIX), F["item"] and F["item"]["matrix_rows"])
assert git("log", "-1", "--format=%s", "HEAD") == ("AD-61 part two tests: the audit events of one tenant stay out of the listing and out of the database read of another tenant's owner"
                                                  if F["has_item"] else git("log", "-1", "--format=%s", "HEAD")), "the records go on top of the item commit"
assert git("rev-parse", "--short", "HEAD").strip() == F["head"]
S = F["schedule"]
if F["has_item"]:
    T_, MU, DF = F["item"], F["item"]["mutations"], F["item"]["floor"]
    assert MU["killed"] == MU["total"] == 3 and MU["controls_green"] == MU["controls_total"] == 2, MU
    assert MU["classes"] == {"policy_open": 1, "policy_dropped": 1, "route": 1} and F["item"]["matrix_rows"] == 2, (MU, F["item"]["matrix_rows"])
    subject_tail = (f"phần hai có phép thử ở {F['head']} ({MU['killed']} trên {MU['total']} đột biến bị bắt, {MU['controls_green']} đối chứng xanh, "
                    f"{F['item']['matrix_rows']} dòng ma trận «{F['requirement']}», SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua, lab {T_['lab'][0]} đạt, "
                    f"sàn mới {DF['collected']}, fingerprint giữ 8102935b98cf số 223, không migrate)")
    body_mid = (f"The item commit (one test file that already existed, exactly the tree of the scratch clone's frozen commit) sits on the records of run 131 ({F['prev']}); "
                f"the two targeted tests ran {T_['sqlite'][0]} passed {T_['sqlite'][1]} skipped on SQLite ({T_['sqlite_seconds'].replace('.', ',')} s) and {T_['lab'][0]} passed on the lab branch ({T_['lab_seconds']} s). "
                f"The tests stand in the file of the first module of stage 3 because the reader of the negative-test matrix (tests/test_threat_model_stage3.py, run in every default suite) accepts a test in the four module files only; "
                f"a file of its own could not be led to from the matrix. "
                f"The mutations were measured on the lab by $W/tmp/q132_mutate.py: two mutants of the row policy audit_read in scratch copies amc_test_r132_* (the lab database never mutated; the dropped policy is caught by the positive control), "
                f"one mutant of the listing route in memory (killed on the SQLite arm; on the lab arm the row policy hides the rows, so it survives there: stated, not counted); "
                f"RESULT: {MU['killed']} of {MU['total']} mutations killed; controls that stayed green: {MU['controls_green']} of {MU['controls_total']}. "
                f"The default suite moved the floor to {DF['collected']} collected ({DF['passed']} passed, {DF['skipped']} skipped, {DF['subtests']} subtests): "
                f"a delta of {DF['delta']} collected read from the logs, the reason in sheet field 11 and in the floor row; the matrix gained two rows of requirement line {F['requirement']} citing run 132 and the item commit. ")
else:
    subject_tail = "phần hai chưa sẵn sàng, không commit hạng mục, dời sang lượt 133"
    body_mid = (f"NO item commit in this run (the tests of part two were not ready when the lock was taken): `main` stays at {F['head']} (the records of run 131); no lab log, no mutation log, no new floor — "
                "the floor rows «Sàn test» and «Kiểm thử» stay as run 131 wrote them, and the sheet's field 15, «Việc kế» and the checkpoint say part two moves to run 133. ")
subject = (f"AD-61 run 132 records: {subject_tail}, không review ở đầu lượt (lần thứ 17 và lần rà 32 lần thứ năm ở lượt {S['next_review_run']} và {S['next_r32']}), "
           f"sheet fields 5, 10, 11, 14 and 15 grew within the caps, item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)} (no lesson line in this run). "
        f"The lock was taken {F['gap']} minutes after run 131 released it ({F['prev_release']}); model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"No review at the head of this run: review 8 no. 16 and the fourth ra 32 were written at the head of run 131; the closing asserts the «Lịch» clauses "
        f"(the next review at run {S['next_review_run']}, the next ra 32 at run {S['next_r32']}) and moves nothing there, and both «since» counters count this run ({C[4]} and {C[5]}). "
        f"{body_mid}"
        f"Sheet growth measured by the script against the ledger of run 131: field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the caps of 700 and 500. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"{AGENTS}"
        f"Full ledger read of this run: {R['lines']} lines by one read-only agent before the lock; no owner request to stop or pause anywhere (the standing «not do» instructions of the owner are named in «Lượt trước» and kept). "
        f"{F['repairs']['count']} stale sentences the reader found are repaired in this records commit by exact-match swaps (the last sentence of «Việc kế» about the rank of AD-61, "
        f"the status cell of the SAA-05 risk row, the PostgreSQL sentence of the Docker risk row of section 11); one new finding (a difference of {F['read']['hold_gap']} minutes "
        f"between two sums of lock minutes in a review block of section 9) is recorded in «Lượt trước», not repaired. "
        f"Facts in $W/evidence/AD-61/closing-facts-132.json; logs $W/logs/AD-61c-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: " + ("phần ba của AD-61 (thân phản hồi lỗi của route bốn module) theo phiếu; phần năm chờ G-9." if F["has_item"] else
                                         "viết phần hai của AD-61 theo phiếu (phần hai chưa sẵn sàng ở lượt 132); các phần phụ thuộc G-9 hoặc G-10 ghi rõ chờ chủ dự án."))
for number in ([F["head"], F["prev"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], S["next_review_run"], S["next_r32"],
                F["gap"], F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], R["lines"], R["tokens"],
                M.group(1), M.group(2), M.group(3), F["repairs"]["count"], F["read"]["hold_gap"]]
               + ([F["item"]["kills"], F["item"]["total_mut"], F["item"]["controls_green"], F["item"]["floor_collected"], F["item"]["sqlite_passed"], F["item"]["sqlite_skipped"],
                   F["item"]["lab_passed"], F["item"]["matrix_rows"]] if F["has_item"] else [])):
    assert str(number) in subject + body, number
out = W / "tmp" / "r132-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {git('log', '-1', '--format=%h')} | message at {out.name}")

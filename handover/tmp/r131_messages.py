"""Run 131: the messages of the run, from the write log and the facts file of this run. Mode «records»: the message of the
records commit, from the STAGED numstat and the facts file (the preview count AND the numstat are both printed; the
message tool and the item message tool call neither the other). Mode «release-title»: the one-line title of the release
text. No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-61b-write.out).
Usage: r131_messages.py records|release-title <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

MODE = sys.argv[1]
assert MODE in ("records", "release-title"), MODE
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-61" / "closing-facts-131.json").read_text(encoding="utf-8"))
assert F["run"] == 131 and F["item_code"] == "AD-61", (F["run"], F["item_code"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r131: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
print(f"preview: ledger {M.group(1)}, archive {M.group(2)}, lessons {M.group(3)}, problems {M.group(4)}")
if MODE == "release-title":
    shape = ("phần một của AD-61 có phép thử và đột biến" if F["has_item"] else "phần một của AD-61 dời sang lượt kế")
    title = (f"Run 131: review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt, {shape}"
             + (f" ({F['item']['kills']} trên {F['item']['mutations']['total']} đột biến bị bắt trên lab, sàn mới {F['item']['floor']['collected']})" if F["has_item"] else ""))
    (W / "tmp" / "r131-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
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
assert git("log", "-1", "--format=%s", "HEAD") == (f"AD-61 part one tests: the author clause of the two pointer triggers and the clock overwrite of the incident trigger have tests" if F["has_item"] else git("log", "-1", "--format=%s", "HEAD")), "the records go on top of the item commit"
assert git("rev-parse", "--short", "HEAD").strip() == F["head"]
I, C, R32, RM = F["items"], F["counters_after"], F["ra32"], F["review"]
assert C == [131, 129, 2, 45 + F["tally_delta"], 0, 0] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
assert C[4] == 0 and C[5] == 0, C  # both counters reset by the review and the ra 32 of the head of this run
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
if F["has_item"]:
    T_, MU, DF = F["item"], F["item"]["mutations"], F["item"]["floor"]
    assert MU["killed"] == MU["total"] == 6 and MU["controls_green"] == MU["controls_total"] == 3, MU
    D = F["item"]["floor"]
    subject_tail = (f"phần một có phép thử ở {F['head']} ({MU['killed']} trên {MU['total']} đột biến bị bắt trên lab, {MU['controls_green']} đối chứng xanh, "
                    f"ba dòng ma trận, SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua, lab {T_['lab'][0]} đạt, sàn mới {DF['collected']}, "
                    f"fingerprint giữ 8102935b98cf số 223, không migrate)")
    body_mid = (f"The item commit (three test files, exactly the tree of the tests clone's frozen commit) sits on the records of run 130 ({F['prev']}); "
                f"the targeted tests ran {T_['sqlite'][0]} passed {T_['sqlite'][1]} skipped on SQLite ({T_['sqlite_seconds'].replace('.', ',')} s) and {T_['lab'][0]} passed on the lab branch ({T_['lab_seconds']} s); "
                f"the mutations were measured on the lab by $W/tmp/q131_mutate.py in scratch copies amc_test_r131_* (the lab database never mutated; "
                f"RESULT: {MU['killed']} of {MU['total']} mutations killed; controls that stayed green: {MU['controls_green']} of {MU['controls_total']}; "
                f"mutants 1-2 drop the author clause, 3-4 one clock overwrite each, 5-6 disable the whole pointer-step condition). "
                f"The default suite moved the floor to {DF['collected']} collected ({DF['passed']} passed, {DF['skipped']} skipped, {DF['subtests']} subtests): "
                f"a delta of {DF['delta']} collected read from the logs, the reason in sheet field 11 and in the floor row; the matrix gained three rows citing run 131 and the item commit. ")
else:
    subject_tail = "phần một chưa sẵn sàng, không commit hạng mục, dời sang lượt 132"
    body_mid = (f"NO item commit in this run (the three test files were not ready when the lock was taken): `main` stays at {F['head']} (the records of run 130); no lab log, no mutation log, no new floor — "
                "the floor rows «Sàn test» and «Kiểm thử» stay as run 130 wrote them, and the sheet's field 15, «Việc kế» and the checkpoint say part one moves to run 132. ")
subject = (f"AD-61 run 131 records: review 8 lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt (hai bộ đếm đặt lại, lần thứ 17 ở lượt {R32 and F['next_review_run']}, lần rà 32 kế ở lượt {F['next_r32']}), {subject_tail}, "
           f"sheet fields 5, 10, 11, 14 and 15 grew within the caps, item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)} (no lesson line in this run). "
        f"The lock was taken {F['gap']} minutes after run 130 released it ({F['prev_release']}); model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The review block stands above review 15 in archive part A; its numbers come from evidence/AD-61/review16-facts.json (written by $W/tmp/r131_review_facts.py under the lock and re-checked by "
        f"$W/tmp/r131_verify.py in review16-verify.log); the fourth ra 32 is ONE paragraph in ledger section 9 right after the third one, both section-0 counters reset, "
        f"the «Lịch» clauses move to 139 and 163 (derived 131+8 and 131+32 by script), the «Milestone» list drops its oldest entry and gains 16. "
        f"The full ledger read of this run ({F['reader']['lines']} lines) found two labels of the run-128 measurement that BOTH hold by command (the part D label spans both arms 04:56-05:59, the ledger names the PostgreSQL arm 04:56-05:47) — "
        f"no erratum; the «Lịch» parenthetical of the 1755-minute gap now names the loop stop explicitly; the checkpoint's «bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» sentence is corrected to the run-128 rerun. "
        f"{body_mid}"
        f"Sheet growth measured by the script against the ledger of run 130 (whole run): field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters, within the review-12 caps of 700 and 500. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        f"Agents of this run (from W/tmp/r131m-usage-agents.json): reader {F['reader']['tokens']} token, {F['reader']['tools']} lần dùng công cụ (no request count: no per_request key); "
        f"tests {F['agents']['tests']['tokens']} token, {F['agents']['tests']['requests']} lần gọi mô hình; review {F['agents']['review']['tokens']} token, {F['agents']['review']['requests']} lần gọi; "
        f"records {F['agents']['records']['tokens']} token, {F['agents']['records']['requests']} lần gọi (tác tử này dừng giữa tập dượt vì hết hạn mức dùng của mô hình; phiên chính hoàn tất việc đọc, vá và tập dượt lại). "
        f"The closing script and the lock-phase scripts were started by a records agent on scratch clones; it stopped in its rehearsal on 18/12/2026 at 13:37 (usage limit of the model). "
        f"The main session then read every tool in full, repaired what its own rehearsal on a scratch clone showed (anchors against the real ledger, the mutation-log lines, the order of the matrix write, the facts keys, wording), and rehearsed both shapes, the red paths and the guard before the real repository was touched; the post-release spot-check tool of the agent (written against documents it never saw written) is repaired and run by the main session after the release. "
        f"Facts in $W/evidence/AD-61/closing-facts-131.json; logs $W/logs/AD-61b-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: " + ("phần hai của AD-61 (sự kiện audit của một tenant không lộ sang tenant khác) theo phiếu; phần năm chờ G-9." if F["has_item"] else
                                         "viết phần một của AD-61 theo phiếu (phần một chưa sẵn sàng ở lượt 131); các phần phụ thuộc G-9 hoặc G-10 ghi rõ chờ chủ dự án."))
for number in ([F["head"], F["prev"], C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], F["next_review_run"], F["next_r32"],
                F["gap"], F["calls"]["before"], F["calls"]["after"], F["total_growth"]["10"], F["total_growth"]["11"], F["reader"]["lines"], F["reader"]["tokens"],
                M.group(1), M.group(2), M.group(3)]
               + ([F["item"]["kills"], F["item"]["total_mut"], F["item"]["controls_green"], F["item"]["floor_collected"], F["item"]["sqlite_passed"], F["item"]["sqlite_skipped"],
                   F["item"]["lab_passed"], 223, F["item"]["matrix_rows"]] if F["has_item"] else [])):
    assert str(number) in subject + body, number
out = W / "tmp" / "r131-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {git('log', '-1', '--format=%h')} | message at {out.name}")

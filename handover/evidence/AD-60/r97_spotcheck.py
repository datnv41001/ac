"""Run 97, read-only: spot check committed records (code of AD-60 part five) against closing-facts-97.json, labels-97.txt,
Git, backup and logs. Expectations are taken from the facts file, from Git (HEAD~1) and from the logs; typed phrases
are copied from the strings of r97.py.
Usage: r97_spotcheck.py <repo> <W>"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def check(name, condition, detail=""):
    results.append((name, bool(condition)))
    print(f"{'ok' if condition else 'FAILED'} | {name}" + (f" | {detail}" if not condition and detail else ""))


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def row(text, prefix):
    found = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def body(line):
    """Body cells of a sheet row `| <label> | <body> |`, measured like r92_fields.py."""
    stripped = line.rstrip()
    return " | ".join(stripped[2:-1].split(" | ")[1:])


def sheet(text):
    """The 15 field rows of the AD-60 sheet: number -> raw line."""
    L = text.split("\n")
    h = next(n for n, line in enumerate(L) if line.startswith("### AD-60 · "))
    end = next(n for n in range(h + 1, len(L)) if L[n].startswith(("### ", "## ")))
    fields = {int(re.match(r"^\| (\d+)\. ", L[n]).group(1)): L[n] for n in range(h, end) if re.match(r"^\| (\d+)\. ", L[n])}
    return h, end, L, fields


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def swapped(old_line, old_segment, new_segment):
    """The line a single asserted swap of r97.py must produce."""
    assert old_line.count(old_segment) == 1, (old_segment[:60], old_line.count(old_segment))
    return old_line.replace(old_segment, new_segment, 1)


EVIDENCE = W / "evidence" / "AD-60"
FACTS = json.loads((EVIDENCE / "closing-facts-97.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-97.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dates as dd/mm/yyyy except in the ISO row «Lượt trước»
CODE, PREV, F = FACTS["code"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
D, CC, FP, FPB = F["default"], F["code_counts"], F["fingerprint"], F["fingerprint_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
OLD_LESSONS = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
OA = OLD_ARCHIVE.split("\n")
ITEM = re.compile(r"^\| (?:AD|XD)-\d+[a-z]? \| ")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log("AD-60f-lock.txt")).group(1)
WROTE_AT = datetime.fromtimestamp(os.path.getmtime(W / "logs" / "AD-60f-r97-write.log")).strftime("%H:%M:%S")
HELD = (seconds(RELEASE) - seconds(LOCKFULL)) // 60

check("facts file: run 97, item AD-60, 0 model calls, code 26253da on top of fdebf98, 4 of 4 mutations killed (3 + 1), 0 BUSY lines, hold minutes measured from the write time",
      F["run"] == 97 and F["item"] == "AD-60" and CODE == "26253da" and PREV == "fdebf98" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and (F["mutations"], F["mutations_killed"], F["mutations_except"], F["mutations_summary"]) == (4, 4, 3, 1) and F["tally_delta"] == 0
      and F["hold_minutes"] == (seconds(WROTE_AT) - seconds(LOCKFULL)) // 60, (F["calls"], F["hold_minutes"], WROTE_AT))
check("counters increment total/progressed/since-8/since-32; failed and without-lock kept",
      CA == [97, 96, 1, 20, 7, 31] and CB == [96, 95, 1, 20, 6, 30], (CA, CB))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
check("folded tally file equals the unfolded line count (no BUSY line in this run)",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == str(len(tally_lines)) == "20")
check("HEAD is the records commit on main directly above the code commit, which sits on the previous records commit; tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-3", "--format=%h").split() == [git("rev-parse", "--short", "HEAD").strip(), CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only (no code)",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
numstat = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
check("code commit holds exactly the 9 files named in the facts and adds 783 lines, removes 16",
      sorted(r[2] for r in numstat) == sorted(F["files"]) and len(F["files"]) == 9 and sum(int(r[0]) for r in numstat) == F["insertions"] == 783
      and sum(int(r[1]) for r in numstat) == 16 and "migrations/influence/006_outcomes.sql" in F["files"])
DT = log("AD-60f-default.log")
check("default suite log: clean tree of the code commit, exit 0, 758 passed, 474 skipped, 43 subtests, no FAILED line, ended 18:10",
      DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 |") and "on the clean tree of the item commit" in DT.split("\n")[0] and "pytest exit=0" in DT
      and "ended 18:10" in DT
      and D == {"passed": 758, "skipped": 474, "seconds": "632.42", "exit": 0, "subtests": 43, "line": "758 passed, 474 skipped, 43 subtests passed in 632.42s", "ended": "18:10"}
      and D["line"] in DT and not any(line.startswith("FAILED") for line in DT.split("\n")))
RL = F["red"]
check("lab-final 50 passed, lab run two 50 passed, sqlite-4 25 passed 26 skipped, red log 4 failed 4 skipped, mutation log 4 of 4 with the tree restored, lab run one red by the test",
      f"{F['lab'][1]} passed in {F['lab'][4]}s" in log("AD-60f-lab-final.log") and f"{F['lab_two'][1]} passed in {F['lab_two'][4]}s" in log("AD-60f-lab-2.log")
      and f"{F['sqlite'][1]} passed, {F['sqlite'][2]} skipped in {F['sqlite'][4]}s" in log("AD-60f-sqlite-4.log")
      and RL == ["4", "0", "4", "0", "10.12"] and "4 failed, 4 skipped, 35 deselected in 10.12s" in log("AD-60f-red.log")
      and "RESULT: 4 of 4 mutations killed" in log("AD-60f-mutations.log") and "tree after the mutations: []" in log("AD-60f-mutations.log")
      and (F["lab_tries"], F["lab_failed"], F["sqlite_tries"], F["sqlite_failed"]) == (2, 1, 4, 3)
      and "1 failed, 49 passed in 167.58s" in log("AD-60f-lab-1.log")
      and (F["lab"][0], F["lab"][1], F["lab"][4]) == (None, "50", "169.07"))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check("runtime lock file at HEAD: 213 fingerprints, newest equals the facts and the prefix of the records commit message, before it the fingerprint of run 96",
      len(keys) == F["fingerprint_count"] == 213 and keys[-1][:12] == FP and keys[-2][:12] == FPB == "5d17b08a3020" and FP != FPB
      and f"fingerprint {FP[:8]}" in git("log", "-1", "--format=%B") and git("show", "--stat", "--format=", CODE).count("registry-runtime.lock.json") == 1)
SQL = (repo / "migrations" / "influence" / "006_outcomes.sql").read_text(encoding="utf-8")
check("widths 13 ok and 0 narrow, inventory 1 passed, lab versions show the influence line at [1, 2, 3, 4, 5, 6], the fingerprint recorded before the only migrate, the migration holds the version row",
      sum(1 for line in log("AD-60f-widths.log").split("\n") if line.startswith("ok ")) == F["widths"] == 13 and "BAD widths: 0" in log("AD-60f-widths.log")
      and "1 passed" in log("AD-60f-inventory.log") and "influence [1, 2, 3, 4, 5, 6]" in log("AD-60f-lab-versions.log")
      and "RESULT: APPROVABLE" in log("AD-60f-fp-check-pre.log") and "RESULT: APPROVED" in log("AD-60f-fp-append.out") and "RESULT: APPROVED" in log("AD-60f-fp-check-2.log")
      and "Migrations and releases are current." in log("AD-60f-lab-migrate.log")
      and os.path.getmtime(W / "logs" / "AD-60f-fp-append.out") < os.path.getmtime(W / "logs" / "AD-60f-lab-migrate.log")
      < os.path.getmtime(W / "logs" / "AD-60f-lab-1.log") < os.path.getmtime(W / "logs" / "AD-60f-lab-2.log") < os.path.getmtime(W / "logs" / "AD-60f-default.log")
      < os.path.getmtime(W / "logs" / "AD-60f-lab-final.log")
      and not [n for n in range(2, 9) if (W / "logs" / f"AD-60f-lab-migrate-{n}.log").exists()]
      and '"draft_id"' in git("show", CODE, "--", "tests/test_body_identifier_inventory.py")
      and re.search(r"^CREATE TABLE (?:public\.)?influence_outcomes \(", SQL, re.M) and "INSERT INTO amc_acl.influence_versions VALUES (6);" in SQL
      and "All checks passed!" in log("AD-60f-ruff.log"))

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 97, AD-60 in progress, the part five code, both arms, 4/4 mutations, the new floor, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Mã phần năm (`{CODE}`)")
      and "`influence_outcomes`: kết quả gắn đúng một ứng viên hoặc bản thảo" in prev_row and "`006_outcomes.sql` mức 6" in prev_row
      and f"SQLite {F['sqlite'][1]} đạt / {F['sqlite'][2]} bỏ qua, PostgreSQL lab {F['lab'][1]} đạt; {F['mutations_killed']}/{F['mutations']} đột biến bị bắt (`r97_mutate.py`)" in prev_row
      and f"Bộ mặc định trên cây sạch `{CODE}`: {F['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi (632,42 s), sàn tăng 4 đạt và 4 bỏ qua" in prev_row
      and f"fingerprint `{FP}` ghi trước migrate" in prev_row and "`enabled` 1, `active` ở đầu lượt |" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("counter note still names review 11 at 09:50",
      row(LEDGER, "| Trong đó có tiến triển |") == "| Trong đó có tiến triển | 96 | Không |"
      and row(LEDGER, "| Lượt có tiến triển từ review 8 gần nhất |") == "| Lượt có tiến triển từ review 8 gần nhất | 7 | Sau review quản trị lần thứ 11; review gần nhất ở đầu lượt 09:50 ngày 14/12/2026 |")

h, end, SL, fields = sheet(LEDGER)
oh, oend, OSL, ofields = sheet(OLD_LEDGER)
check("AD-60 15-field sheet sits in ledger section 8 after the AD-35 sheet and right before ## 9",
      h > 0 and any(line.startswith("### AD-35 ") for line in SL[:h])
      and not any(line.startswith("## ") for line in SL[next(n for n, line in enumerate(SL[:h]) if line.startswith("### AD-35 ")):h])
      and SL[end].startswith("## 9. Milestone hiện tại") and SL[end - 1] == "" and sorted(fields) == list(range(1, 16)))
grown = {n: len(body(fields[n])) - len(body(ofields[n])) for n in fields}
check("fields 9, 10, 11, 14, 15 grew as the facts say, measured on Git; fields 10 and 11 inside the caps 700 and 500; all other fields unchanged",
      {n: grown[n] for n in grown if grown[n]} == {9: F["grown"]["9"], 10: F["grown"]["10"], 11: F["grown"]["11"], 14: F["grown"]["14"], 15: F["grown"]["15"]}
      and all(F["grown"][str(n)] == grown[n] for n in fields) and grown[10] <= 700 and grown[11] <= 500
      and all(fields[n] == ofields[n] for n in fields if grown[n] == 0) and all(line.rstrip().endswith("|") for line in fields.values()), grown)
check("the five grown fields start with the old text of the field (appended, not rewritten)",
      all(body(fields[n]).startswith(body(ofields[n])) for n in (9, 10, 11, 14, 15)))
check("sheet field 10 carries the part five progress, field 11 the test results, field 15 the handoff to run 98 and the owed design question",
      f"Tiến độ lượt {AT} ngày {VDAY} (`{CODE}`): phần năm đạt trọn trên SQLite và PostgreSQL lab" in body(fields[10])
      and "hai kết quả có nguồn và ngày, bản tóm tắt tính lúc đọc đúng tổng, tách số đã đối soát khỏi số mới khai" in body(fields[10])
      and "Chưa làm: giao diện phần một đến năm, tài liệu module và đóng L3." in body(fields[10])
      and f"Lượt {F['run']}: thêm {F['new_test_funcs']} hàm phép thử ({F['exec_collected']} thu thập): SQLite {F['sqlite'][1]}/{F['sqlite'][2]} bỏ qua (ba tệp, gồm kiểm kê), lab {F['lab'][1]}/{F['lab'][1]}; {F['lab_failed']} trong {F['lab_tries']} lần chạy lab đỏ vì phép thử (kỳ vọng 23514 ở nơi chính sách dòng trả 42501 trước); đột biến {F['mutations_killed']}/{F['mutations']}" in body(fields[11])
      and f"fingerprint `{FP}`." in body(fields[11])
      and f"Bàn giao từ lượt {F['run']}: mã phần năm ở `{CODE}` (`influence_versions=[1, 2, 3, 4, 5, 6]`); lượt {F['run'] + 1} lấy khóa bằng mã `AD-60`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (ngày đã sửa ở dòng «Lịch»)" in body(fields[15])
      and "Câu hỏi thiết kế còn nợ: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát." in body(fields[15]))
check("field 9 names the measured structure of part five (1 table, 3 policies, 3 trigger functions, 9 SQLite guards, 5 routes with one write except each)",
      f"{CC['tables']} bảng `influence_outcomes`" in body(fields[9]) and f"{CC['policies']} chính sách dòng, {CC['functions']} hàm trigger" in body(fields[9])
      and f"`app/influence_execution_models.py` ({CC['guards']} guard SQLite" in body(fields[9])
      and f"`app/influence_execution.py` ({CC['routes']} route" in body(fields[9])
      and (CC["tables"], CC["policies"], CC["functions"], CC["triggers"], CC["guards"], CC["routes"], CC["excepts"], CC["test_funcs"]) == (1, 3, 3, 3, 9, 5, 2, 22))

lich = row(LEDGER, "| Lịch |")
olich = row(OLD_LEDGER, "| Lịch |")
check("«Lịch» reports enabled 1 active at run 97, ninth consecutive, 97/96 in words, 20 without lock, checked 17:31, #12 at run 98, rà 32 at 98 (was 97)",
      "`enabled` 1, trạng thái `active` ở đầu lượt 97" in lich
      and f"lượt này mở lúc {STARTED}, {F['gap']} phút sau khi lượt 96 nhả khóa lúc {F['prev_release']}" in lich
      and "lượt thứ chín liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi bảy lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi sáu lượt có tiến triển" in lich and "hai mươi lượt không có khóa;" in lich
      and f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich
      and "review 8 gần nhất ở đầu lượt 09:50 ngày 14/12/2026 (lần thứ 11), lần thứ 12 mở ở đầu lượt 98" in lich
      and "lần kế ở đầu lượt 98 (lượt 71 thất bại dời thêm một lượt; sửa ở lượt 97) |" in lich
      and "lần kế ở đầu lượt 97" not in lich and "lần kế ở đầu lượt 97 |" in olich
      and F["app"]["enabled"] == 1 and F["app"]["status"] == "active" and F["review"]["next_review_run"] == F["review"]["next_r32"] == 98)
lab = row(LEDGER, "| Lab |")
olab = row(OLD_LEDGER, "| Lab |")
check("«Lab»: measured at this run, PR & Influence line at level 6, versions log named, the single migrate of run 97, then the text of run 96 onward identical",
      lab.startswith(f"| Lab | Đo ở lượt {AT} ngày {VDAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 6,")
      and "`$W/logs/AD-60f-lab-versions.log`), `amc-auto-model` không chạy" in lab
      and "Lượt 97 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60f-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`); fingerprint được ghi trước migrate. Về lượt 96 (AD-60): `auto_lab.py migrate` đạt hai lần (" in lab
      and lab[lab.index("Về lượt 96 (AD-60):"):] == "Về " + olab[olab.index("Lượt 96 (AD-60):"):].replace("Lượt 96 (AD-60):", "lượt 96 (AD-60):", 1)
      and lab[lab.index("), `amc-auto-model` không chạy"):lab.index("Lượt 97 (AD-60):")] == olab[olab.index("), `amc-auto-model` không chạy"):olab.index("Lượt 96 (AD-60):")])
fp_row = row(LEDGER, "| Fingerprint runtime |")
ofp_row = row(OLD_LEDGER, "| Fingerprint runtime |")
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", ofp_row)
check("«Fingerprint runtime»: the new fingerprint at its append time with 213, then the run-96 fingerprint, 212 marked as of that time, the rest kept",
      OLD_FP and (OLD_FP.group(1), OLD_FP.group(2), OLD_FP.group(3)) == (FPB, "16:52", VDAY)
      and fp_row.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt {F['append_at']} ngày {VDAY} sau khi thêm mã phần năm của AD-60")
      and f"{F['fingerprint_count']} fingerprint trong tệp khóa; trước đó fingerprint `{FPB}` ghi ở lượt {OLD_FP.group(2)} ngày {VDAY} sau khi sửa mã phần bốn của AD-60 theo lab" in fp_row
      and "212 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `7a8addd19178`" in fp_row and "212 fingerprint trong tệp khóa;" not in fp_row
      and fp_row.endswith(ofp_row[ofp_row.index("sau khi sửa mã phần bốn của AD-60 theo lab"):].replace("212 fingerprint trong tệp khóa;", "212 fingerprint trong tệp khóa lúc đó;", 1))
      and F["append_at"] == "17:51")
san = row(LEDGER, "| Sàn test |")
osan = row(OLD_LEDGER, "| Sàn test |")
check("«Sàn test»: new floor on the clean tree of the code commit, +4 passed +4 skipped, «Trước đó» chain kept in the shape of run 96",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {VDAY} trên cây sạch `{CODE}` (mã phần năm của AD-60: `tests/test_influence_execution.py` 22 hàm, 43 thu thập;")
      and f": {F['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (632,42 s). So với sàn trước đó (754 đạt, 470 bỏ qua): thêm 4 đạt và 4 bỏ qua" in san
      and san.endswith("Trước đó, " + osan[len("| Sàn test | Mặc định (SQLite): chạy lại ở "):].replace("trên cây sạch ", "trên cây ", 1)))
kt = row(LEDGER, "| Kiểm thử |")
okt = row(OLD_LEDGER, "| Kiểm thử |")
check("«Kiểm thử»: new floor, rest of the row identical",
      kt.startswith(f"| Kiểm thử | Mặc định {F['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (lượt {AT} ngày {VDAY}, cây `{CODE}`;")
      and kt[kt.index("Số của lượt 15:53 ngày 11/12/2026"):] == okt[okt.index("Số của lượt 15:53 ngày 11/12/2026"):])
mil, omil = row(LEDGER, "| Milestone |"), row(OLD_LEDGER, "| Milestone |")
check("«Milestone» row unchanged in this run (its 00:11 for AD-36 is reported in the checkpoint as a stale row for the reviews)",
      mil == omil and "`AD-36` đóng ở mức L2 ở lượt 00:11 ngày 12/12/2026" in mil)
CHANGED_PREFIXES = ["| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Lịch |", "| Sàn test |", "| Fingerprint runtime |", "| Lab |",
                    "| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |",
                    "**Checkpoint cho lượt kế", "| AD-60 |", "| 9. Technical constraints |", "| 10. Acceptance criteria |", "| 11. Test requirements |", "| 14. Required evidence |",
                    "| 15. Stop, rollback, handoff |", "| MKT-14 ở sandbox (AD-09, lượt 12:04): ", "| Một dòng của ma trận còn phần chưa có phép thử", "| Kiểm thử |", "| Kế tiếp |"]
OL = OLD_LEDGER.split("\n")
changed = [n for n, old in enumerate(OL) if n >= len(L) or L[n] != old]
check("ledger: same number of lines, exactly 22 lines changed, each under a prefix the closing script names, no line added or removed",
      len(L) == len(OL) and len(changed) == 22
      and sorted(next((p for p in CHANGED_PREFIXES if L[n].startswith(p)), "??") for n in changed) == sorted(CHANGED_PREFIXES))

ITEM_ROWS = [line for line in LEDGER.split("\n") if ITEM.match(line)]
OITEM_ROWS = [line for line in OLD_LEDGER.split("\n") if ITEM.match(line)]
tally = {}
for line in ITEM_ROWS:
    state = line.rstrip().split("|")[-2].strip()
    tally[state] = tally.get(state, 0) + 1
r60, or60 = row(LEDGER, "| AD-60 |"), row(OLD_LEDGER, "| AD-60 |")
check("section 7: 62 items, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3; AD-60 row IN_PROGRESS with the part five note; all other rows identical",
      len(ITEM_ROWS) == F["items"]["total"] == 62 and tally == F["items"]["tally"] == {"DONE": 23, "OPEN": 35, "BLOCKED-OWNER": 3, "IN_PROGRESS": 1}
      and r60.rstrip().endswith(f"lượt 97: mã phần năm (đo lường `influence_outcomes`, `declared` → `reconciled` với digest biên lai, tổng hợp tính lúc đọc, migration v6, 4 hàm phép thử, 4/4 đột biến, `{CODE}`); còn giao diện phần một đến năm, tài liệu và đóng L3 | IN_PROGRESS |")
      and sum(line.rstrip().endswith("| IN_PROGRESS |") for line in ITEM_ROWS) == 1
      and r60.startswith(or60.rstrip()[: -len("còn giao diện phần một đến bốn, phần năm, tài liệu và đóng L3 | IN_PROGRESS |")])
      and [line for line in ITEM_ROWS if not line.startswith("| AD-60 |")] == [line for line in OITEM_ROWS if not line.startswith("| AD-60 |")])
check("«Chờ chủ dự án» row identical to HEAD~1 (no new owner question in this run)",
      row(LEDGER, "| Chờ chủ dự án |") == row(OLD_LEDGER, "| Chờ chủ dự án |"))
check("section 9 (M3 block) unchanged", row(LEDGER, "**M3 chốt lúc 01:00 ngày") == row(OLD_LEDGER, "**M3 chốt lúc 01:00 ngày"))
check("sections 1, 3, 4, 5, 6 and 10 byte-identical to HEAD~1",
      all(LEDGER[LEDGER.index(f"## {n}. "):LEDGER.index(f"## {n + 1}. ")] == OLD_LEDGER[OLD_LEDGER.index(f"## {n}. "):OLD_LEDGER.index(f"## {n + 1}. ")] for n in (1, 3, 4, 5, 6, 10)))
mkt = next(line for line in LEDGER.split("\n") if line.startswith("| MKT-14 ở sandbox (AD-09, lượt 12:04): "))
omkt = next(line for line in OLD_LEDGER.split("\n") if line.startswith("| MKT-14 ở sandbox (AD-09, lượt 12:04): "))
check("section 11: the MKT-14 row names the part five code and keeps its remaining risk text",
      f"mã phần năm, đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, ở `{CODE}` từ lượt {AT} ngày {VDAY}; quyết định của khách gắn với digest của nội dung" in mkt
      and mkt[mkt.index("| Người đọc «đã bàn giao» của brief"):] == omkt[omkt.index("| Người đọc «đã bàn giao» của brief"):])
MATRIXOLD = "Hai dòng của ma trận còn phần chưa có phép thử, đóng bằng lý do khi đóng AD-05 (lượt 01:00 ngày 13/12/2026; `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): dòng 5 chờ bộ nhận webhook đầu tiên (AD-56) và trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; bảy dòng còn lại có phép thử."
MATRIXNEW = "Một dòng của ma trận còn phần chưa có phép thử, đóng bằng lý do khi đóng AD-05 (lượt 01:00 ngày 13/12/2026; `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; khi đóng AD-05 còn hai dòng thiếu, dòng 5 cho bộ nhận webhook đầu tiên (AD-56) đã có phép thử sau đó; bảy dòng còn lại có phép thử."
omx = row(OLD_LEDGER, "| Hai dòng của ma trận còn phần chưa có phép thử")
check("section 11: the matrix blocker row corrected by exactly one swap (one row lacks a test, not two; row 5 has its test since run 79 as the row's own history says), the risk row of run 96 kept",
      row(LEDGER, "| Một dòng của ma trận còn phần chưa có phép thử") == swapped(omx, MATRIXOLD, MATRIXNEW)
      and "| Hai dòng của ma trận còn phần chưa có phép thử" not in LEDGER and "dòng 5 có phép thử từ lượt 79 ngày 14/12/2026" in omx
      and len([line for line in LEDGER.split("\n") if line.startswith("| Lượt 96 (AD-60, ghi lúc 17:17 ngày 14/12/2026): route gán người phụ trách")]) == 1)
danglam = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-60 in progress, the code of parts one to five named, run 98 opens with the two reviews then the page",
      danglam.startswith("| Hạng mục đang làm | `AD-60` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15")
      and "4 hàm phép thử, 5/5 đột biến) ở `ecc2f15` từ lượt 17:17 ngày 14/12/2026" in danglam
      and f"mã phần năm (đo lường, migration v6, {F['new_test_funcs']} hàm phép thử, {F['mutations_killed']}/{F['mutations']} đột biến) ở `{CODE}` từ lượt {AT} ngày {VDAY}" in danglam
      and "còn giao diện phần một đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab" in danglam
      and "Việc kế: lượt 98 lấy khóa bằng mã `AD-60`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab." in danglam)
vk = row(LEDGER, "| Việc kế |")
ovk = row(OLD_LEDGER, "| Việc kế |")
check("«Việc kế»: exactly the two swaps of run 97 (the date of the next 32-run review 97 -> 98 with its reason; the next work = two reviews, then the page of five parts, the docs and the closing), the owner list and everything else identical",
      vk == swapped(swapped(ovk, "lần rà 32 kế tiếp ở đầu lượt 97.", "lần rà 32 kế tiếp ở đầu lượt 98 (lượt 71 thất bại dời thêm một lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt 97)."),
                    "Việc kế: viết mã phần năm của `AD-60` (đo lường kết quả: `influence_outcomes`, phép thử cháy trước, migration v6, API), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`)",
                    f"Việc kế: hai lần review ở đầu lượt 98 (review 8 lần thứ 12 và lần rà 32 lần thứ ba), rồi trang `#/influence` của cả năm phần, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `{CODE}`)")
      and "Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10." in vk)
check("the next 32-run review date follows the rule written in the «Lịch» row itself (one run per failed or lock-less run in between; run 71 failed)",
      F["review"]["since8"] == 6 and F["review"]["counters"][5] == 30 and F["review"]["r32_stale"] == 97
      and F["review"]["next_review_run"] == (F["review"]["prev"] + 1) + (8 - 1 - F["review"]["since8"]) and F["review"]["next_r32"] == (F["review"]["prev"] + 1) + (32 - 1 - F["review"]["counters"][5]))
knext, oknext = row(LEDGER, "| Kế tiếp |"), row(OLD_LEDGER, "| Kế tiếp |")
OWNEROLD = "Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng)."
OWNERNEW = "Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10 (cùng danh sách với câu «Chờ chủ dự án» của mục 0; bổ sung ở lượt 97)."
NEXTOLD = "Lượt 96 (17:17): mã phần bốn của AD-60 (việc của sự kiện, hạn mang múi giờ, «quá hạn» tính lúc đọc, migration v5, 4 hàm phép thử, 5/5 đột biến, `ecc2f15`)"
check("«Kế tiếp»: exactly the owner list swap and the run 97 segment at the end, everything else identical",
      knext == swapped(swapped(oknext, OWNEROLD, OWNERNEW), NEXTOLD, NEXTOLD + f"; Lượt 97 ({AT}): mã phần năm của AD-60 (đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, migration v6, 4 hàm phép thử, 4/4 đột biến, `{CODE}`)")
      and knext.rstrip().endswith(f"; Lượt 97 ({AT}): mã phần năm của AD-60 (đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, migration v6, 4 hàm phép thử, 4/4 đột biến, `{CODE}`) |")
      and all(name in row(LEDGER, "| Chờ chủ dự án |") for name in ("XD-01", "XD-02", "AD-40", "AD-49", "AD-50", "AD-51", "AD-52", "AD-35", "G-7", "G-8", "G-9", "G-10")))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
ocp = row(OLD_LEDGER, "**Checkpoint cho lượt kế")
LESSON_NO = sum(1 for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line))
tail, otail = cp[cp.index("Khâu chốt: tệp của hạng mục"):], ocp[ocp.index("Khâu chốt: tệp của hạng mục"):]
check("checkpoint: run 98 takes the lock as AD-60 and opens with the two reviews, the new lesson number, the decision run of part two read from the ledger, PR & Influence at level 6, schedule 96 and 97, check at 98",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 98 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `{CODE}`, `influence_versions=[1, 2, 3, 4, 5, 6]`) và MỞ BẰNG HAI LẦN REVIEW theo dòng «Lịch»: review 8 lần thứ 12")
      and f"bài học {LESSON_NO} của lượt 97" in cp and "quyết định của lượt 94 ở lưu trữ phần B" in cp and "quyết định của lượt 93" not in cp
      and "Giữ quy định review lần thứ 12: tối đa 700" in cp and "Giữ quy định review lần thứ 11" not in cp
      and "mỗi câu một lần đọc mã trạng thái (`raw_sqlstate`)" in cp and "`raw_sequence`" not in cp
      and "của PR & Influence ở mức 6," in cp and "`$W/tmp/r82.py`, `r65.py`, `r97.py` (mẫu lượt viết mã của một hạng mục đã mở)" in cp
      and "lần rà 32 kế ở đầu lượt 98" in cp
      and "dòng «Milestone» ở mục 0 ghi `AD-36` đóng lúc 00:11 ngày 12/12/2026 trong khi dòng M2 ở mục 9 ghi 00:10" in cp
      and tail == otail.replace("Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 95 và lượt 96 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 97, không tự tạo lịch mới.",
                                "Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 96 và lượt 97 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 98, không tự tạo lịch mới.", 1)
                         .replace("của PR & Influence ở mức 5,", "của PR & Influence ở mức 6,", 1))

t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of the former top row (run 96)",
      A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") and A[t + 3] == OA[ot + 2]
      and OA[ot + 2].startswith("| 2026-12-14, 16:22 đến 17:17 | AD-60 |"))
jr = A[t + 2]
check("journal row: 6 cells; names the code commit, 783 lines in 9 files, the lab run red by the test, three red SQLite runs (one cause in the product: the missing read route), 50 lab, 4/4 mutations, the default suite, the read-only ledger reader, the three corrected places",
      jr.count(" | ") == 5 and f"`{CODE}`, {F['insertions']} dòng thêm trong {len(F['files'])} tệp" in jr
      and "1 trong 2 lần chạy lab đỏ vì phép thử, không vì sản phẩm" in jr
      and f"{F['sqlite_failed']} trong {F['sqlite_tries']} lần chạy SQLite đỏ trước khi xanh: trong đó mã còn thiếu route đọc một kết quả" in jr
      and f"PostgreSQL lab {F['lab'][1]} đạt" in jr
      and f"{F['mutations_killed']}/{F['mutations']} đột biến bị bắt (`r97_mutate.py`: {F['mutations_except']} đột biến trên {CC['excepts']} nhánh `except` phần năm" in jr
      and f"{F['collected']} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 632,42 s, xong lúc {D['ended']})" in jr
      and f"trọn {F['lines_read']} dòng bọc ({F['lines_nonempty']} dòng không trống)" in jr
      and "97 thành 98: lượt 71 thất bại dời thêm một lượt, theo quy tắc của dòng «Lịch»" in jr
      and "Ba chỗ lỗi thời của chính sổ sửa bằng phép thay có đối chiếu" in jr)
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
odt = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one design decision sits on top of part B, then the former top row (the decision of run 96)",
      A[dt + 2].startswith("| 14/12/2026 | Cách phần năm của `AD-60` giữ số đo trung thực") and A[dt + 2].count(" | ") == 5
      and A[dt + 2].rstrip().endswith("| Vòng tự động |") and A[dt + 3] == OA[odt + 2] and OA[odt + 2].startswith("| 14/12/2026 | Cách phần bốn của `AD-60`")
      and "Chưa có đường sửa một số khai đã ghi nhưng chưa đối soát" in A[dt + 2] and "tổng hợp tính lúc đọc và tách số đã đối soát khỏi số mới khai, không lưu" in A[dt + 2])
added_a = [line for line in A if line not in OA]
check("archive: exactly 4 added lines (journal, decision, two measurement rows) and nothing else changed",
      len(A) == len(OA) + 4 and len(added_a) == 4
      and sum(line.startswith("| 14/12/2026 | Cách phần năm của `AD-60`") for line in added_a) == 1
      and sum(line.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {VDAY} |") for line in added_a) == 1
      and sum(line.startswith(f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {VDAY};") for line in added_a) == 1
      and [line for line in A if not (line.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") or line in added_a[1:])] == OA)
mr = next(line for line in added_a if line.startswith("| Bộ mặc định trên SQLite"))
check("default suite measurement row: 1232 collected, 758 passed, 474 skipped, 43 subtests, 632,42 s, newest fingerprint with 213 keys after the fingerprint of run 96",
      mr.count(" | ") == 1 and f"{F['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (632,42 s; chạy với `-q`)" in mr
      and f"Fingerprint runtime mới `{FP}` ({F['fingerprint_count']} fingerprint trong tệp khóa) ghi ở lượt {F['append_at']}" in mr
      and f"trước `{FPB}` của lượt 96" in mr and f"({F['new_test_funcs']} hàm mới dùng fixture `api` cho {F['new_test_funcs']} đạt và {F['new_test_funcs']} bỏ qua)" in mr)
lr = next(line for line in added_a if line.startswith("| `tests/test_influence_execution.py` + `tests/test_influence.py`"))
check("lab/sqlite measurement row: lab final and lab run two, red 4 failed 4 skipped in 10.12 s, widths 13, mutations 4 of 4 (3 on the two except branches, 1 on the summary split)",
      lr.count(" | ") == 1 and f"PostgreSQL lab: {F['lab'][1]} đạt, 0 bỏ qua, 0 lỗi ({F['lab'][4]} s" in lr and f"trước đó lần hai trên cùng mã: {F['lab_two'][1]} đạt, {F['lab_two'][4]} s" in lr
      and f"Lần cháy trước mã: {RL[0]} lỗi, {RL[2]} bỏ qua ({RL[4]} s)" in lr and f"Bề rộng {F['widths']} cột varchar: 0 cột quá hẹp" in lr
      and f"{F['mutations']} đột biến, {F['mutations_killed']} bị bắt ({F['mutations_except']} đột biến trên {CC['excepts']} nhánh `except` của phần năm: route ghi kết quả hai lần, route ghi biên lai một lần; một đột biến của phép tách tổng đã đối soát khỏi tổng mới khai" in lr)
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
onumbered = [line for line in OLD_LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons: 145 numbered, the new one is number 145 about the row policy answering before the CHECK constraints on INSERT (run 97), every other line identical",
      len(numbered) == 145 and len(onumbered) == 144 and numbered[:-1] == onumbered
      and numbered[-1].startswith(f"{LESSON_NO}. Trên PostgreSQL lab, với INSERT chính sách dòng (WITH CHECK) được kiểm trước các ràng buộc CHECK") and numbered[-1].endswith("Lượt 97.")
      and [line for line in LESSONS.split("\n") if line != numbered[-1]] == OLD_LESSONS.split("\n"))
scan = (EVIDENCE / "token-scan-97.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)",
      "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60f-run-begin.out']" in scan)
release = log("AD-60f-release.log")
check(f"release log clean, own token matched, no lock left, released {RELEASE} after {HELD} minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run lock: none" in release and f"age={HELD} minutes" in release and "token của lượt này khớp token trong tệp khóa: yes" in release
      and "trùng khít: yes" in release and "cây sạch sau commit ghi sổ: yes" in release
      and "run-revoke" not in release.replace("(không gọi run-revoke)", "") and not (W / "lab" / "RUN.lock").exists())
receipt = (EVIDENCE / "close-receipt-97.txt").read_text(encoding="utf-8")
check("close receipt of run 97 equals the release log and carries the run 97 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith(f"=== AD-60 mã phần năm (đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, migration v6, {CODE})"))
guard = (EVIDENCE / "guard-97.log").read_text(encoding="utf-8")
check("guard clean: counters, 62 items, DONE 23, 6 protected sections identical, the five changed sections, archive +4, diff scan clean",
      f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 11. Rủi ro và blocker', '## 12. Bảng điều khiển và chi phí']" in guard
      and f"archive numstat: 0 removed, {len(added_a)} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-60f-shape.log")
check("shape check: 3 files, 0 unterminated rows, the new archive row has 6 cells",
      len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

"""Run 96, read-only: spot check committed records (code of AD-60 part four) against closing-facts-96.json, labels-96.txt,
Git, backup and logs. Expectations are taken from the facts file, from Git (HEAD~1) and from the logs; typed phrases
are copied from the strings of r96.py.
Usage: r96_spotcheck.py <repo> <W>"""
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


EVIDENCE = W / "evidence" / "AD-60"
FACTS = json.loads((EVIDENCE / "closing-facts-96.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-96.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dates as dd/mm/yyyy except in the ISO row «Lượt trước»
CODE, PREV, F = FACTS["code"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
D, CC, FP, FPB, FPD = F["default"], F["code_counts"], F["fingerprint"], F["fingerprint_before"], F["fingerprint_draft"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
OLD_LESSONS = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
OA = OLD_ARCHIVE.split("\n")
ITEM = re.compile(r"^\| (?:AD|XD)-\d+[a-z]? \| ")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log("AD-60e-lock.txt")).group(1)
WROTE_AT = datetime.fromtimestamp(os.path.getmtime(W / "logs" / "AD-60e-r96-write.log")).strftime("%H:%M:%S")
HELD = (seconds(RELEASE) - seconds(LOCKFULL)) // 60

check("facts file: run 96, item AD-60, 0 model calls, code ecc2f15 on top of 9695402, 5 of 5 mutations killed (4 + 1), 0 BUSY lines, hold minutes measured from the write time",
      F["run"] == 96 and F["item"] == "AD-60" and CODE == "ecc2f15" and PREV == "9695402" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and (F["mutations"], F["mutations_killed"], F["mutations_killed_first"], F["mutations_killed_again"]) == (5, 5, 4, 1) and F["tally_delta"] == 0
      and F["hold_minutes"] == (seconds(WROTE_AT) - seconds(LOCKFULL)) // 60, (F["calls"], F["hold_minutes"], WROTE_AT))
check("counters increment total/progressed/since-8/since-32; failed and without-lock kept",
      CA == [96, 95, 1, 20, 6, 30] and CB == [95, 94, 1, 20, 5, 29], (CA, CB))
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
check("code commit holds exactly the 9 files named in the facts and adds 759 lines",
      sorted(r[2] for r in numstat) == sorted(F["files"]) and len(F["files"]) == 9 and sum(int(r[0]) for r in numstat) == F["insertions"] == 759)
DT = log("AD-60e-default.log")
check("default suite log: clean tree of the code commit, exit 0, 754 passed, 470 skipped, 43 subtests, no FAILED line, ended 17:12",
      DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 |") and "on the clean tree of the item commit" in DT.split("\n")[0] and "pytest exit=0" in DT
      and "ended 17:12" in DT
      and D == {"passed": 754, "skipped": 470, "seconds": "745.82", "exit": 0, "subtests": 43, "line": "754 passed, 470 skipped, 43 subtests passed in 745.82s", "ended": "17:12"}
      and D["line"] in DT and not any(line.startswith("FAILED") for line in DT.split("\n")))
RL = F["red"]
check("lab-final 42 passed, lab run two 42 passed, sqlite-6 21 passed 22 skipped, red log 4 failed 4 skipped, mutation logs 4 of 5 and 1 of 1 with the tree restored",
      f"{F['lab'][1]} passed in {F['lab'][4]}s" in log("AD-60e-lab-final.log") and f"{F['lab_two'][1]} passed in {F['lab_two'][4]}s" in log("AD-60e-lab-2.log")
      and f"{F['sqlite'][1]} passed, {F['sqlite'][2]} skipped in {F['sqlite'][4]}s" in log("AD-60e-sqlite-6.log")
      and RL == ["4", "0", "4", "0", "9.89"] and "4 failed, 4 skipped, 27 deselected in 9.89s" in log("AD-60e-red.log")
      and "RESULT: 4 of 5 mutations killed" in log("AD-60e-mutations.log") and "tree after the mutations: []" in log("AD-60e-mutations.log")
      and "RESULT: 1 of 1" in log("AD-60e-mutations-b.log") and "tree after the mutation: []" in log("AD-60e-mutations-b.log")
      and (F["lab_tries"], F["lab_failed"], F["sqlite_tries"], F["sqlite_failed"]) == (2, 1, 6, 4)
      and "4 failed, 38 passed in 149.31s" in log("AD-60e-lab-1.log"))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check("runtime lock file at HEAD: 212 fingerprints, newest equals the facts and the prefix of the records commit message, before it the draft of this run, before it 84cea00c2f91",
      len(keys) == F["fingerprint_count"] == 212 and keys[-1][:12] == FP and keys[-2][:12] == FPD and keys[-3][:12] == FPB == "84cea00c2f91"
      and len({FP, FPD, FPB}) == 3 and f"fingerprint {FP[:8]}" in git("log", "-1", "--format=%B") and git("show", "--stat", "--format=", CODE).count("registry-runtime.lock.json") == 1)
check("widths 10 ok and 0 narrow, inventory 1 passed, lab versions show the influence line at [1, 2, 3, 4, 5], each fingerprint recorded before its migrate, the draft objects removed in between",
      sum(1 for line in log("AD-60e-widths-2.log").split("\n") if line.startswith("ok ")) == F["widths"] == 10 and "BAD widths: 0" in log("AD-60e-widths-2.log")
      and "1 passed" in log("AD-60e-inventory.log") and "influence [1, 2, 3, 4, 5]" in log("AD-60e-lab-versions-2.log")
      and "RESULT: APPROVABLE" in log("AD-60e-fp-check-pre.out") and "RESULT: APPROVED" in log("AD-60e-fp-append.out")
      and "RESULT: APPROVABLE" in log("AD-60e-fp-check-3.log") and "RESULT: APPROVED" in log("AD-60e-fp-append-2.out") and "RESULT: APPROVED" in log("AD-60e-fp-check-4.log")
      and "Migrations and releases are current." in log("AD-60e-lab-migrate.log") and "Migrations and releases are current." in log("AD-60e-lab-migrate-2.log")
      and os.path.getmtime(W / "logs" / "AD-60e-fp-append.out") < os.path.getmtime(W / "logs" / "AD-60e-lab-migrate.log")
      < os.path.getmtime(W / "logs" / "AD-60e-lab-1.log") < os.path.getmtime(W / "logs" / "AD-60e-reinstall.log")
      < os.path.getmtime(W / "logs" / "AD-60e-fp-append-2.out") < os.path.getmtime(W / "logs" / "AD-60e-lab-migrate-2.log") < os.path.getmtime(W / "logs" / "AD-60e-lab-2.log")
      and "rows removed with the draft objects: 7" in log("AD-60e-reinstall.log")
      and "assignee_id" in git("show", CODE, "--", "tests/test_body_identifier_inventory.py")
      and "CREATE FUNCTION amc_acl.influence_staff(t text, u text) RETURNS boolean\nLANGUAGE sql STABLE SECURITY DEFINER" in (repo / "migrations" / "influence" / "005_event_tasks.sql").read_text(encoding="utf-8")
      and "All checks passed!" in log("AD-60e-ruff-2.log"))

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 96, AD-60 in progress, the part four code, both arms, 5/5 mutations, the new floor, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Mã phần bốn (`{CODE}`)")
      and "`influence_event_tasks`: tiêu đề, hạn mang múi giờ" in prev_row and "`005_event_tasks.sql` mức 5 với `amc_acl.influence_staff`" in prev_row
      and "SQLite 21 đạt / 22 bỏ qua, PostgreSQL lab 42 đạt; 5/5 đột biến bị bắt (`r96_mutate.py`, `r96_mutate_b.py`)" in prev_row
      and f"Bộ mặc định trên cây sạch `{CODE}`: {F['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi (745,82 s), sàn tăng 4 đạt và 4 bỏ qua" in prev_row
      and f"fingerprint `{FP}` ghi trước mỗi lần migrate" in prev_row and "`enabled` 1, `active` ở đầu lượt |" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("counter note still names review 11 at 09:50",
      row(LEDGER, "| Trong đó có tiến triển |") == "| Trong đó có tiến triển | 95 | Không |"
      and row(LEDGER, "| Lượt có tiến triển từ review 8 gần nhất |") == "| Lượt có tiến triển từ review 8 gần nhất | 6 | Sau review quản trị lần thứ 11; review gần nhất ở đầu lượt 09:50 ngày 14/12/2026 |")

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
check("sheet field 10 carries the part four progress and the defect found by the lab, field 11 the test results, field 15 the handoff to run 97",
      f"Tiến độ lượt {AT} ngày {VDAY} (`{CODE}`): phần bốn đạt trọn trên SQLite và PostgreSQL lab" in body(fields[10])
      and "việc quá hạn hiện đúng ở lần đọc; khách sửa nhận 404" in body(fields[10])
      and "Lab bắt một lỗi sản phẩm: hỏi vai trò của người phụ trách khác trong phiên của người viết trả rỗng với editor, sửa bằng `amc_acl.influence_staff`." in body(fields[10])
      and "Chưa làm: giao diện phần một đến bốn, phần năm, tài liệu module và đóng L3." in body(fields[10])
      and f"Lượt {F['run']}: thêm {F['new_test_funcs']} hàm phép thử ({F['exec_collected']} thu thập): SQLite {F['sqlite'][1]}/{F['sqlite'][2]} bỏ qua, lab {F['lab'][1]}/{F['lab'][1]}; {F['lab_failed']} trong {F['lab_tries']} lần chạy lab đỏ (một lỗi sản phẩm do lab bắt và một lỗi câu lệnh SQL thô của phép thử); đột biến {F['mutations_killed']}/{F['mutations']}" in body(fields[11])
      and f"fingerprint `{FP}`" in body(fields[11])
      and f"Bàn giao từ lượt {F['run']}: mã phần bốn ở `{CODE}` (`influence_versions=[1, 2, 3, 4, 5]`); lượt {F['run'] + 1} lấy khóa bằng mã `AD-60` viết mã phần năm" in body(fields[15]))
check("field 9 names the measured structure of part four (1 table, 3 policies, 4 trigger functions and the staff lookup function, 9 SQLite guards, 5 routes with one write except each)",
      f"{CC['tables']} bảng `influence_event_tasks`" in body(fields[9]) and f"{CC['policies']} chính sách dòng, {CC['triggers']} hàm trigger, và hàm `amc_acl.influence_staff`" in body(fields[9])
      and f"`app/influence_execution_models.py` ({CC['guards']} guard SQLite" in body(fields[9])
      and f"`app/influence_execution.py` ({CC['routes']} route; mỗi route ghi một nhánh `except DBAPIError`" in body(fields[9])
      and (CC["tables"], CC["policies"], CC["functions"], CC["triggers"], CC["guards"], CC["routes"], CC["excepts"]) == (1, 3, 5, 4, 9, 5, 3))

lich = row(LEDGER, "| Lịch |")
check("«Lịch» reports enabled 1 active at run 96, eighth consecutive, 96/95 in words, 20 without lock, checked 16:22, #12 at run 98, rà 32 at 97",
      "`enabled` 1, trạng thái `active` ở đầu lượt 96" in lich
      and f"lượt này mở lúc {STARTED}, {F['gap']} phút sau khi lượt 95 nhả khóa lúc {F['prev_release']}" in lich
      and "lượt thứ tám liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi sáu lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi lăm lượt có tiến triển" in lich and "hai mươi lượt không có khóa;" in lich
      and f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich
      and f"review 8 gần nhất ở đầu lượt 09:50 ngày {VDAY} (lần thứ 11), lần thứ 12 mở ở đầu lượt 98" in lich and "lần kế ở đầu lượt 97 |" in lich
      and F["app"]["enabled"] == 1 and F["app"]["status"] == "active")

lab = row(LEDGER, "| Lab |")
olab = row(OLD_LEDGER, "| Lab |")
check("«Lab»: measured at this run, PR & Influence line at level 5, versions log named, the two migrates of run 96, then the text of run 95 onward identical",
      lab.startswith(f"| Lab | Đo ở lượt {AT} ngày {VDAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 5,")
      and "`$W/logs/AD-60e-lab-versions-2.log`), `amc-auto-model` không chạy" in lab
      and "Lượt 96 (AD-60): `auto_lab.py migrate` đạt hai lần (`$W/logs/AD-60e-lab-migrate.log` cài bản nháp mức 5; `$W/logs/AD-60e-lab-migrate-2.log` cài lại bản đã sửa sau khi gỡ các đối tượng nháp bằng `$W/tmp/r96_reinstall.py`, `amc_acl.influence_versions=[1, 2, 3, 4, 5]`); fingerprint được ghi trước mỗi lần migrate (`$W/logs/AD-60e-fp-append.out`, `$W/logs/AD-60e-fp-append-2.out`). Về lượt 95 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60d-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4]`); fingerprint được ghi trước migrate. " in lab
      and lab[lab.index("Về lượt 94 (AD-60):"):] == olab[olab.index("Về lượt 94 (AD-60):"):]
      and lab[lab.index("), `amc-auto-model` không chạy"):lab.index("Lượt 96 (AD-60):")] == olab[olab.index("), `amc-auto-model` không chạy"):olab.index("Lượt 95 (AD-60):")])
fp_row = row(LEDGER, "| Fingerprint runtime |")
ofp_row = row(OLD_LEDGER, "| Fingerprint runtime |")
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", ofp_row)
check("«Fingerprint runtime»: the new fingerprint at its append time with 212, then the draft fingerprint of this run, then the run-95 fingerprint, 210 marked as of that time, the rest kept",
      OLD_FP and (OLD_FP.group(1), OLD_FP.group(2), OLD_FP.group(3)) == (FPB, "15:46", VDAY)
      and fp_row.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt {F['append_at']} ngày {VDAY} sau khi sửa mã phần bốn của AD-60 theo lab")
      and f"{F['fingerprint_count']} fingerprint trong tệp khóa; trước đó fingerprint `{FPD}` ghi ở lượt {F['append_first']} ngày {VDAY} cho bản nháp của cùng mã, trước khi vào lab; trước đó fingerprint `{FPB}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}" in fp_row
      and "210 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `549535bc7415`" in fp_row
      and fp_row.endswith(ofp_row[ofp_row.index("sau khi thêm mã phần hai của AD-60"):].replace("210 fingerprint trong tệp khóa;", "210 fingerprint trong tệp khóa lúc đó;", 1))
      and F["append_first"] < F["append_at"])
san = row(LEDGER, "| Sàn test |")
osan = row(OLD_LEDGER, "| Sàn test |")
check("«Sàn test»: new floor on the clean tree of the code commit, +4 passed +4 skipped, «Trước đó» chain kept in the shape of run 95",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {VDAY} trên cây sạch `{CODE}` (mã phần bốn của AD-60: `tests/test_influence_execution.py` 18 hàm, 35 thu thập;")
      and f": {F['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (745,82 s). So với sàn trước đó (750 đạt, 466 bỏ qua): thêm 4 đạt và 4 bỏ qua" in san
      and san.endswith("Trước đó, " + osan[len("| Sàn test | Mặc định (SQLite): chạy lại ở "):].replace("trên cây sạch ", "trên cây ", 1)))
kt = row(LEDGER, "| Kiểm thử |")
okt = row(OLD_LEDGER, "| Kiểm thử |")
check("«Kiểm thử»: new floor, rest of the row identical",
      kt.startswith(f"| Kiểm thử | Mặc định {F['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (lượt {AT} ngày {VDAY}, cây `{CODE}`;")
      and kt[kt.index("Số của lượt 15:53 ngày 11/12/2026"):] == okt[okt.index("Số của lượt 15:53 ngày 11/12/2026"):])
mil, omil = row(LEDGER, "| Milestone |"), row(OLD_LEDGER, "| Milestone |")
check("«Milestone» row: one stale clause corrected (AD-56 closed at L3 at 00:36 on 14/12/2026), everything else identical",
      mil == omil.replace("phần còn thiếu có hạng mục AD-56, AD-52)", "phần còn thiếu có hạng mục AD-56, đóng ở mức L3 trong lab ở lượt 00:36 ngày 14/12/2026, và AD-52)", 1)
      and omil.count("phần còn thiếu có hạng mục AD-56, AD-52)") == 1 and "`AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đóng ở mức L3 trong lab ở lượt 00:36 ngày 14/12/2026" in LEDGER)
CHANGED_PREFIXES = ["| Milestone |", "| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Lịch |", "| Sàn test |", "| Fingerprint runtime |", "| Lab |",
                    "| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |",
                    "**Checkpoint cho lượt kế", "| AD-60 |", "| 9. Technical constraints |", "| 10. Acceptance criteria |", "| 11. Test requirements |", "| 14. Required evidence |",
                    "| 15. Stop, rollback, handoff |", "| MKT-14 ở sandbox (AD-09, lượt 12:04): ", "| Kiểm thử |", "| Kế tiếp |"]
OL = OLD_LEDGER.split("\n")
# Positional comparison: the one inserted line (the risk row) would otherwise count as every changed line's partner.
RISK_PREFIX = f"| Lượt {F['run']} (AD-60, ghi lúc {AT} ngày {VDAY}): route gán người phụ trách"
risk_pos = [n for n, line in enumerate(L) if line.startswith(RISK_PREFIX)]
assert len(risk_pos) == 1, risk_pos
changed = [old for n, old in enumerate(OL) if (L[n] if n < risk_pos[0] else L[n + 1]) != old]
added = [L[risk_pos[0]]]
check("ledger: exactly 22 lines changed, each under a prefix the closing script names, and one line added (the risk row)",
      len(changed) == 22 and len(added) == 1 and len(L) == len(OL) + 1
      and sorted(next(p for p in CHANGED_PREFIXES if line.startswith(p)) for line in changed) == sorted(CHANGED_PREFIXES)
      and added[0].startswith(RISK_PREFIX))

ITEM_ROWS = [line for line in LEDGER.split("\n") if ITEM.match(line)]
OITEM_ROWS = [line for line in OLD_LEDGER.split("\n") if ITEM.match(line)]
tally = {}
for line in ITEM_ROWS:
    state = line.rstrip().split("|")[-2].strip()
    tally[state] = tally.get(state, 0) + 1
r60 = row(LEDGER, "| AD-60 |")
check("section 7: 62 items, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3; AD-60 row IN_PROGRESS with the part four note; all other rows identical",
      len(ITEM_ROWS) == F["items"]["total"] == 62 and tally == F["items"]["tally"] == {"DONE": 23, "OPEN": 35, "BLOCKED-OWNER": 3, "IN_PROGRESS": 1}
      and r60.rstrip().endswith(f"lượt 96: mã phần bốn (việc của sự kiện `influence_event_tasks`, hạn mang múi giờ, người phụ trách, `todo` → `done`, «quá hạn» tính lúc đọc, migration v5, 4 hàm phép thử, 5/5 đột biến, `{CODE}`); còn giao diện phần một đến bốn, phần năm, tài liệu và đóng L3 | IN_PROGRESS |")
      and sum(line.rstrip().endswith("| IN_PROGRESS |") for line in ITEM_ROWS) == 1
      and r60.startswith(row(OLD_LEDGER, "| AD-60 |").rstrip()[: -len("còn giao diện phần một đến ba, các phần bốn và năm, tài liệu và đóng L3 | IN_PROGRESS |")])
      and [line for line in ITEM_ROWS if not line.startswith("| AD-60 |")] == [line for line in OITEM_ROWS if not line.startswith("| AD-60 |")])
check("«Chờ chủ dự án» row identical to HEAD~1 (no new owner question in this run)",
      row(LEDGER, "| Chờ chủ dự án |") == row(OLD_LEDGER, "| Chờ chủ dự án |"))
check("section 9 (M3 block) unchanged", row(LEDGER, "**M3 chốt lúc 01:00 ngày") == row(OLD_LEDGER, "**M3 chốt lúc 01:00 ngày"))
check("sections 1, 3, 4, 5, 6 and 10 byte-identical to HEAD~1",
      all(LEDGER[LEDGER.index(f"## {n}. "):LEDGER.index(f"## {n + 1}. ")] == OLD_LEDGER[OLD_LEDGER.index(f"## {n}. "):OLD_LEDGER.index(f"## {n + 1}. ")] for n in (1, 3, 4, 5, 6, 10)))
mkt = next(line for line in LEDGER.split("\n") if line.startswith("| MKT-14 ở sandbox (AD-09, lượt 12:04): "))
omkt = next(line for line in OLD_LEDGER.split("\n") if line.startswith("| MKT-14 ở sandbox (AD-09, lượt 12:04): "))
check("section 11: the MKT-14 row names the part four code and keeps its remaining risk text",
      f"mã phần bốn, việc của sự kiện với hạn mang múi giờ và «quá hạn» tính lúc đọc, ở `{CODE}` từ lượt {AT} ngày {VDAY}; quyết định của khách gắn với digest của nội dung" in mkt
      and mkt[mkt.index("| Người đọc «đã bàn giao» của brief"):] == omkt[omkt.index("| Người đọc «đã bàn giao» của brief"):])
risk_at = next(n for n, line in enumerate(L) if line.startswith(f"| Lượt {F['run']} (AD-60, ghi lúc {AT} ngày {VDAY}): route gán người phụ trách"))
check("section 11: one new risk row, right after the two-hour rule row, four cells, about the support desk lookup (read in code, not reproduced on the lab)",
      risk_at > 0 and L[risk_at - 1].startswith("| Quy tắc hai giờ của khóa (ghi ở lượt 13:13 ngày 13/12/2026): ") and L[risk_at + 1].strip() == ""
      and L[risk_at].count(" | ") == 3 and L[risk_at].rstrip().endswith("| Vòng tự động | Mở từ lượt 96; kết luận từ đọc mã và chính sách, chưa tái hiện qua route trên lab; chưa có hạng mục riêng, chưa sửa mã |")
      and "`assign_ticket`" in L[risk_at] and "`membership_read`" in L[risk_at] and "`amc_acl.influence_staff`" in L[risk_at]
      and "def assign_ticket(" in (repo / "app" / "support_ops.py").read_text(encoding="utf-8")
      and 'assignee = db.get(Membership, {"tenant_id": tenant_id, "user_id": body.assignee_id})' in (repo / "app" / "support_ops.py").read_text(encoding="utf-8"))
danglam = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-60 in progress, the code of parts one to four named, the part two mutation count brought up to date, run 97 writes part five",
      danglam.startswith("| Hạng mục đang làm | `AD-60` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15")
      and "4 hàm phép thử, 6/6 đột biến; phép thử chèn đối thủ assert câu chữ từ lượt 95) ở `08940d2`" in danglam
      and f"mã phần bốn (hậu cần sự kiện, migration v5, {F['new_test_funcs']} hàm phép thử, {F['mutations_killed']}/{F['mutations']} đột biến) ở `{CODE}` từ lượt {AT} ngày {VDAY}" in danglam
      and "4/6 đột biến" not in danglam
      and "Việc kế: lượt 97 lấy khóa bằng mã `AD-60` và viết mã phần năm (đo lường kết quả)." in danglam)
vk = row(LEDGER, "| Việc kế |")
ovk = row(OLD_LEDGER, "| Việc kế |")
check("«Việc kế»: the owner list names XD-01, AD-40 and G-10 as the «Chờ chủ dự án» row does, part five is the next work, the old part four clause gone, the rest identical",
      "Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10." in vk
      and vk[:vk.index("Chờ chủ dự án:")] == ovk[:ovk.index("Chờ chủ dự án:")]
      and vk[vk.index("Kế thừa: AD-39"):vk.index("Việc kế: viết mã phần năm")] == ovk[ovk.index("Kế thừa: AD-39"):ovk.index("Việc kế: viết mã phần bốn")]
      and f"Việc kế: viết mã phần năm của `AD-60` (đo lường kết quả: `influence_outcomes`, phép thử cháy trước, migration v6, API), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `{CODE}`)" in vk
      and "Việc kế: viết mã phần bốn của `AD-60`" not in vk
      and vk[vk.index("rồi AD-59 theo review 8 lần thứ"):] == ovk[ovk.index("rồi AD-59 theo review 8 lần thứ"):]
      and all(name in row(LEDGER, "| Chờ chủ dự án |") for name in ("XD-01", "XD-02", "AD-40", "AD-49", "AD-50", "AD-51", "AD-52", "AD-35", "G-7", "G-8", "G-9", "G-10")))
check("«Kế tiếp» ends with the run 96 segment",
      row(LEDGER, "| Kế tiếp |").rstrip().endswith(f"Lượt 96 ({AT}): mã phần bốn của AD-60 (việc của sự kiện, hạn mang múi giờ, «quá hạn» tính lúc đọc, migration v5, 4 hàm phép thử, 5/5 đột biến, `{CODE}`) |"))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
ocp = row(OLD_LEDGER, "**Checkpoint cho lượt kế")
LESSON_NO = sum(1 for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line))
tail, otail = cp[cp.index("Khâu chốt: tệp của hạng mục"):], ocp[ocp.index("Khâu chốt: tệp của hạng mục"):]
check("checkpoint: run 97 takes the lock as AD-60 and writes part five, the new lesson number, the staff lookup rule, PR & Influence at level 5, schedule 95 and 96, check at 97",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 97 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; mã phần một ở `7f27941`, mã phần hai ở `08940d2`, mã phần ba ở `2d4fb97`, mã phần bốn ở `{CODE}`, `influence_versions=[1, 2, 3, 4, 5]`) và viết mã **phần năm: đo lường kết quả**")
      and f"bài học {LESSON_NO} của lượt 96" in cp and "`amc_acl.influence_staff(tenant, user)` đã có từ phần bốn" in cp
      and "Câu hỏi mang theo từ phần hai (xem lại khi làm phần năm)" in cp
      and "migration của phần năm (tệp kế tiếp của `migrations/influence/`, `amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`)" in cp and "của PR & Influence ở mức 5," in cp
      and "`$W/tmp/r95.py` và `r96.py` (mẫu lượt viết mã của một hạng mục đã mở)" in cp
      and tail == otail.replace("Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 94 và lượt 95 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 96, không tự tạo lịch mới.",
                                "Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 95 và lượt 96 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 97, không tự tạo lịch mới.", 1)
                         .replace("của PR & Influence ở mức 4,", "của PR & Influence ở mức 5,", 1))

t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of the former top row (run 95)",
      A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") and A[t + 3] == OA[ot + 2]
      and OA[ot + 2].startswith("| 2026-12-14, 15:23 đến 16:14 | AD-60 |"))
jr = A[t + 2]
check("journal row: 6 cells; names the code commit, 759 lines in 9 files, the first lab run red because of a product defect and a test bug, four red SQLite runs caused by the test, 42 lab, 5/5 mutations, the default suite, the read-only ledger reader",
      jr.count(" | ") == 5 and f"`{CODE}`, {F['insertions']} dòng thêm trong {len(F['files'])} tệp" in jr
      and "Lần chạy lab thứ nhất đỏ vì lỗi sản phẩm và lỗi phép thử" in jr and "sửa bằng hàm `amc_acl.influence_staff` ở chính sách, trigger và route" in jr
      and f"{F['sqlite_failed']} trong {F['sqlite_tries']} lần SQLite đỏ vì phép thử" in jr and "PostgreSQL lab 42 đạt" in jr
      and "5/5 đột biến bị bắt (`r96_mutate.py`: 4 trong 5 ở lần đầu; `r96_mutate_b.py`: đột biến còn lại với phép thử quá hạn)" in jr
      and f"{F['collected']} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 745,82 s, xong lúc {D['ended']})" in jr
      and f"trọn {F['lines_read']} dòng bọc ({F['lines_nonempty']} dòng không trống)" in jr)
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
odt = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one design decision sits on top of part B, then the former top row (the decision of run 95)",
      A[dt + 2].startswith("| 14/12/2026 | Cách phần bốn của `AD-60` giữ việc và hạn của sự kiện") and A[dt + 2].count(" | ") == 5
      and A[dt + 2].rstrip().endswith("| Vòng tự động |") and A[dt + 3] == OA[odt + 2] and OA[odt + 2].startswith("| 14/12/2026 | Cách phần ba của `AD-60`")
      and "`amc_acl.influence_staff`" in A[dt + 2] and "chính sách `membership_read` chỉ cho editor đọc dòng thành viên của chính họ" in A[dt + 2])
added_a = [line for line in A if line not in OA]
check("archive: exactly 4 added lines (journal, decision, two measurement rows) and nothing else changed",
      len(A) == len(OA) + 4 and len(added_a) == 4
      and sum(line.startswith("| 14/12/2026 | Cách phần bốn của `AD-60`") for line in added_a) == 1
      and sum(line.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {VDAY} |") for line in added_a) == 1
      and sum(line.startswith(f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {VDAY};") for line in added_a) == 1
      and [line for line in A if not (line.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") or line in added_a[1:])] == OA)
mr = next(line for line in added_a if line.startswith("| Bộ mặc định trên SQLite"))
check("default suite measurement row: 1224 collected, 754 passed, 470 skipped, 43 subtests, 745,82 s, newest fingerprint with 212 keys after the draft fingerprint",
      mr.count(" | ") == 1 and f"{F['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (745,82 s; chạy với `-q`)" in mr
      and f"Fingerprint runtime mới `{FP}` ({F['fingerprint_count']} fingerprint trong tệp khóa) ghi ở lượt {F['append_at']}" in mr
      and f"sau fingerprint `{FPD}` của bản nháp ghi ở lượt {F['append_first']}" in mr)
lr = next(line for line in added_a if line.startswith("| `tests/test_influence_execution.py` + `tests/test_influence.py`"))
check("lab/sqlite measurement row: lab final and lab run two, red 4 failed 4 skipped in 9.89 s, widths 10, mutations 5 of 5 with the reason of the rerun",
      lr.count(" | ") == 1 and f"PostgreSQL lab: {F['lab'][1]} đạt, 0 bỏ qua, 0 lỗi ({F['lab'][4]} s" in lr and f"trước đó lần hai trên cùng mã: {F['lab_two'][1]} đạt, {F['lab_two'][4]} s" in lr
      and f"Lần cháy trước mã: {RL[0]} lỗi, {RL[2]} bỏ qua ({RL[4]} s)" in lr and f"Bề rộng {F['widths']} cột varchar: 0 cột quá hẹp" in lr
      and f"{F['mutations']} đột biến, {F['mutations_killed']} bị bắt (4 đột biến trên 3 nhánh `except` của phần bốn, mỗi route một nhánh; một đột biến của phép tra người phụ trách trên PostgreSQL: sống sót ở phép thử cách ly" in lr)
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
onumbered = [line for line in OLD_LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons: 144 numbered, the new one is number 144 about the role lookup of another member under the writer's RLS (run 96), every other line identical",
      len(numbered) == 144 and len(onumbered) == 143 and numbered[:-1] == onumbered
      and numbered[-1].startswith(f"{LESSON_NO}. Trên PostgreSQL lab, hỏi vai trò của một người dùng KHÁC") and numbered[-1].endswith("Lượt 96.")
      and [line for line in LESSONS.split("\n") if line != numbered[-1]] == OLD_LESSONS.split("\n"))
scan = (EVIDENCE / "token-scan-96.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)",
      "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60e-run-begin.out']" in scan)
release = log("AD-60e-release.log")
check(f"release log clean, own token matched, no lock left, released {RELEASE} after {HELD} minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run lock: none" in release and f"age={HELD} minutes" in release and "token của lượt này khớp token trong tệp khóa: yes" in release
      and "trùng khít: yes" in release and "cây sạch sau commit ghi sổ: yes" in release
      and "run-revoke" not in release.replace("(không gọi run-revoke)", "") and not (W / "lab" / "RUN.lock").exists())
receipt = (EVIDENCE / "close-receipt-96.txt").read_text(encoding="utf-8")
check("close receipt of run 96 equals the release log and carries the run 96 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith(f"=== AD-60 mã phần bốn (việc của sự kiện, hạn mang múi giờ, «quá hạn» tính lúc đọc, migration v5, {CODE})"))
guard = (EVIDENCE / "guard-96.log").read_text(encoding="utf-8")
check("guard clean: counters, 62 items, DONE 23, 6 protected sections identical, the five changed sections, archive +4, diff scan clean",
      f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 11. Rủi ro và blocker', '## 12. Bảng điều khiển và chi phí']" in guard
      and f"archive numstat: 0 removed, {len(added_a)} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-60e-shape.log")
check("shape check: 3 files, 0 unterminated rows, the new archive row has 6 cells",
      len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

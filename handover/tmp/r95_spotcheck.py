"""Run 95, read-only: spot check committed records (code of AD-60 part three) against closing-facts-95.json, labels-95.txt,
Git, backup and logs. Expectations are taken from the facts file, from Git (HEAD~1) and from the logs; typed phrases
are copied from the strings of r95.py.
Usage: r95_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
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


EVIDENCE = W / "evidence" / "AD-60"
FACTS = json.loads((EVIDENCE / "closing-facts-95.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-95.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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

check("facts file: run 95, item AD-60, 0 model calls, code 2d4fb97 on top of f563d75, 6 of 6 mutations killed, 0 BUSY lines, lock held 50 minutes at the records write (released one minute later)",
      F["run"] == 95 and F["item"] == "AD-60" and CODE == "2d4fb97" and PREV == "f563d75" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and (F["mutations"], F["mutations_killed"], F["mutations_held"]) == (6, 6, 0) and F["tally_delta"] == 0 and F["hold_minutes"] == 50, (F["calls"], F["hold_minutes"]))
check("counters increment total/progressed/since-8/since-32; failed and without-lock kept",
      CA == [95, 94, 1, 20, 5, 29] and CB == [94, 93, 1, 20, 4, 28], (CA, CB))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
check("folded tally file equals the unfolded line count (no BUSY line in this run)",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == "20" and len(tally_lines) == 20)
check("HEAD is the records commit on main directly above the code commit, which sits on the previous records commit; tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-3", "--format=%h").split() == [git("rev-parse", "--short", "HEAD").strip(), CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only (no code)",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
numstat = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
check("code commit holds exactly the 9 files named in the facts and adds 1188 lines",
      sorted(r[2] for r in numstat) == sorted(F["files"]) and len(F["files"]) == 9 and sum(int(r[0]) for r in numstat) == F["insertions"] == 1188)
DT = log("AD-60d-default.log")
check("default suite log: clean tree of the code commit, exit 0, 750 passed, 466 skipped, 43 subtests, no FAILED line, ended 16:11",
      DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 |") and "on the clean tree of the item commit" in DT.split("\n")[0] and "pytest exit=0" in DT
      and "ended 16:11" in DT
      and D == {"passed": 750, "skipped": 466, "seconds": "730.63", "exit": 0, "subtests": 43, "line": "750 passed, 466 skipped, 43 subtests passed in 730.63s", "ended": "16:11"}
      and D["line"] in DT and not any(line.startswith("FAILED") for line in DT.split("\n")))
RL = F["red"]
check("lab log 34 passed, sqlite log 16 passed 18 skipped, red log 4 failed 0 passed 4 skipped over two selections, mutation log 6 of 6 killed and tree restored",
      f"{F['lab'][1]} passed in {F['lab'][4]}s" in log("AD-60d-lab-final.log") and f"{F['sqlite'][1]} passed, {F['sqlite'][2]} skipped in {F['sqlite'][4]}s" in log("AD-60d-sqlite-4.log")
      and RL == ["4", "0", "4", "0", "10.99"] and "3 failed, 3 skipped, 21 deselected in 8.80s" in log("AD-60d-red.log")
      and "1 failed, 1 skipped, 25 deselected in 2.19s" in log("AD-60d-red.log")
      and "RESULT: 6 of 6 mutations killed" in log("AD-60d-mutate.log") and "tree after the mutations: []" in log("AD-60d-mutate.log")
      and (F["lab_tries"], F["lab_failed"], F["sqlite_tries"], F["sqlite_failed"]) == (2, 1, 4, 2))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check("runtime lock file at HEAD: 210 fingerprints, newest equals the facts and the prefix of the records commit message, before it 549535bc7415",
      len(keys) == F["fingerprint_count"] == 210 and keys[-1][:12] == FP and keys[-2][:12] == F["fingerprint_before"] == FPB == "549535bc7415" and FP != FPB
      and f"fingerprint {FP[:8]}" in git("log", "-1", "--format=%B") and git("show", "--stat", "--format=", CODE).count("registry-runtime.lock.json") == 1)
import os
check("widths 23 ok and 0 narrow, inventory 1 passed, lab versions show the influence line at [1, 2, 3, 4], fingerprint recorded before the migrate",
      sum(1 for line in log("AD-60d-widths.log").split("\n") if line.startswith("ok ")) == F["widths"] == 23 and "BAD widths: 0" in log("AD-60d-widths.log")
      and "1 passed" in log("AD-60d-inventory.log") and "influence [1, 2, 3, 4]" in log("AD-60d-lab-versions.log")
      and "RESULT: APPROVABLE" in log("AD-60d-fp-check-pre.out") and "RESULT: APPROVED" in log("AD-60d-fp-append.out")
      and "Migrations and releases are current." in log("AD-60d-lab-migrate.log")
      and os.path.getmtime(W / "logs" / "AD-60d-fp-append.out") < os.path.getmtime(W / "logs" / "AD-60d-lab-migrate.log")
      and "prospect_id" in git("show", CODE, "--", "tests/test_body_identifier_inventory.py"))

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 95, AD-60 in progress, the part three code, both arms, 6/6 mutations, the new floor, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Mã phần ba (`{CODE}`)")
      and "`influence_agreements`, `influence_agreement_revisions`, `influence_agreement_approvals`" in prev_row and "`004_agreements.sql` mức 4" in prev_row
      and "SQLite 16 đạt / 18 bỏ qua, PostgreSQL lab 34 đạt; 6/6 đột biến bị bắt (`r95_mutate.py`)" in prev_row
      and f"Bộ mặc định trên cây sạch `{CODE}`: {F['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi (730,63 s), sàn tăng 4 đạt và 4 bỏ qua" in prev_row
      and f"fingerprint `{FP}` ghi trước migrate" in prev_row and "`enabled` 1, `active` ở đầu lượt |" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("counter note still names review 11 at 09:50",
      row(LEDGER, "| Trong đó có tiến triển |") == "| Trong đó có tiến triển | 94 | Không |"
      and row(LEDGER, "| Lượt có tiến triển từ review 8 gần nhất |") == "| Lượt có tiến triển từ review 8 gần nhất | 5 | Sau review quản trị lần thứ 11; review gần nhất ở đầu lượt 09:50 ngày 14/12/2026 |")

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
check("sheet field 10 carries the part three progress, field 11 the test results, field 15 the handoff to run 96",
      f"Tiến độ lượt {AT} ngày {VDAY} (`{CODE}`): phần ba đạt trọn trên SQLite và PostgreSQL lab" in body(fields[10])
      and "`signed` khi chưa có lần duyệt trả 409, không ghi gì" in body(fields[10])
      and "Chưa làm: giao diện phần một đến ba, các phần bốn và năm, tài liệu module và đóng L3." in body(fields[10])
      and f"Lượt {F['run']}: thêm {F['new_test_funcs']} hàm phép thử ({F['exec_collected']} thu thập): SQLite {F['sqlite'][1]}/{F['sqlite'][2]} bỏ qua, lab {F['lab'][1]}/{F['lab'][1]}; đột biến {F['mutations_killed']}/{F['mutations']}" in body(fields[11])
      and "2 nhánh `IntegrityError` phần hai nay assert câu chữ" in body(fields[11])
      and f"fingerprint `{FP}`" in body(fields[11])
      and f"Bàn giao từ lượt {F['run']}: mã phần ba ở `{CODE}` (`influence_versions=[1, 2, 3, 4]`); lượt {F['run'] + 1} lấy khóa bằng mã `AD-60` viết mã phần bốn" in body(fields[15]))
check("field 9 names the measured structure of part three (3 tables, 7 policies, 4 trigger functions, 14 SQLite guards, 6 agreement routes, one except branch per route)",
      f"{CC['tables']} bảng: dòng `influence_agreements`" in body(fields[9]) and f"{CC['policies']} chính sách dòng, {CC['functions']} hàm trigger" in body(fields[9])
      and f"`app/influence_execution_models.py` ({CC['guards']} guard SQLite" in body(fields[9])
      and f"`app/influence_execution.py` ({CC['routes']} route; mỗi route một nhánh `except DBAPIError`" in body(fields[9])
      and (CC["tables"], CC["policies"], CC["functions"], CC["guards"], CC["routes"], CC["excepts"]) == (3, 7, 4, 14, 6, 4))

lich = row(LEDGER, "| Lịch |")
check("«Lịch» reports enabled 1 active at run 95, seventh consecutive, 95/94 in words, 20 without lock, checked 15:23, #12 at run 98, rà 32 at 97",
      "`enabled` 1, trạng thái `active` ở đầu lượt 95" in lich
      and f"lượt này mở lúc {STARTED}, {F['gap']} phút sau khi lượt 94 nhả khóa lúc {F['prev_release']}" in lich
      and "lượt thứ bảy liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi lăm lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi bốn lượt có tiến triển" in lich and "hai mươi lượt không có khóa;" in lich
      and f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich
      and f"review 8 gần nhất ở đầu lượt 09:50 ngày {VDAY} (lần thứ 11), lần thứ 12 mở ở đầu lượt 98" in lich and "lần kế ở đầu lượt 97 |" in lich
      and F["app"]["enabled"] == 1 and F["app"]["status"] == "active")

lab = row(LEDGER, "| Lab |")
olab = row(OLD_LEDGER, "| Lab |")
check("«Lab»: measured at this run, PR & Influence line at level 4, versions log named, the migrate of run 95, the run 94 and run 93 sentences kept",
      lab.startswith(f"| Lab | Đo ở lượt {AT} ngày {VDAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 4,")
      and "`$W/logs/AD-60d-lab-versions.log`), `amc-auto-model` không chạy" in lab
      and "Lượt 95 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60d-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4]`); fingerprint được ghi trước migrate. Về lượt 94 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60c-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3]`); fingerprint được ghi trước migrate. Về lượt 93 (AD-60): `auto_lab.py migrate` đạt ở cả hai lần; lần đầu cài bản nháp" in lab
      and lab.endswith(olab[olab.index("Lần đầu cài dòng migration của module mới với cột `kind varchar(8)`"):]))
fp_row = row(LEDGER, "| Fingerprint runtime |")
ofp_row = row(OLD_LEDGER, "| Fingerprint runtime |")
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", ofp_row)
check("«Fingerprint runtime»: the new fingerprint at its append time with 210, then the run-94 fingerprint with 209 marked as of that time, the rest kept",
      OLD_FP and (OLD_FP.group(1), OLD_FP.group(2), OLD_FP.group(3)) == (FPB, "14:25", VDAY)
      and fp_row.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt {F['append_at']} ngày {VDAY} sau khi thêm mã phần ba của AD-60")
      and f"{F['fingerprint_count']} fingerprint trong tệp khóa; trước đó fingerprint `{FPB}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}" in fp_row
      and "209 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `a6e3d0530902`" in fp_row
      and fp_row.endswith(ofp_row[ofp_row.index("sau khi sửa ràng buộc `reason` của migration nháp phần một của AD-60"):].replace("209 fingerprint trong tệp khóa;", "209 fingerprint trong tệp khóa lúc đó;", 1)))
san = row(LEDGER, "| Sàn test |")
osan = row(OLD_LEDGER, "| Sàn test |")
check("«Sàn test»: new floor on the clean tree of the code commit, +4 passed +4 skipped, «Trước đó» chain kept in the shape of run 94",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {VDAY} trên cây sạch `{CODE}` (mã phần ba của AD-60: `tests/test_influence_execution.py` 14 hàm, 27 thu thập;")
      and f": {F['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (730,63 s). So với sàn trước đó (746 đạt, 462 bỏ qua): thêm 4 đạt và 4 bỏ qua" in san
      and san.endswith("Trước đó, " + osan[len("| Sàn test | Mặc định (SQLite): chạy lại ở "):].replace("trên cây sạch ", "trên cây ", 1)))
kt = row(LEDGER, "| Kiểm thử |")
okt = row(OLD_LEDGER, "| Kiểm thử |")
check("«Kiểm thử»: new floor, rest of the row identical",
      kt.startswith(f"| Kiểm thử | Mặc định {F['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (lượt {AT} ngày {VDAY}, cây `{CODE}`;")
      and kt[kt.index("Số của lượt 15:53 ngày 11/12/2026"):] == okt[okt.index("Số của lượt 15:53 ngày 11/12/2026"):])
check("«Milestone» row unchanged by this run", row(LEDGER, "| Milestone |") == row(OLD_LEDGER, "| Milestone |"))

ITEM_ROWS = [line for line in LEDGER.split("\n") if ITEM.match(line)]
OITEM_ROWS = [line for line in OLD_LEDGER.split("\n") if ITEM.match(line)]
tally = {}
for line in ITEM_ROWS:
    state = line.rstrip().split("|")[-2].strip()
    tally[state] = tally.get(state, 0) + 1
r60 = row(LEDGER, "| AD-60 |")
check("section 7: 62 items, DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED-OWNER 3; AD-60 row IN_PROGRESS with the part three note; all other rows identical",
      len(ITEM_ROWS) == F["items"]["total"] == 62 and tally == F["items"]["tally"] == {"DONE": 23, "OPEN": 35, "BLOCKED-OWNER": 3, "IN_PROGRESS": 1}
      and r60.rstrip().endswith(f"lượt 95: mã phần ba (hồ sơ thỏa thuận `influence_agreements`, `influence_agreement_revisions`, `influence_agreement_approvals`, hợp đồng `drafted` → `sent_outside` → `signed`, migration v4, 4 hàm phép thử, 6/6 đột biến, `{CODE}`); còn giao diện phần một đến ba, các phần bốn và năm, tài liệu và đóng L3 | IN_PROGRESS |")
      and sum(line.rstrip().endswith("| IN_PROGRESS |") for line in ITEM_ROWS) == 1
      and r60.startswith(row(OLD_LEDGER, "| AD-60 |").rstrip()[: -len("còn giao diện phần một và hai, các phần ba đến năm, tài liệu và đóng L3 | IN_PROGRESS |")])
      and [line for line in ITEM_ROWS if not line.startswith("| AD-60 |")] == [line for line in OITEM_ROWS if not line.startswith("| AD-60 |")])
check("«Chờ chủ dự án» row identical to HEAD~1 (no new owner question in this run)",
      row(LEDGER, "| Chờ chủ dự án |") == row(OLD_LEDGER, "| Chờ chủ dự án |"))
check("section 9 (M3 block) unchanged", row(LEDGER, "**M3 chốt lúc 01:00 ngày") == row(OLD_LEDGER, "**M3 chốt lúc 01:00 ngày"))
check("sections 1, 3, 4, 5, 6 and 10 byte-identical to HEAD~1",
      all(LEDGER[LEDGER.index(f"## {n}. "):LEDGER.index(f"## {n + 1}. ")] == OLD_LEDGER[OLD_LEDGER.index(f"## {n}. "):OLD_LEDGER.index(f"## {n + 1}. ")] for n in (1, 3, 4, 5, 6, 10)))
mkt = next(line for line in LEDGER.split("\n") if line.startswith("| MKT-14 ở sandbox (AD-09, lượt 12:04): "))
omkt = next(line for line in OLD_LEDGER.split("\n") if line.startswith("| MKT-14 ở sandbox (AD-09, lượt 12:04): "))
check("section 11: the MKT-14 row names the part three code and keeps its remaining risk text",
      f"mã phần ba, hồ sơ thỏa thuận với lần duyệt của khách theo số bản và digest, ở `{CODE}` từ lượt {AT} ngày {VDAY}; quyết định của khách gắn với digest của nội dung" in mkt
      and mkt[mkt.index("| Người đọc «đã bàn giao» của brief"):] == omkt[omkt.index("| Người đọc «đã bàn giao» của brief"):])
danglam = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-60 in progress, the code of parts one, two and three named, run 96 writes part four",
      danglam.startswith("| Hạng mục đang làm | `AD-60` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15")
      and f"mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách, hợp đồng, migration v4, {F['new_test_funcs']} hàm phép thử, {F['mutations_killed']}/{F['mutations']} đột biến) ở `{CODE}` từ lượt {AT} ngày {VDAY}" in danglam
      and "Việc kế: lượt 96 lấy khóa bằng mã `AD-60` và viết mã phần bốn (hậu cần sự kiện)." in danglam)
vk = row(LEDGER, "| Việc kế |")
ovk = row(OLD_LEDGER, "| Việc kế |")
check("«Việc kế»: part four is the next work, the old part three clause gone, the rest identical",
      "Việc kế: viết mã phần bốn của `AD-60` (hậu cần sự kiện: `influence_event_tasks`, phép thử cháy trước, migration v5, API), rồi phần năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`)" in vk
      and "Việc kế: viết mã phần ba của `AD-60`" not in vk
      and vk[:vk.index("Việc kế: viết mã phần bốn")] == ovk[:ovk.index("Việc kế: viết mã phần ba")]
      and vk[vk.index("rồi AD-59 theo review 8 lần thứ"):] == ovk[ovk.index("rồi AD-59 theo review 8 lần thứ"):])
check("«Kế tiếp» ends with the run 95 segment",
      row(LEDGER, "| Kế tiếp |").rstrip().endswith(f"Lượt 95 ({AT}): mã phần ba của AD-60 (hồ sơ thỏa thuận, lần duyệt của khách theo số bản và digest, hợp đồng đến `signed`, migration v4, 4 hàm phép thử, 6/6 đột biến, `{CODE}`) |"))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
LESSON_NO = sum(1 for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line))
check("checkpoint: run 96 takes the lock as AD-60 and writes part four, the new lesson number, the paid debt, the carried question, PR & Influence at level 4, schedule 94 and 95, check at 96",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 96 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; mã phần một ở `7f27941`, mã phần hai ở `08940d2`, mã phần ba ở `{CODE}`, `influence_versions=[1, 2, 3, 4]`) và viết mã **phần bốn: hậu cần sự kiện**")
      and f"bài học {LESSON_NO} của lượt 95" in cp and "Nợ phần hai đã trả ở lượt 95: phép thử chèn đối thủ của phần hai assert câu chữ" in cp
      and "Câu hỏi mang theo từ phần hai (xem lại khi làm phần bốn)" in cp
      and "migration của phần bốn (tệp kế tiếp của `migrations/influence/`, `amc_acl.influence_versions=[1, 2, 3, 4, 5]`)" in cp and "của PR & Influence ở mức 4," in cp
      and "`$W/tmp/r94.py` và `r95.py` (mẫu lượt viết mã của một hạng mục đã mở)" in cp
      and cp.rstrip().endswith("Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 94 và lượt 95 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 96, không tự tạo lịch mới."))

t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of the former top row (run 94)",
      A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") and A[t + 3] == OA[ot + 2]
      and OA[ot + 2].startswith("| 2026-12-14, 14:03 đến 15:16 | AD-60 |"))
jr = A[t + 2]
check("journal row: 6 cells; names the code commit, 1188 lines in 9 files, one red lab run and two red SQLite runs caused by the test, 34 lab, 6/6 mutations, the default suite, the read-only ledger reader",
      jr.count(" | ") == 5 and f"`{CODE}`, {F['insertions']} dòng thêm trong {len(F['files'])} tệp" in jr
      and "1 trong 2 lần chạy lab đỏ vì phép thử, không vì sản phẩm" in jr and "2 trong 4 lần SQLite đỏ vì phép thử" in jr and "PostgreSQL lab 34 đạt" in jr
      and "6/6 đột biến bị bắt (`r95_mutate.py`: 4 nhánh phần ba và 2 nhánh phần hai)" in jr
      and f"{F['collected']} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 730,63 s, xong lúc {D['ended']})" in jr
      and f"trọn {F['lines_read']} dòng bọc ({F['lines_nonempty']} dòng không trống)" in jr)
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
odt = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one design decision sits on top of part B, then the former top row (the decision of run 94)",
      A[dt + 2].startswith("| 14/12/2026 | Cách phần ba của `AD-60` giữ hiệu lực của lần duyệt và của hợp đồng") and A[dt + 2].count(" | ") == 5
      and A[dt + 2].rstrip().endswith("| Vòng tự động |") and A[dt + 3] == OA[odt + 2] and OA[odt + 2].startswith("| 14/12/2026 | Cách phần hai của `AD-60`"))
added = [line for line in A if line not in OA]
check("archive: exactly 4 added lines (journal, decision, two measurement rows) and nothing else changed",
      len(A) == len(OA) + 4 and len(added) == 4
      and sum(line.startswith("| 14/12/2026 | Cách phần ba của `AD-60`") for line in added) == 1
      and sum(line.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {VDAY} |") for line in added) == 1
      and sum(line.startswith(f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {VDAY};") for line in added) == 1
      and [line for line in A if not (line.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") or line in added[1:])] == OA)
mr = next(line for line in added if line.startswith("| Bộ mặc định trên SQLite"))
check("default suite measurement row: 1216 collected, 750 passed, 466 skipped, 43 subtests, 730,63 s, newest fingerprint with 210 keys",
      mr.count(" | ") == 1 and f"{F['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (730,63 s; chạy với `-q`)" in mr
      and f"Fingerprint runtime mới `{FP}` ({F['fingerprint_count']} fingerprint trong tệp khóa) ghi ở lượt {F['append_at']}" in mr)
lr = next(line for line in added if line.startswith("| `tests/test_influence_execution.py` + `tests/test_influence.py`"))
check("lab/sqlite measurement row: lab 34 passed in 121.41 s, sqlite 16 passed 18 skipped in 44.26 s, red 4 failed 0 passed 4 skipped in 10.99 s, widths 23, mutations 6 of 6 with the reason",
      lr.count(" | ") == 1 and f"PostgreSQL lab: {F['lab'][1]} đạt, 0 bỏ qua, 0 lỗi ({F['lab'][4]} s" in lr and f"SQLite: {F['sqlite'][1]} đạt, {F['sqlite'][2]} bỏ qua ({F['sqlite'][4]} s)" in lr
      and f"Lần cháy trước mã: {RL[0]} lỗi, {RL[1]} đạt, {RL[2]} bỏ qua ({RL[4]} s)" in lr and f"Bề rộng {F['widths']} cột varchar: 0 cột quá hẹp" in lr
      and f"{F['mutations']} đột biến, {F['mutations_killed']} bị bắt (4 nhánh `except` của phần ba, mỗi route một nhánh; 2 nhánh `except IntegrityError` của phần hai nay phân biệt được nhờ assert câu chữ" in lr)
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
onumbered = [line for line in OLD_LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons: 143 numbered, the new one is number 143 about the silent UPDATE under RLS (run 95), every other line identical",
      len(numbered) == 143 and len(onumbered) == 142 and numbered[:-1] == onumbered
      and numbered[-1].startswith(f"{LESSON_NO}. Một `UPDATE` ngoài API do người không đủ vai") and numbered[-1].endswith("Lượt 95.")
      and [line for line in LESSONS.split("\n") if line != numbered[-1]] == OLD_LESSONS.split("\n"))
scan = (EVIDENCE / "token-scan-95.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)",
      "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60d-run-begin.out']" in scan)
release = log("AD-60d-release.log")
check(f"release log clean, own token matched, no lock left, released {RELEASE} after 51 minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run lock: none" in release and "age=51 minutes" in release and "token của lượt này khớp token trong tệp khóa: yes" in release
      and "trùng khít: yes" in release and "cây sạch sau commit ghi sổ: yes" in release
      and "run-revoke" not in release.replace("(không gọi run-revoke)", "") and not (W / "lab" / "RUN.lock").exists())
receipt = (EVIDENCE / "close-receipt-95.txt").read_text(encoding="utf-8")
check("close receipt of run 95 equals the release log and carries the run 95 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith(f"=== AD-60 mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách theo số bản và digest, hợp đồng đến `signed`, migration v4, {CODE})"))
guard = (EVIDENCE / "guard-95.log").read_text(encoding="utf-8")
check("guard clean: counters, 62 items, DONE 23, 6 protected sections identical, the five changed sections, archive +4, diff scan clean",
      f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 11. Rủi ro và blocker', '## 12. Bảng điều khiển và chi phí']" in guard
      and f"archive numstat: 0 removed, {len(added)} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-60d-shape.log")
check("shape check: 3 files, 0 unterminated rows, the new archive row has 6 cells",
      len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

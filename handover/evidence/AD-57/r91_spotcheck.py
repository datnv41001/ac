"""Run 91, read-only: spot check committed records (AD-57 closed at L3 in lab on 8e5b88c and 0bf2a1c) against
closing-facts-91.json, labels-91.txt, Git, backup and logs.
Usage: r91_spotcheck.py <repo> <W>"""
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


EVIDENCE = W / "evidence" / "AD-57"
FACTS = json.loads((EVIDENCE / "closing-facts-91.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-91.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dates as dd/mm/yyyy except in the ISO row «Lượt trước»
CODE, DOCFIX, PREV, F, FLOOR = FACTS["code"], FACTS["docfix"], FACTS["prev"], FACTS, FACTS["floor_commit"]
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
A, OA = ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")

check("facts file: run 91, item AD-57, code 8e5b88c, doc fix 0bf2a1c, 0 model calls, review 11 with #12 at run 98",
      F["run"] == 91 and F["item"] == "AD-57" and CODE == "8e5b88c" and DOCFIX == "0bf2a1c" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and F["review"]["review_no"] == 11 and F["review"]["next_review_run"] == 98 and F["review"]["next_r32"] == 97)
check("counters: total/progressed +1, failed kept, without lock kept (no BUSY line), since-8 +1, since-32 +1",
      CA == [91, 90, 1, 17, 1, 25] and CB == [90, 89, 1, 17, 0, 24] and F["tally_delta"] == 0
      and (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == "17"
      and sum(1 for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()) == 17, (CA, CB))
check("re-runs: SQLite 12/14, lab 26, journeys 2 and 1; cross-check 47/47; names 171/171; floor 1189/737/452/43 on 9f537d1",
      F["sqlite"][1:3] == ["12", "14"] and F["lab"][1] == "26" and F["journey"][1] == "2" and F["journey_desk"][1] == "1"
      and F["cross"] == [47, 47] and F["names"] == [171, 171] and F["floor"] == [1189, 737, 452, 43] and FLOOR == "9f537d1")
check("code identical to the commit of the floor (default suite rightly not re-run)",
      subprocess.run(["git", "-C", str(repo), "diff", "--quiet", FLOOR, "HEAD", "--", "app", "tests", "migrations", "catalog", "scripts", "requirements.txt",
                      "requirements-dev.txt", "pyproject.toml"]).returncode == 0 and "All checks passed!" in log("AD-57e-ruff.log"))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit above doc fix 0bf2a1c above item 8e5b88c above b2abd67 on clean main",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-4", "--format=%h").split() == [head, DOCFIX, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check("item commit touches exact 3 files (module document and two status documents)", sorted(git("show", "--name-only", "--format=", CODE).split()) == F["files"]
      and F["files"] == ["docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md", "docs/SUPPORT-OPERATIONS.md"])
check("doc fix commit touches docs/SUPPORT-OPERATIONS.md only", git("show", "--name-only", "--format=", DOCFIX).split() == ["docs/SUPPORT-OPERATIONS.md"])

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 91, AD-57 closed, both commits, 47/47, 12/14, 26, journeys, suite not re-run, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-57` (đóng ở mức L3 trong lab), không gọi mô hình.")
      and f"`{CODE}`" in prev_row and f"`{DOCFIX}`" in prev_row and "(47/47 kiểm đạt)" in prev_row and "SQLite 12 đạt, 14 bỏ qua" in prev_row and "PostgreSQL lab 26 đạt" in prev_row
      and "Bộ mặc định không chạy lại ở lượt này" in prev_row and "1189 thu thập, 737 đạt, 452 bỏ qua, 43 subtest" in prev_row and "`enabled` 1, `active`" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("counter note still names review 11 at 09:50", "| Lượt có tiến triển từ review 8 gần nhất | 1 | Sau review quản trị lần thứ 11; review gần nhất ở đầu lượt 09:50 ngày 14/12/2026 |" in LEDGER)
check("«Lab», «Fingerprint runtime», «Sàn test», «Milestone» rows unchanged by this run",
      all(row(LEDGER, p) == row(OLD_LEDGER, p) for p in ("| Lab |", "| Fingerprint runtime |", "| Sàn test |", "| Milestone |"))
      and "fingerprint mới nhất `9e5565ce9e6b`" in row(LEDGER, "| Fingerprint runtime |") and "trên cây `9f537d1`" in row(LEDGER, "| Sàn test |"))
kt = row(LEDGER, "| Kiểm thử |")
check("«Kiểm thử» keeps 1189/737/452/43 on 9f537d1 and moves the AD-57 sheet pointer to archive E",
      "(lượt 09:50 ngày 14/12/2026, cây `9f537d1`;" in kt and "Mặc định 1189 phép thử trên SQLite: 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in kt
      and "trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E" in kt and "phiếu AD-57 ở mục 8" not in kt)
lich = row(LEDGER, "| Lịch |")
check("«Lịch» reports enabled 1 active at run 91, third consecutive, 91 and 90 in words, #12 at run 98, rà 32 at 97",
      "`enabled` 1, trạng thái `active` ở đầu lượt 91" in lich and "lượt thứ ba liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi mốt lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi lượt có tiến triển" in lich and "mười bảy lượt không có khóa" in lich
      and f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich and f"review 8 gần nhất ở đầu lượt 09:50 ngày {VDAY} (lần thứ 11), lần thứ 12 mở ở đầu lượt 98" in lich and "lần kế ở đầu lượt 97 |" in lich)
items = [line for line in LEDGER.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)]
check("section 7: AD-57 row DONE, no IN_PROGRESS row left, 62 items",
      row(LEDGER, "| AD-57 |").rstrip().endswith("đóng ở mức L3 trong lab, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
      and not any(line.rstrip().endswith("| IN_PROGRESS |") for line in items) and len(items) == 62)
check("items row DONE 23, OPEN 36, IN_PROGRESS 0, BLOCKED 3",
      "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 23, OPEN 36, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in LEDGER)
m3 = row(LEDGER, "**M3 chốt lúc 01:00 ngày")
check("section 9 (M3 block) names AD-57 closed and AD-60 current",
      f"`AD-57` (trung tâm trợ giúp, phiếu hỗ trợ và cờ tính năng của SAA-09) đóng ở mức L3 trong lab ở lượt {AT} ngày {VDAY}; việc hiện tại là AD-60 (phần ngoài tín hiệu nghiệm thu của MKT-14), rồi AD-59." in m3)
check("section 11 gap row: help center, ticket, flag done in AD-57; overdue alert has no item",
      "help center, ticket và feature flag đã có ở hạng mục `AD-57` (đóng ở mức L3 trong lab ở lượt " + AT + " ngày " + VDAY + "), hạng mục AD-06 đóng ở mức L3 trong lab; thông báo khi vỡ hạn chưa có hạng mục riêng, chờ chủ dự án xếp" in row(LEDGER, "| SAA-09 ở sandbox (AD-06)"))
check("sections 1, 3, 4, 5, 6 and 10 byte-identical to HEAD~1",
      all(LEDGER[LEDGER.index(f"## {n}. "):LEDGER.index(f"## {n + 1}. ")] == OLD_LEDGER[OLD_LEDGER.index(f"## {n}. "):OLD_LEDGER.index(f"## {n + 1}. ")] for n in (1, 3, 4, 5, 6, 10)))
danglam = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: no IN_PROGRESS item, AD-57 closed, run 92 opens AD-60 by a 15-field sheet",
      danglam.startswith("| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `AD-57`") and f"đóng ở mức L3 trong lab ở lượt {AT} ngày {VDAY} (`{CODE}`, `{DOCFIX}`;" in danglam
      and "Việc kế: lượt 92 lấy khóa bằng mã `AD-60` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã" in danglam)
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: AD-57 closed, next opens AD-60, model r91 listed", f"`AD-57` đóng ở mức L3 trong lab ở lượt {AT} ngày {VDAY};" in vk
      and "Việc kế: mở `AD-60` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-59 theo review 8 lần thứ 11;" in vk
      and "`$W/tmp/r91.py` cho lượt đóng hạng mục chỉ bằng tài liệu" in vk and "`AD-57` đang làm" not in vk)
kn = row(LEDGER, "| Kế tiếp |")
check("«Kế tiếp» ends with the run 91 segment",
      kn.rstrip().endswith(f"Lượt 91 ({AT}): tài liệu `docs/SUPPORT-OPERATIONS.md`, dòng SAA-09 và đóng AD-57 ở mức L3 trong lab (`{CODE}`, `{DOCFIX}`) |"))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: run 92 opens AD-60 by sheet before code, schedule 90 and 91, check at 92",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 92 lấy khóa bằng mã `AD-60` (không còn hạng mục IN_PROGRESS; `AD-57` đóng ở mức L3 trong lab ở lượt {AT} ngày {VDAY})")
      and "bằng phiếu 15 trường ở mục 8 TRƯỚC khi viết mã" in cp
      and "ở đầu lượt 90 và lượt 91 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 92, không tự tạo lịch mới." in cp)

t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 90", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-57 | Đóng `AD-57` ở mức L3 trong lab") and A[t + 3].startswith("| 2026-12-14, 08:32 đến 09:50 | AD-57 | Review quản trị lần thứ 11 ở đầu lượt"))
b = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("decision row sits on top of part B", A[b + 2].startswith(f"| {VDAY} | Đóng `AD-57` ở mức L3 trong lab sau năm lượt") and A[b + 2].rstrip().endswith("| Vòng tự động |"))
d_idx, e_idx = A.index("## D. Số đo nền và fingerprint runtime"), A.index("## E. Phiếu của hạng mục đã đóng")
f_idx = A.index("## F. Kiểm chứng lịch tự động")
h57 = next(n for n, line in enumerate(A) if line.startswith("### AD-57 · "))
h58 = next(n for n, line in enumerate(A) if line.startswith("### AD-58 "))
added = len(A) - len(OA)
check("1 new measurement row in part D, archive +32 lines = 3 rows + 29-line block of the sheet",
      added == 32 and F["archive_block"] == 29 and sum(1 for line in A[d_idx:e_idx] if DOCFIX in line) == 1
      and sum(1 for line in A[d_idx:e_idx] if CODE in line) == 0 and A[e_idx:h58] == OA[OA.index("## E. Phiếu của hạng mục đã đóng"):next(n for n, line in enumerate(OA) if line.startswith("### AD-58 "))]
      and A[f_idx:] == OA[OA.index("## F. Kiểm chứng lịch tự động"):])
check("AD-57 sheet in part E after the AD-58 block and before part F", e_idx < h58 < h57 < f_idx and A[f_idx - 1] == "")
closing_i = next(n for n in range(h57, f_idx) if A[n].startswith("Đóng ở lượt định kỳ "))
result_i = next(n for n in range(h57, f_idx) if A[n].startswith("**Kết quả.** Đóng ở mức L3 trong lab sau năm lượt của hạng mục"))
challenge_i = next(n for n in range(h57, f_idx) if A[n].startswith("**Thách thức dành cho người phản biện.**"))
fields = [line for line in A[h57:f_idx] if re.match(r"^\| \d+\. ", line)]
check("sheet block: heading, closing line (opening commit), 15 fields in order, result, challenge, blank, part F",
      closing_i == h57 + 2 and f"Phiếu mở ở commit `{F['opened']}`" in A[closing_i] and [re.match(r"^\| (\d+)\. ", line).group(1) for line in fields] == [str(i) for i in range(1, 16)]
      and h57 + 6 < result_i and result_i + 2 == challenge_i and "(6) Sổ của lượt 91 do một tác tử chỉ đọc" in A[challenge_i] and A[challenge_i + 1] == "")
check("the moved sheet carries the closing notes in fields 10 and 15",
      "47/47 kiểm đối chiếu với tệp phép thử đạt" in fields[9] and fields[9].rstrip().endswith("ruff đạt. Đóng ở mức L3 trong lab. |")
      and "Bàn giao từ lượt 91: `AD-57` đóng ở mức L3 trong lab" in fields[14])
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons end with 140 of run 91 (one new lesson)", len(numbered) == 140 and numbered[-1].startswith("140. Khi đóng một hạng mục bằng tài liệu") and numbered[-1].endswith("Lượt 91.")
      and LESSONS.split("\n")[-2].startswith("140. "))
scan = log("AD-57e-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-57e-run-begin.out']" in scan)
release = log("AD-57e-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "age=36 minutes" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-91.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and f"archive numstat: 0 removed, {added} added" in guard and "token and secret scan of the diff: clean" in guard)
for name in ("AD-57e-shape.log", "AD-57e-shape-records.log"):
    shape = log(name)
    check(f"shape check {name}: 3 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
check("evidence of the two checks by command", "RESULT: 47 of 47 checks ok" in (EVIDENCE / "crosscheck-91.txt").read_text(encoding="utf-8")
      and "RESULT: 171 of 171 names found" in (EVIDENCE / "docnames-91.txt").read_text(encoding="utf-8"))
for name in ("AD-57e-sqlite.log", "AD-57e-lab.log", "AD-57e-journey.log", "AD-57e-journey-desk.log"):
    text = log(name)
    check(f"{name}: tree b2abd67 with the three documents uncommitted, pytest exit 0", text.split("\n")[0] == "tree b2abd67 uncommitted=3" and "pytest exit=0" in text)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

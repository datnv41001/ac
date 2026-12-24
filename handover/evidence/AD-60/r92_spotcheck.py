"""Run 92, read-only: spot check committed records (opening AD-60 by sheet before code) against closing-facts-92.json,
labels-92.txt, Git, backup and logs.
Usage: r92_spotcheck.py <repo> <W>"""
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


EVIDENCE = W / "evidence" / "AD-60"
FACTS = json.loads((EVIDENCE / "closing-facts-92.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-92.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dates as dd/mm/yyyy except in the ISO row «Lượt trước»
PREV, F, FLOOR = FACTS["prev"], FACTS, FACTS["floor_code"]
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
OL, OA = OLD_LEDGER.split("\n"), OLD_ARCHIVE.split("\n")

check("facts file: run 92, item AD-60, 0 model calls, 6 decisions, 3 sources, 0 BUSY lines, fields 10 and 11 within the caps",
      F["run"] == 92 and F["item"] == "AD-60" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and F["decisions"] == 6 and F["sources"] == 3 and F["tally_delta"] == 0
      and F["field_widths"] == [697, 445] and F["caps"] == [700, 500] and F["field_widths"][0] <= F["caps"][0] and F["field_widths"][1] <= F["caps"][1])
check("counters increment total/progressed/since-8/since-32; failed and without-lock kept; folded tally 17 == 17 lines",
      CA == [92, 91, 1, 17, 2, 26] and CB == [91, 90, 1, 17, 1, 25], (CA, CB))
check("folded tally file equals the unfolded line count (no BUSY line of this run)",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == "17"
      and sum(1 for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()) == 17)
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit on main directly above b7aa6ab (no code commit), tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-2", "--format=%h").split() == [head, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"]
check("records commit touches ledger and archive only (no lessons, no code)", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
check("code identical to the commit of the floor (default suite rightly not re-run)",
      subprocess.run(["git", "-C", str(repo), "diff", "--quiet", FLOOR, "HEAD", "--", "app", "tests", "migrations", "catalog", "scripts",
                      "requirements.txt", "requirements-dev.txt", "pyproject.toml"]).returncode == 0
      and F["floor"] == [1189, 737, 452, 43])

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 92, AD-60 in progress, 6 decisions, 3 sources, inventory, suite not re-run, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình.")
      and "sáu quyết định thiết kế ở lưu trữ phần B và ba nguồn ở phần C." in prev_row and "Không viết mã, không chạy lại bộ thử" in prev_row
      and "1189 thu thập, 737 đạt, 452 bỏ qua, 43 subtest" in prev_row and f"trên `{FLOOR}`" in prev_row and "`enabled` 1, `active`" in prev_row
      and f"Kiểm kê trên cây `{PREV}`" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("counter note still names review 11 at 09:50",
      row(LEDGER, "| Lượt có tiến triển từ review 8 gần nhất |") == "| Lượt có tiến triển từ review 8 gần nhất | 2 | Sau review quản trị lần thứ 11; review gần nhất ở đầu lượt 09:50 ngày 14/12/2026 |")
h = next((n for n, line in enumerate(L) if line.startswith("### AD-60 · ")), -1)
check("AD-60 15-field sheet sits in ledger section 8 after the AD-35 sheet and right before ## 9",
      h > 0 and any(line.startswith("### AD-35 ") for line in L[:h]) and not any(line.startswith("## ") for line in L[next(n for n, line in enumerate(L[:h]) if line.startswith("### AD-35 ")):h])
      and L[h + 24].startswith("## 9. Milestone hiện tại") and L[h + 23] == ""
      and [line[2:line.index(".")].strip() for line in L[h + 8:h + 23]] == [str(n) for n in range(1, 16)])
widths = [len(body(L[h + 17])), len(body(L[h + 18]))]
check("sheet fields 10 and 11 measured in the committed ledger: 697 and 445 (caps 700 and 500)",
      widths == F["field_widths"] == [697, 445] and widths[0] <= 700 and widths[1] <= 500 and all(line.rstrip().endswith("|") for line in L[h + 8:h + 23]), (widths,))
check("sheet carries the opening line, five parts and the handoff to run 93",
      L[h + 2].startswith(f"Phiếu mở lúc {AT} ngày {VDAY}, trước khi viết mã. Khóa lượt lấy với mã `AD-60`.")
      and "Phần một (làm trước), nghiên cứu và danh sách chọn" in body(L[h + 13]) and "Phần năm, đo lường" in body(L[h + 13])
      and f"Bàn giao từ lượt mở 92: lượt 93 lấy khóa bằng mã `AD-60` và viết mã phần một" in body(L[h + 22]))
check("«Lab», «Fingerprint runtime», «Sàn test», «Kiểm thử», «Milestone» rows unchanged by this run",
      all(row(LEDGER, p) == row(OLD_LEDGER, p) for p in ("| Lab |", "| Fingerprint runtime |", "| Sàn test |", "| Kiểm thử |", "| Milestone |"))
      and "fingerprint mới nhất `9e5565ce9e6b`" in row(LEDGER, "| Fingerprint runtime |") and f"trên cây `{FLOOR}`" in row(LEDGER, "| Sàn test |"))
lich = row(LEDGER, "| Lịch |")
check("«Lịch» reports enabled 1 active at run 92, fourth consecutive, 92/91 in words, 17 without lock, checked 10:47, #12 at run 98, rà 32 at 97",
      "`enabled` 1, trạng thái `active` ở đầu lượt 92" in lich and "lượt thứ bốn liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi hai lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi mốt lượt có tiến triển" in lich and "mười bảy lượt không có khóa" in lich
      and f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich and f"review 8 gần nhất ở đầu lượt 09:50 ngày {VDAY} (lần thứ 11), lần thứ 12 mở ở đầu lượt 98" in lich
      and "lần kế ở đầu lượt 97 |" in lich and F["app"]["enabled"] == 1 and F["app"]["status"] == "active")
items = [line for line in LEDGER.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)]
tally = {}
for line in items:
    state = line.rstrip().split("|")[-2].strip()
    tally[state] = tally.get(state, 0) + 1
r60 = row(LEDGER, "| AD-60 |")
check("section 7: AD-60 row IN_PROGRESS with the opening note, the only IN_PROGRESS row, 62 items",
      r60.endswith("| IN_PROGRESS |") and f"Mở bằng phiếu 15 trường ở mục 8 ở lượt 92 ({AT} ngày {VDAY}), trước khi viết mã" in r60
      and "quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |" in r60
      and sum(line.rstrip().endswith("| IN_PROGRESS |") for line in items) == 1 and len(items) == 62
      and row(OLD_LEDGER, "| AD-60 |").rstrip().replace(" | OPEN |", "") .rstrip() == r60[:r60.index(". Mở bằng phiếu 15 trường")].rstrip())
check("items row DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED 3; tally by script equal",
      "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in LEDGER
      and tally == F["items"]["tally"] == {"DONE": 23, "OPEN": 35, "BLOCKED-OWNER": 3, "IN_PROGRESS": 1})
check("all other section 7 rows identical to HEAD~1",
      [line for line in items if not line.startswith("| AD-60 |")] == [line for line in OL if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line) and not line.startswith("| AD-60 |")])
owner = row(LEDGER, "| Chờ chủ dự án |")
check("«Chờ chủ dự án» row extended by the AD-60 questions only",
      owner.startswith(row(OLD_LEDGER, "| Chờ chủ dự án |").rstrip()[:-1].rstrip()) or owner.startswith(row(OLD_LEDGER, "| Chờ chủ dự án |"))
      and owner.count(f"Thêm từ lượt {AT} ngày {VDAY} (`AD-60`, phần ngoài tín hiệu nghiệm thu của MKT-14): bản thảo và phép kiểm phạm vi bằng mô hình") == 1)
m3 = row(LEDGER, "**M3 chốt lúc 01:00 ngày")
check("section 9 (M3 block) unchanged and still names AD-60 current, then AD-59",
      m3 == row(OLD_LEDGER, "**M3 chốt lúc 01:00 ngày") and "việc hiện tại là AD-60 (phần ngoài tín hiệu nghiệm thu của MKT-14), rồi AD-59." in m3)
check("sections 1, 3, 4, 5, 6 and 10 byte-identical to HEAD~1",
      all(LEDGER[LEDGER.index(f"## {n}. "):LEDGER.index(f"## {n + 1}. ")] == OLD_LEDGER[OLD_LEDGER.index(f"## {n}. "):OLD_LEDGER.index(f"## {n + 1}. ")] for n in (1, 3, 4, 5, 6, 10)))
danglam = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-60 in progress since this run, sheet before code, run 93 writes part one",
      danglam.startswith(f"| Hạng mục đang làm | `AD-60` đang làm (IN_PROGRESS) từ lượt {AT} ngày {VDAY}: phiếu 15 trường ở mục 8 lập trước khi viết mã")
      and "Quyết định thiết kế ở lưu trữ phần B." in danglam and f"Việc kế: lượt 93 lấy khóa bằng mã `AD-60` và viết mã phần một" in danglam and "Không còn hạng mục IN_PROGRESS" not in danglam)
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: AD-59 open, AD-60 in work, the next work is the code of part one, the old plan clause gone",
      "`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) còn mở; `AD-60` đang làm;" in vk
      and f"`AD-60` (MKT-14 ngoài tín hiệu nghiệm thu trong sandbox: nghiên cứu và danh sách chọn KOL/phương tiện, bản thảo với kiểm «giữ đúng phạm vi», hồ sơ thỏa thuận, hậu cần sự kiện, đo lường) đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {VDAY}, sáu quyết định ở lưu trữ phần B." in vk
      and "Việc kế: viết mã phần một của `AD-60` (nghiên cứu và danh sách chọn: phép thử cháy trước, migration v2, API)" in vk
      and "Việc kế: mở `AD-60` bằng phiếu" not in vk and "`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở;" not in vk)
kn = row(LEDGER, "| Kế tiếp |")
check("«Kế tiếp» ends with the run 92 segment",
      kn.rstrip().endswith(f"Lượt 92 ({AT}): mở AD-60 bằng phiếu 15 trường ở mục 8 trước khi viết mã (sáu quyết định ở phần B, ba nguồn ở phần C, không viết mã) |"))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: run 93 takes the lock as AD-60 and writes part one, schedule 91 and 92, check at 93",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 93 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; phiếu 15 trường ở mục 8, sáu quyết định ở lưu trữ phần B) và viết mã phần một của `AD-60`")
      and "migrations/influence/002_execution.sql" in cp and "ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`" in cp
      and "ở đầu lượt 91 và lượt 92 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 93, không tự tạo lịch mới." in cp)

t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of the former top row (run 91)", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |") and A[t + 3] == OA[ot + 2]
      and OA[ot + 2].startswith("| 2026-12-14, 10:03 đến 10:37 | AD-57 |"))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
odt = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
mine = A[dt + 2:dt + 8]
check("6 decisions sit on top of part B: 6 six-cell rows of this day decided by «Vòng tự động», the journey decision last, then the former top row",
      len(mine) == 6 and all(r.startswith(f"| {VDAY} | ") and r.count(" | ") == 5 and r.rstrip()[:-1].rsplit(" | ", 1)[1].startswith("Vòng tự động") for r in mine)
      and mine[0].startswith(f"| {VDAY} | Chia `AD-60`") and mine[5].startswith(f"| {VDAY} | Mỗi phần của `AD-60` đóng bằng một hành trình nghiệm thu cố định")
      and A[dt + 8] == OA[odt + 2] and OA[odt + 2].startswith("| 14/12/2026 | Đóng `AD-57` ở mức L3 trong lab sau năm lượt"))
st = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |"))
ost = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |"))
check("3 sources sit on top of part C, then the former top row",
      A[st + 2].startswith(f"| {VDAY} | Bảy phần của MKT-14") and A[st + 4].startswith(f"| {VDAY} | Các mô-đun láng giềng") and A[st + 5] == OA[ost + 2]
      and all(r.count(" | ") == 5 for r in A[st + 2:st + 5]))
added = len(A) - len(OA)
check("archive from part A's second row onward unchanged below the journal, from part D onward unchanged; +10 lines",
      A[t + 3:dt + 2] == OA[ot + 2:odt + 2] and A[dt + 8:st + 2] == OA[odt + 2:ost + 2] and A[st + 5:] == OA[ost + 2:] and added == 10)
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons unchanged: 140 lessons, last is the lesson of run 91", len(numbered) == 140 and numbered[-1].startswith("140. Khi đóng một hạng mục bằng tài liệu"))
scan = log("AD-60a-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60a-run-begin.out']" in scan)
release = log("AD-60a-release.log")
check("release log clean, own token matched, no lock left",
      f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "age=27 minutes" in release
      and "token của lượt này khớp token trong tệp khóa: yes" in release and "trùng khít: yes" in release and "cây sạch sau commit ghi sổ: yes" in release
      and "run-revoke" not in release.replace("không gọi run-revoke", "") and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-92.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 12. Bảng điều khiển và chi phí']" in guard
      and f"archive numstat: 0 removed, {added} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-60a-shape-records.log")
check("shape check: 2 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 2 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
chk = log("AD-60a-check-real.log")
check("phrase check on the real preview: 60 ok, 0 bad; seed proof 23/23",
      sum(1 for line in chk.split("\n") if line.startswith("ok ")) == 60 and "BAD checks: 0" in chk and not any(re.match(r"^BAD +\|", line) for line in chk.split("\n"))
      and "SEED PROOF: 23/23 caught" in log("AD-60a-seed.log") and "MISSED" not in log("AD-60a-seed.log") and "CRASH" not in log("AD-60a-seed.log"))
receipt = (EVIDENCE / "close-receipt-92.txt").read_text(encoding="utf-8")
check("close receipt of run 92 equals the release log body", receipt.strip() == release.strip() and receipt.lstrip().startswith("=== Lượt 92: mở AD-60 (MKT-14 ngoài tín hiệu nghiệm thu trong sandbox) bằng phiếu 15 trường trước khi viết mã"))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

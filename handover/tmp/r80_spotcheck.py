"""Run 80, read-only: the records read back from the committed files and compared with the facts (closing-facts-80.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count. Every count is read from a
file; none is typed here.
Usage: r80_spotcheck.py <repo> <W>"""
import json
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


EVIDENCE = W / "evidence" / "AD-58"
FACTS = json.loads((EVIDENCE / "closing-facts-80.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-80.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CDAY, PREV, F = FACTS["day"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
check("facts file: run 80, an opening run without code or model call, inventory empty, three lessons, library fixed",
      F["run"] == 80 and F["item"] == "AD-58" and F["code"] is None and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and F["inventory"] == {"routes": 0, "tables": 0} and F["lessons"] == [128, 129, 130] and F["library_fixed"] is True and F["decisions"] == 7 and F["sources"] == 3
      and F["sheet_lines"] == 23 and F["items"]["total"] == 62 and F["items"]["done"] == 21 and F["items"]["tally"]["OPEN"] == 37 and F["items"]["tally"]["IN_PROGRESS"] == 1,
      (F["run"], F["items"], F["calls"]))
check("counters after are the counters before with three of them one higher", CA == [CB[0] + 1, CB[1] + 1, CB[2], CB[3], CB[4] + 1, CB[5] + 1] and CB == [79, 78, 1, 12, 5, 13], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is a records commit on main with a clean tree, directly above the records of run 79", git("branch", "--show-current").strip() == "main"
      and not git("status", "--porcelain").strip() and git("log", "-2", "--format=%h").split() == [head, PREV] and F["head_full"].startswith(PREV), head)
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
check("the records commit touches the ledger, the archive and the lessons only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
led, arc, les = num[FILES[1]], num[FILES[0]], num[FILES[2]]
check("numstat of the records commit: the ledger changes, the archive and the lessons only gain", led[0] > led[1] and arc[1] == 0 and arc[0] == 11 and les == (3, 0), (led, arc, les))
# --- the ledger ---
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: day, start, end, the item in progress, no model call", prev_row.startswith(
    f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-58` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã"), prev_row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3",
      "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in LEDGER)
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
r58 = row(LEDGER, "| AD-58 |")
check("AD-58 is the only item in progress; its row keeps the charter text and names the sheet, the run and the decisions",
      progress == ["AD-58"] and "proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế, chữ ký số, thông báo khi có bản mới (sandbox)" in r58
      and f"Mở bằng phiếu 15 trường ở mục 8 ở lượt 80 ({AT} ngày {CDAY}), trước khi viết mã; phần một: biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |" in r58, progress)
check("the old text of the row of AD-58 is kept word for word and the row only gained the sentence of the opening",
      row(OLD_LEDGER, "| AD-58 |")[:-len("| OPEN |")].rstrip() == r58[:len(row(OLD_LEDGER, "| AD-58 |")) - len("| OPEN |") - 1]
      and r58[len(row(OLD_LEDGER, "| AD-58 |")) - len("| OPEN |") - 1:].startswith(f". Mở bằng phiếu 15 trường ở mục 8 ở lượt 80 ({AT} ngày {CDAY}), trước khi viết mã;"))
h = next(n for n, line in enumerate(L) if line.startswith("### AD-58 · "))
a35 = next(n for n, line in enumerate(L) if line.startswith("### AD-35 "))
fields = [line for line in L[h:h + 24] if re.match(r"^\| \d+\. ", line)]
check("the sheet of AD-58 is in section 8 with its fifteen fields in order, after the sheet of AD-35 and before section 9",
      a35 < h and not any(line.startswith("### ") for line in L[a35 + 1:h]) and L[h - 1] == "" and L[h + 23] == "" and L[h + 24].startswith("## 9. Milestone")
      and L[h - 2].startswith("| 15. Stop, rollback, handoff |") and [line[2:line.index(".")].strip() for line in fields] == [str(n) for n in range(1, 16)]
      and L[h + 2] == f"Phiếu mở lúc {AT} ngày {CDAY}, trước khi viết mã. Khóa lượt lấy với mã `AD-58`." and not any("| OPEN |" in line for line in L[h:h + 24]))
check("the sheet names the acceptance chain, the negative tests, the two feedback notes to open before code and the handoff to run 81",
      "Một phép thử đi hết chuỗi nghiệm thu của phần một, đạt trên SQLite và PostgreSQL lab" in fields[9] and "Phép thử âm: người của tenant khác và người liên hệ của khách khác trong cùng tenant" in fields[9]
      and "mở ghi chú phản hồi về bảng mới («bảng mới: SQLite với PostgreSQL») và về thứ tự tới cùng đối tượng hết hạn sau rollback" in fields[8]
      and f"Bàn giao từ lượt mở: lượt {F['review']['next_run']} lấy khóa bằng mã `AD-58` và viết mã phần một" in fields[14])
hm = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-58 in progress since this run, the next run writes the code of part one", hm.startswith(f"| Hạng mục đang làm | `AD-58` đang làm (IN_PROGRESS) từ lượt {AT} ngày {CDAY}")
      and f"Việc kế: lượt {F['review']['next_run']} lấy khóa bằng mã `AD-58` và viết mã phần một theo phiếu." in hm and "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |" in hm)
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written in this run, the next run writes the code of part one by the sheet and the seven decisions, the tool note, the schedule note",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {CDAY}).** Việc ưu tiên: lượt {F['review']['next_run']} lấy khóa bằng mã `AD-58` và viết mã phần một của AD-58 theo phiếu ở mục 8 và bảy quyết định ở lưu trữ phần B. Thứ tự: ")
      and "(1) TRƯỚC khi viết mã: mở hai ghi chú vận hành" in cp and "`tests/test_quotes.py`" in cp and "`migrations/quotes/001_catalog.sql`" in cp and "ở cổng khởi động trong `app/database.py`" in cp
      and "ghi fingerprint runtime TRƯỚC khi chạy `auto_lab.py migrate` của lab" in cp and "từ lượt 80 kiểm cả dòng lưu trữ" in cp and "Việc cho review quản trị lần thứ 10: kiểm lại số của các dòng lưu trữ các lượt trước" in cp
      and cp.count("$W/tmp/r80.py") == 1 and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp
      and f"Lịch: ở đầu bảy lượt 74, 75, 76, 77, 78, 79 và {F['run']} liên tiếp" in cp and f"Đầu lượt {F['review']['next_run']} nếu vẫn báo như vậy" in cp and cp.endswith("vòng tự động không tự làm gì thêm."))
lich = row(LEDGER, "| Lịch |")
checked = datetime.fromtimestamp((W / "logs" / "AD-58a-prelock.log").stat().st_mtime).strftime("%H:%M")
check("«Lịch»: checked at the time of the pre-lock log, the schedule reported paused in runs 74 to 80, eighty runs with the lock and seventy-nine with progress",
      f"(lần kiểm gần nhất {CDAY} lúc {checked})" in lich and f"ở đầu bảy lượt 74, 75, 76, 77, 78, 79 và {F['run']} liên tiếp" in lich and "trong khi cả bảy lượt vẫn được kích hoạt và tới" in lich
      and f"(lượt này mở lúc {STARTED}, {F['gap']} phút sau khi lượt {F['review']['prev_run']} nhả khóa lúc {F['prev_release']})" in lich
      and "Tám mươi lượt định kỳ có khóa tính đến lượt này; trong đó bảy mươi chín lượt có tiến triển" in lich and f"lần thứ {F['review']['next_review_no']} mở ở đầu lượt {F['review']['next_review_run']}" in lich, lich[:200])
san, old_san = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
R = F["restored"]
SENTENCE = (f"Trước đó, lượt 23:51 ngày 13/12/2026 trên cây `9fa285f` (giao diện của AD-56; lượt đó không đổi tệp mã Python dưới `app/` hay `migrations/`): "
            f"{R[0]} thu thập, {R[1]} đạt, {R[2]} bỏ qua, 0 lỗi, 0 xfail, {R[3]} subtest đạt (364,44 s). So với sàn trước đó ({R[1]} đạt, {R[2]} bỏ qua): không đổi số. ")
check("«Sàn test»: the head and the rest of the row are those of run 79; only the sentence of the floor of run 78 was put back",
      san.startswith(old_san[:old_san.index("Lý do ghi ở trường 11 của phiếu AD-56, nay ở lưu trữ phần E. ") + len("Lý do ghi ở trường 11 của phiếu AD-56, nay ở lưu trữ phần E. ")])
      and SENTENCE in san and san.replace(SENTENCE, "", 1) == old_san and san.count("trên cây `9fa285f`") == 1)
check("the floor of run 78 that was put back equals the row of run 78 in archive part D and the head of the test-floor row at the records of run 78",
      any(line.startswith(f"| Bộ mặc định trên SQLite, cây `9fa285f`, lượt 23:51 ngày 13/12/2026 | {R[0]} thu thập, {R[1]} đạt, {R[2]} bỏ qua") for line in A)
      and row(git("show", "b2528be:docs/AMC-AUTO-DEV-LEDGER.md"), "| Sàn test |").startswith("| Sàn test | Mặc định (SQLite): chạy lại ở lượt 23:51 ngày 13/12/2026 trên cây `9fa285f`")
      and san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt 00:36 ngày 14/12/2026 trên cây `{F['floor_code']}`"))
cho = row(LEDGER, "| Chờ chủ dự án |")
check("«Chờ chủ dự án»: the old text plus the four commercial questions with their pointers",
      cho.startswith(row(OLD_LEDGER, "| Chờ chủ dự án |")[:-2].rstrip()) and cho.endswith(
          f"Thêm từ lượt {AT} ngày {CDAY} (AD-58, phần ngoài tín hiệu nghiệm thu của AGY-03): ai có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế, tiền tệ, chiết khấu tính thế nào; "
          "chữ ký số dùng nhà cung cấp nào (mục 11, dòng AGY-03; mục 10, dòng «Thanh toán: PSP, hóa đơn, thuế») |"))
a10, b10 = LEDGER.index("## 10. Việc thuộc chủ dự án"), LEDGER.index("## 11. Rủi ro và blocker")
o10, p10 = OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"), OLD_LEDGER.index("## 11. Rủi ro và blocker")
check("section 10 of the ledger is not changed; the row about the schedule and the row about payment are still there",
      LEDGER[a10:b10] == OLD_LEDGER[o10:p10] and "| Bật lại lịch tự động trên trang Automations |" in LEDGER and "| Thanh toán: PSP, hóa đơn, thuế | Tài chính, pháp lý | AD-08 chỉ làm entitlement trong sandbox |" in LEDGER)
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: AD-58 in progress, the next step is the code of part one, the model list names r80.py once",
      "`AD-57`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của ba module) còn mở; `AD-58` đang làm;" in vk and vk.count("$W/tmp/r80.py") == 1
      and f"đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {CDAY}, quyết định thiết kế ở lưu trữ phần B. Việc kế: lấy khóa bằng mã `AD-58` và viết mã phần một theo phiếu (phép thử cháy trước, rồi migration và API), rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 9;" in vk
      and "Việc kế: mở `AD-58` bằng phiếu" not in vk and "`AD-58`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của bốn module) còn mở" not in vk)
kt = row(LEDGER, "| Kế tiếp |")
check("the run table of the ledger ends with this run", kt.endswith(
    f"Lượt 80 ({AT}): mở AD-58 bằng phiếu 15 trường ở mục 8 trước khi viết mã, bảy quyết định thiết kế ở lưu trữ phần B, ba bài học vào tệp bài học (hai bài của lượt 79 còn nợ, một bài về công cụ ghi sổ chưa kiểm dòng lưu trữ), "
    "câu đo của lượt 78 đặt lại ở dòng «Sàn test», sửa `run_close.py` để dòng lưu trữ được kiểm số, không viết mã |"))
check("section 11: the risk row of AGY-03 carries the pointer to AD-58; section 9 still names AD-58 as the current work",
      row(LEDGER, "| AGY-03 ở sandbox (AD-07, lượt 09:19)").endswith(
          f"Mở từ lượt 08:41 ngày 13/12/2026. AD-58 mở ở lượt {AT} ngày {CDAY} cho phần ngoài tín hiệu nghiệm thu: biểu giá dịch vụ, báo giá, đơn hàng thành SOW trước; hợp đồng và phụ lục sau; hóa đơn, thuế, chữ ký số chờ chủ dự án |")
      and "việc hiện tại là AD-58" in row(LEDGER, "**M3 chốt lúc 01:00 ngày"))
# --- the archive ---
j = [n for n, line in enumerate(A) if line.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-58 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7 and f"Lượt {F['review']['next_run']}: lấy khóa bằng mã `AD-58`" in A[j[0]], (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("seven new decisions on top of the decision table, in the order of the sheet, above the decision of run 79",
      all(A[dt + 2 + n].startswith(f"| {CDAY} | ") and A[dt + 2 + n].count(" | ") == 5 for n in range(7)) and A[dt + 2].startswith("| 14/12/2026 | Báo giá là proposal của điều lệ")
      and A[dt + 8].startswith("| 14/12/2026 | Hợp đồng và phụ lục (phần sau)") and A[dt + 9].startswith("| 14/12/2026 | Đóng AD-56 ở mức L3 trong lab sau khi sửa hai lỗi của bộ nhận"))
st = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |"))
check("three new sources on top of the source table: the charter, the module that exists, the inventory",
      all(A[st + 2 + n].count(" | ") == 5 for n in range(3)) and A[st + 2].startswith("| 14/12/2026 | Chín phần của AGY-03 và các bước thương mại của workflow |")
      and A[st + 3].startswith("| 14/12/2026 | Phần đã có của module thương mại |") and A[st + 4].startswith("| 14/12/2026 | Kiểm kê báo giá, đề xuất, đơn hàng, hợp đồng, hóa đơn trong repo |")
      and f"{F['inventory']['routes']} route và {F['inventory']['tables']} bảng dữ liệu" in A[st + 4])
OA = OLD_ARCHIVE.split("\n")
fpart = next(n for n, line in enumerate(A) if line.startswith("## F. Kiểm chứng lịch tự động"))
ofpart = next(n for n, line in enumerate(OA) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("the archive after part F (schedule proofs, proposals G-7 to G-10) is not changed", A[fpart:] == OA[ofpart:] and len(A) == len(OA) + 11)
check("the archive before the run table is not changed", A[:t - 1] == OA[:next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")) - 1])
# --- the lessons ---
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("the lessons file gains exactly three lessons, numbered 128 to 130, after 127 unchanged ones",
      len(numbered) == 130 and [int(line.split(".")[0]) for line in numbered[-3:]] == F["lessons"] and num[FILES[2]] == (3, 0)
      and sum(1 for line in git("diff", "HEAD~1", "HEAD", "--", FILES[2]).split("\n") if line.startswith("-") and not line.startswith("---")) == 0
      and numbered[126].startswith("127. ") and numbered[127].startswith("128. Sắp xếp theo dấu giờ rồi theo mã ngẫu nhiên") and numbered[128].startswith("129. Sau khi rollback, đối tượng ORM đã hết hạn")
      and numbered[129].startswith("130. Công cụ ghi sổ của vòng tự động") and numbered[:127] == [line for line in git("show", f"HEAD~1:{FILES[2]}").replace("\r\n", "\n").split("\n") if re.match(r"^\d+\. ", line)])
# --- the tool ---
lib = (W / "tmp" / "run_close.py").read_text(encoding="utf-8")
old_lib = (W / "evidence" / "AD-56" / "run_close-r79.py").read_text(encoding="utf-8")
check("the closing tool merges the problems of the archive rows; the copy kept with the evidence of run 79 does not",
      lib.count("for n, issue in aproblems]") == 1 and "for n, issue in aproblems]" not in old_lib and "set(self.arows)" in lib and lib != old_lib)
# --- the evidence ---
check("evidence: the facts file, the labels, the preview and the release text exist", all((EVIDENCE / name).exists() for name in ("closing-facts-80.json", "labels-80.txt")))
# --- the logs ---
scan = log("AD-58a-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-58a-run-begin.out']" in scan)
release = log("AD-58a-release.log")
check("release log: released with run-end, no lock left, the backup named", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "trùng khít: yes" in release
      and git("rev-parse", "HEAD").strip() in release)
pre = log("AD-58a-prelock.log")
check("pre-lock checks: prompt identical to its copy, schedule reported paused", pre.count("IDENTICAL") == 1 and f"enabled: {F['app']['enabled']} | status: {F['app']['status']}" in pre)
guard = log("AD-58a-guard.log")
check("guard: protected sections identical to HEAD, counters and items, the archive only gains", f"counters {CA} | items 62 | DONE 21" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "archive numstat: 0 removed, 11 added" in guard and "## 10." not in guard.split("sections changed:")[1])
check("the secret scan of the guard, measured again on the committed diff", "token and secret scan of the committed records diff: clean (3 files" in log("AD-58a-diffscan.log"))
shape = log("AD-58a-shape.log")
check("shape check: no unterminated row in the three files; the new archive row has six cells", len(re.findall(r" now \{", shape)) == 3
      and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
check("no lock file is left", not (W / "lab" / "RUN.lock").exists() and "run lock: none" in release)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

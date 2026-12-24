"""Run 81, read-only: the records read back from the committed files and compared with the facts (closing-facts-81.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count. Every count is read from a
file; none is typed here.
Usage: r81_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-81.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-81.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CDAY, PREV, CODE, F = FACTS["day"], FACTS["prev"], FACTS["code"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
D, RV = F["default"], F["review"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
check("facts file: run 81, a code run of AD-58 without a model call, the item commit named, ten item files",
      F["run"] == 81 and F["item"] == "AD-58" and CODE == "4b4d231" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and len(F["files"]) == 10
      and F["items"] == {"total": 62, "done": 21, "tally": {"OPEN": 37, "DONE": 21, "BLOCKED-OWNER": 3, "IN_PROGRESS": 1}}, (F["run"], F["items"], F["calls"], len(F["files"])))
check("facts file: the default suite measured, the fingerprint, the lab run", D["exit"] == 0 and (D["passed"], D["skipped"], D["subtests"]) == (PASSED, SKIPPED, SUBTESTS)
      and F["green"]["6"][1:3] == ["4", "4"] and F["lab"]["3"][1] == "8" and F["lab"]["3"][0] is None and F["fingerprint_count"] == 198, (D, F["lab"]["3"]))
check("counters after are the counters before with three of them one higher", CA == [CB[0] + 1, CB[1] + 1, CB[2], CB[3], CB[4] + 1, CB[5] + 1] and CB == [80, 79, 1, 12, 6, 14], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is a records commit on main with a clean tree, directly above the item commit, which is directly above the records of run 80",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split() == [head, CODE, PREV], (head, git("log", "-3", "--format=%h").split()))
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
check("the records commit touches the ledger, the archive and the lessons only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
led, arc, les = num[FILES[1]], num[FILES[0]], num[FILES[2]]
check("numstat of the records commit: the ledger changes, the archive gains four rows, the lessons gain one", led[0] == led[1] and led[0] > 0 and arc == (4, 0) and les == (1, 0), (led, arc, les))
check("the item commit holds exactly the ten item files named in the facts, and its parent is the records of run 80",
      sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(F["files"]) and git("rev-parse", "--short", f"{CODE}^").strip() == PREV
      and not set(git("show", "--name-only", "--format=", CODE).split()) & {"docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"})
check("the ledger at the item commit is the ledger of the records of run 80 (the sheet amendment was written before the code and committed with the records)",
      git("show", f"{CODE}:docs/AMC-AUTO-DEV-LEDGER.md") == git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"))
# --- the ledger ---
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: day, start, end, the item in progress, no model call, the item commit", prev_row.startswith(
    f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-58` (IN_PROGRESS), không gọi mô hình. Mã phần một của AGY-03 ngoài tín hiệu nghiệm thu (commit `{CODE}`)"), prev_row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3",
      "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in LEDGER)
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
r58, o58 = row(LEDGER, "| AD-58 |"), row(OLD_LEDGER, "| AD-58 |")
check("AD-58 is the only item in progress; its row keeps the old text and gained one sentence naming the code",
      progress == ["AD-58"] and r58.startswith(o58[:-len("| IN_PROGRESS |")].rstrip()) and f"Mã phần một ở `{CODE}` (lượt 81, {AT} ngày {CDAY}): biểu giá, báo giá, đơn hàng, thao tác lập SOW từ đơn hàng, năm hàm phép thử;" in r58
      and r58.endswith("còn trang, tài liệu của phần, hợp đồng và phụ lục, phần đóng | IN_PROGRESS |"), (progress, r58[-260:]))
h = next(n for n, line in enumerate(L) if line.startswith("### AD-58 · "))
a35 = next(n for n, line in enumerate(L) if line.startswith("### AD-35 "))
fields = [line for line in L[h:h + 24] if re.match(r"^\| \d+\. ", line)]
old_fields = [line for line in OLD_LEDGER.split("\n")[next(n for n, line in enumerate(OLD_LEDGER.split("\n")) if line.startswith("### AD-58 · ")):][:24] if re.match(r"^\| \d+\. ", line)]
nums = [line[2:line.index(".")].strip() for line in fields]
check("the sheet of AD-58 is in section 8 with its fifteen fields in order, after the sheet of AD-35 and before section 9",
      a35 < h and not any(line.startswith("### ") for line in L[a35 + 1:h]) and L[h + 24].startswith("## 9. Milestone") and nums == [str(n) for n in range(1, 16)] and len(old_fields) == 15)
F9 = dict(zip(nums, fields))
OF = dict(zip([line[2:line.index(".")].strip() for line in old_fields], old_fields))
check("eight fields of the sheet are identical to the opening run; five grew in this run",
      all(F9[n] == OF[n] for n in ("1", "2", "3", "4", "5", "7", "12", "13")) and all(F9[n].startswith(OF[n][:-2].rstrip()) and len(F9[n]) > len(OF[n]) for n in ("9", "10", "11", "14", "15")),
      [n for n in nums if (F9[n] == OF[n]) != (n in ("1", "2", "3", "4", "5", "7", "12", "13"))])
check("the two fields amended before the code carry that amendment and nothing of the closing",
      "Sửa ở lượt 81, trước khi viết mã (sau khi đọc chính sách dòng của phần đã đóng)" in F9["6"] and "Sửa ở lượt 81: dòng báo giá nhận thêm theo phiên bản" in F9["8"] and "Tiến độ lượt" not in F9["6"] + F9["8"])
check("the grown fields end with the sentences of this run",
      F9["9"].endswith("mỗi trigger của PostgreSQL có bản giữ tương ứng trong SQLite (`GUARDS` của `app/quote_models.py`). |")
      and F9["10"].endswith("Chưa làm: trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng. |")
      and F9["11"].endswith(f"bộ mặc định {COLLECTED} phép thử thu thập trên SQLite ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi). |")
      and F9["14"].endswith("`r81_anchors2.py`, `r81_facts.py`, `r81.py`. |") and F9["15"].endswith("rà tiêu chí và đóng ở mức L3 trong lab. |")
      and f"Tiến độ lượt {AT} ngày {CDAY}:" in F9["10"] and f"Kết quả lượt 81:" in F9["11"] and f"Thêm lượt 81:" in F9["14"] and f"Bàn giao từ lượt 81: mã ở `{CODE}`;" in F9["15"])
hm = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-58 in progress with its code, the next run opens with review 10 then the rest of part one",
      hm.startswith(f"| Hạng mục đang làm | `AD-58` đang làm (IN_PROGRESS), mã phần một ở `{CODE}` (lượt {AT} ngày {CDAY})")
      and f"Việc kế: lượt {RV['next_run']} mở bằng review quản trị lần thứ {RV['next_review_no']}, rồi lấy khóa bằng mã `AD-58` và làm phần còn lại theo phiếu." in hm
      and "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |" in hm)
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written in this run; review 10 at the head of the next run, then the page, the document, contract and annex, the closing; the model list, the lab line, the schedule line",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {CDAY}).** Việc ưu tiên: lượt {RV['next_run']} mở bằng review quản trị lần thứ {RV['next_review_no']} (mẫu: `$W/tmp/r66.py` và `$W/tmp/r74.py`")
      and "(1) trang của phần một cho đúng người nhận ở `app/static`" in cp and "(3) hợp đồng và phụ lục: bổ sung phiếu ở trường 6, trường 8 và trường 10 trước khi viết mã" in cp
      and "(4) rà từng tiêu chí của trường 10" in cp and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp
      and cp.count("$W/tmp/r81.py") == 1 and cp.count("$W/tmp/r80.py") == 1
      and "của PR & Influence ở mức 1, của bộ nhận webhook ở mức 1 và của báo giá ở mức 1; ghi fingerprint runtime của cây trước khi chạy `migrate`" in cp
      and f"Lịch: ở đầu tám lượt 74, 75, 76, 77, 78, 79, 80 và {F['run']} liên tiếp" in cp and f"Đầu lượt {RV['next_run']} nếu vẫn báo như vậy" in cp and cp.endswith("vòng tự động không tự làm gì thêm.")
      and "Việc dang: không có mã dở; cây sạch sau commit ghi sổ. Khâu chốt:" in cp)
lich = row(LEDGER, "| Lịch |")
checked = datetime.fromtimestamp((W / "logs" / "AD-58b-prelock.log").stat().st_mtime).strftime("%H:%M")
check("«Lịch»: checked at the time of the pre-lock log, the schedule reported paused in runs 74 to 81, eighty-one runs with the lock and eighty with progress",
      f"(lần kiểm gần nhất {CDAY} lúc {checked})" in lich and "ở đầu tám lượt 74, 75, 76, 77, 78, 79, 80 và 81 liên tiếp" in lich and "trong khi cả tám lượt vẫn được kích hoạt và tới" in lich
      and f"(lượt này mở lúc {STARTED}, {F['gap']} phút sau khi lượt {F['run'] - 1} nhả khóa lúc {F['prev_release']})" in lich
      and "Tám mươi mốt lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi lượt có tiến triển" in lich and f"lần thứ {RV['next_review_no']} mở ở đầu lượt {RV['next_review_run']}" in lich, lich[:200])
san, old_san = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
TAIL = old_san[old_san.index("đóng AD-56: hai sửa đổi nhỏ"):]
check("«Sàn test»: a new head with the numbers of the default suite of this run, then the old row word for word",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {CDAY} trên cây `{CODE}` (thêm tệp phép thử của AD-58, `tests/test_quotes.py`: 5 hàm, 8 phép thử thu thập, 4 đạt, 4 bỏ qua;")
      and f"{COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({D['seconds'].replace('.', ',')} s). So với sàn trước đó (716 đạt, 429 bỏ qua): thêm 4 đạt và 4 bỏ qua" in san
      and san.endswith(TAIL) and f"Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. Trước đó, lượt 00:36 ngày 14/12/2026 trên cây `00baf8e` ({TAIL}" in san
      and san.count("Trước đó, lượt 00:36 ngày 14/12/2026 trên cây `00baf8e`") == 1 and san.count("chạy lại ở lượt 00:36 ngày 14/12/2026") == 0)
check("the floor row names the tree of the item commit in Git and the verdict of the default log",
      git("cat-file", "-t", CODE).strip() == "commit" and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed in {D['seconds']}s" in log("AD-58b-default.log"))
ktrow = row(LEDGER, "| Kiểm thử |")
check("«Kiểm thử»: the head carries the new numbers and the pointer to field 11 of the sheet of AD-58",
      ktrow.startswith(f"| Kiểm thử | Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (lượt {AT} ngày {CDAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05")
      and ktrow.endswith(row(OLD_LEDGER, "| Kiểm thử |")[row(OLD_LEDGER, "| Kiểm thử |").index("Số của lượt 15:53 ngày 11/12/2026"):]))
fp = row(LEDGER, "| Fingerprint runtime |")
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check("«Fingerprint runtime»: the newest fingerprint of the lock file, written before the lab migrate of this run; the previous one kept",
      f"fingerprint mới nhất `{keys[-1][:12]}` ghi ở lượt {F['appends'][0]} ngày {CDAY} khi thêm module báo giá của AD-58" in fp and f"{len(keys)} fingerprint trong tệp khóa; trước đó fingerprint `{keys[-2][:12]}` ghi ở lượt 00:21 ngày 14/12/2026" in fp
      and f"{len(keys) - 1} fingerprint trong tệp khóa lúc đó;" in fp and datetime.fromtimestamp((W / "logs" / "AD-58b-lock-append-1.log").stat().st_mtime) <= datetime.fromtimestamp((W / "logs" / "AD-58b-lab-migrate-1.log").stat().st_mtime)
      and fp.endswith(row(OLD_LEDGER, "| Fingerprint runtime |")[row(OLD_LEDGER, "| Fingerprint runtime |").index("phát hiện trên PostgreSQL lab), sau một fingerprint khác ở lượt 22:57 ngày 13/12/2026"):]))
a10, b10 = LEDGER.index("## 10. Việc thuộc chủ dự án"), LEDGER.index("## 11. Rủi ro và blocker")
o10, p10 = OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"), OLD_LEDGER.index("## 11. Rủi ro và blocker")
check("section 10 of the ledger is not changed; the row about the schedule and the row about payment are still there",
      LEDGER[a10:b10] == OLD_LEDGER[o10:p10] and "| Bật lại lịch tự động trên trang Automations |" in LEDGER and "| Thanh toán: PSP, hóa đơn, thuế | Tài chính, pháp lý | AD-08 chỉ làm entitlement trong sandbox |" in LEDGER)
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: AD-58 has its code, the next step is the rest of part one, the model list names r81.py once",
      f"đã có mã phần một ở `{CODE}` (lượt {AT} ngày {CDAY})" in vk and vk.count("$W/tmp/r81.py") == 1 and vk.count("$W/tmp/r80.py") == 1 and "Việc kế: phần còn lại của `AD-58` (trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab), rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 9;" in vk
      and "Việc kế: lấy khóa bằng mã `AD-58` và viết mã phần một" not in vk and "đã mở bằng phiếu ở mục 8 ở lượt 01:12 ngày 14/12/2026, quyết định thiết kế ở lưu trữ phần B. Việc kế" not in vk)
kt = row(LEDGER, "| Kế tiếp |")
check("the run table of the ledger ends with this run, after the sentence of run 80",
      kt.endswith(f"Lượt 81 ({AT}): mã phần một của AD-58 (`{CODE}`): biểu giá dịch vụ, báo giá có dòng chụp giá theo phiên bản, đơn hàng của khách theo digest, thao tác lập SOW từ đơn hàng; 5 hàm phép thử đạt trên SQLite và PostgreSQL lab |")
      and "Lượt 80 (01:12): mở AD-58 bằng phiếu 15 trường ở mục 8 trước khi viết mã, bảy quyết định thiết kế ở lưu trữ phần B" in kt and kt.startswith(row(OLD_LEDGER, "| Kế tiếp |")[:-2].rstrip()))
# --- the archive ---
j = [n for n, line in enumerate(A) if line.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-58 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table, above the row of run 80", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7
      and A[t + 3].startswith("| 2026-12-14, 00:47 đến 01:12 | AD-58 |") and f"Lượt {RV['next_run']}: review quản trị lần thứ {RV['next_review_no']} ở đầu lượt" in A[j[0]], (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one new decision on top of the decision table, above the seven decisions of run 80",
      A[dt + 2].startswith(f"| {CDAY} | SOW của một đơn hàng do nhân viên lập bằng một thao tác riêng") and A[dt + 2].count(" | ") == 5 and A[dt + 2].endswith("| Vòng tự động |")
      and A[dt + 3].startswith("| 14/12/2026 | Báo giá là proposal của điều lệ"))
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two new measurements on top of the measurement table: the default suite, then the test file on the lab and on SQLite",
      A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}` (chỉ sổ điều hành chưa commit: phần bổ sung phiếu của lượt này), lượt {AT} ngày {CDAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua")
      and A[mt + 3].startswith(f"| `tests/test_quotes.py` trên PostgreSQL lab (`AMC_TEST_PG=1`), cây chưa commit `{CODE}`, lượt {AT} ngày {CDAY} | 8 đạt, 0 bỏ qua, 0 lỗi")
      and A[mt + 2].count(" | ") == 1 and A[mt + 3].count(" | ") == 1 and not A[mt + 4].startswith("| Bộ mặc định trên SQLite, cây `4b4d231`"))
OA = OLD_ARCHIVE.split("\n")
fpart = next(n for n, line in enumerate(A) if line.startswith("## F. Kiểm chứng lịch tự động"))
ofpart = next(n for n, line in enumerate(OA) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("the archive after part F (schedule proofs, proposals G-7 to G-10) is not changed", A[fpart:] == OA[ofpart:] and len(A) == len(OA) + 4)
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("the archive before the run table is not changed; the part between the tables only gained the four rows", A[:t - 1] == OA[:ot - 1])
# --- the lessons ---
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
old_numbered = [line for line in git("show", f"HEAD~1:{FILES[2]}").replace("\r\n", "\n").split("\n") if re.match(r"^\d+\. ", line)]
check("the lessons file gains exactly one lesson, numbered 131, after 130 unchanged ones",
      len(numbered) == 131 and numbered[-1].startswith("131. Trước khi viết mã của một module mới, đọc chính sách chèn của module lân cận đã đóng") and numbered[-1].endswith("Lượt 81.")
      and numbered[:130] == old_numbered and len(old_numbered) == 130)
# --- the evidence and the logs ---
check("evidence: the facts file, the labels, the guard log and the release text exist", all((EVIDENCE / name).exists() for name in ("closing-facts-81.json", "labels-81.txt", "guard-81.log"))
      and (W / "tmp" / "AD-58b-release.txt").exists())
scan = log("AD-58b-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-58b-run-begin.out']" in scan)
release = log("AD-58b-release.log")
check("release log: released with run-end and the token of this run, no lock left, the backup named", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release
      and "token của lượt này khớp token trong tệp khóa: yes" in release and "không gọi run-revoke" in release and "trùng khít: yes" in release and git("rev-parse", "HEAD").strip() in release)
pre = log("AD-58b-prelock.log")
check("pre-lock checks: prompt identical to its copy, schedule reported paused", pre.count("IDENTICAL") == 1 and f"enabled: {F['app']['enabled']} | status: {F['app']['status']}" in pre)
guard = (EVIDENCE / "guard-81.log").read_text(encoding="utf-8")
check("guard: protected sections identical to HEAD, counters and items, the archive only gains, the secret scan clean", f"counters {CA} | items 62 | DONE 21" in guard
      and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed, 4 added" in guard and "## 10." not in guard.split("sections changed:")[1]
      and "token and secret scan of the diff: clean" in guard)
check("the logs of the run: red before the code, the lab green at the third run, ruff, the widths, the inventory, the lock, the migrate",
      "No module named 'app.quotes'" in log("AD-58b-quotes-red-sqlite.log") and "8 passed in" in log("AD-58b-quotes3-lab.log") and "4 passed, 4 skipped" in log("AD-58b-quotes6-sqlite.log")
      and "All checks passed!" in log("AD-58b-ruff-final.log") and "columns too narrow: 0" in log("AD-58b-widths.log") and "1 passed" in log("AD-58b-inventory.log")
      and "RESULT: APPROVABLE" in log("AD-58b-lock-check-1.log") and "RESULT: APPROVED" in log("AD-58b-lock-check-2.log") and "Migrations and releases are current." in log("AD-58b-lab-migrate-1.log")
      and "10 passed" in log("AD-58b-commercial-lab.log") and log("AD-58b-default.log").split("\n")[0] == f"tree {CODE} uncommitted=1")
shape = log("AD-58b-shape.log")
check("shape check at HEAD: no unterminated row in the three files", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
check("no lock file is left", not (W / "lab" / "RUN.lock").exists() and "run lock: none" in release)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)

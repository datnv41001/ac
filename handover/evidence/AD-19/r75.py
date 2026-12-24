"""Run 75: the last part of AD-19 and its closing. The item's files (the section of the negative-test matrix, the reading test, the threat
model's two gap pointers) are committed on their own before this script runs. The script grows five fields of the sheet, moves the
sheet from ledger section 8 to archive part E with «Kết quả» and «Thách thức dành cho người phản biện», opens the item AD-61 for the
tests that are still missing, adds the two risk rows T-03 and T-06, and writes the rows of sections 0, 7 and 9, the journal, one
decision, one measurement row and the checkpoint for the next run. --dry --provisional tests the anchors with placeholder numbers of
the default suite while that suite still runs; the real write needs the suite's verdict.
Usage: r75.py <repo> <W> <item commit> [--dry] [--provisional]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W, ITEM = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
DRY, PROVISIONAL = "--dry" in sys.argv[4:], "--provisional" in sys.argv[4:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, NEW, BRIEF_HEAD = "AD-19c", "e306809", "AD-61", "### AD-19 · Threat model cho bốn module mới của giai đoạn 3"
BRIEF = BRIEF_HEAD
DOC, TEST, MATRIX = "docs/AMC-THREAT-MODEL-STAGE3.md", "tests/test_threat_model_stage3.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
CHECKPOINT = "**Checkpoint cho lượt kế"
EVIDENCE = W / "evidence" / "AD-19"
c = Closing(repo, W, DRY, "r75")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def d(value):
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def verdict(name):
    body = c.log(name).replace("\r\n", "\n").split("\n")
    return next((line.strip() for line in reversed(body) if re.search(r"^\d+ (passed|failed)", line)), "")


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


# --- facts: Git, the lock, the model, the automation, the suites -------------------------------------------------------------------
H = c.head()
assert H["head"] == ITEM and H["backup"] == PREV, H
c.commits(PREV, {ITEM: sorted([DOC, MATRIX, TEST])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation-check.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCKDAY = re.search(r"started=(\d{4}-\d\d-\d\d)T\d\d:\d\d:\d\d", c.log(f"{PREFIX}-lock.txt")).group(1)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-19b-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
if PROVISIONAL and "pytest exit=" not in c.log(f"{PREFIX}-default.log"):
    D = {"exit": 0, "passed": 712, "skipped": 420, "subtests": 43, "seconds": "0", "provisional": True}
else:
    D = c.pytest_log(f"{PREFIX}-default.log", tree=ITEM)["pytest"]
assert not (D.get("provisional") and not DRY), "the real write needs the verdict of the default suite"
assert (D["exit"], D["passed"], D["skipped"], D["subtests"]) == (0, 712, 420, 43), D
COLLECTED = c.fact(collected=D["passed"] + D["skipped"], zero=0, default=[D["passed"], D["skipped"], D["subtests"]])["collected"]
c.values.update({d(D["seconds"])})
RED, GREEN, GREENPG = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-green.log"), verdict(f"{PREFIX}-green-pg.log")
assert RED.startswith("1 failed, 1 passed") and GREEN.startswith("2 passed") and GREENPG.startswith("2 passed"), (RED, GREEN, GREENPG)
RUFF = c.log(f"{PREFIX}-ruff.log")
assert "All checks passed!" in RUFF and f"tree {PREV} uncommitted=3" in RUFF, RUFF[:300]
FOUR = {}
for branch, name in (("sqlite", f"{PREFIX}-four-sqlite.log"), ("lab", f"{PREFIX}-four-pg.log")):
    hit = re.search(r"^=+ (\d+) passed(?:, (\d+) skipped)? in [\d.]+s", c.log(name), re.M)  # the verdict line of a verbose run starts with «===»
    assert hit and f"tree {PREV}" in c.log(name) and "pytest exit=0" in c.log(name), name
    FOUR[branch] = c.fact(**{f"four_{branch}": [int(hit.group(1)), int(hit.group(2) or 0)]})[f"four_{branch}"]
assert FOUR == {"sqlite": [16, 17], "lab": [33, 0]}, FOUR
MRAW = (repo / MATRIX).read_bytes()
assert MRAW.count(b"\r\n") == MRAW.count(b"\n"), "the matrix keeps CRLF"
MLINES = MRAW.decode("utf-8").replace("\r\n", "\n").split("\n")
m0, m1 = MLINES.index("## Dòng thêm bởi AD-19"), MLINES.index("## Kiểm lại")
MROWS = [line for line in MLINES[m0 + 1:m1] if line.startswith("| 75 |")]
MANDATORY = sorted({row.split(" | ")[2] for row in MROWS})
c.fact(matrix_rows=len(MROWS), matrix_lines=len(MLINES))
assert len(MROWS) == 10 and MANDATORY == ["1 và 2", "3", "5 (phần gửi lại)", "6"], (len(MROWS), MANDATORY)
assert "AD-61" not in "\n".join(MLINES[:m0]) and any(line.startswith("## Dòng thêm bởi AD-05") for line in MLINES[:m0])
DOC_TEXT = (repo / DOC).read_text(encoding="utf-8")
DOC_ROWS = [line for line in DOC_TEXT.replace("\r\n", "\n").split("\n") if line.startswith("|")]
G = c.fact(operations=sum(1 for row in DOC_ROWS if re.search(r"`(GET|POST|PUT|PATCH|DELETE) /api/tenants/", row)), gaps=sum(1 for row in DOC_ROWS if row.startswith("| T-")),
           threats=sum(1 for row in DOC_ROWS if row.startswith("| D-")), citations=len(set(re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", DOC_TEXT))), codes=["T-01", "T-03", "T-06", "T-07", "T-09"],
           codes_all=["T-01", "T-02", "T-03", "T-04", "T-05", "T-06", "T-07", "T-09"])
assert any(line.startswith("| Bật lại lịch tự động trên trang Automations |") for line in c.rows), "section 10 must still hold the owner's row about the schedule"
assert (G["operations"], G["gaps"], G["threats"]) == (26, 9, 8) and G["citations"] >= 20, G
for quoted in ("| AD-61 · trung bình |", "| AD-61 · thấp |", f"({NEW}, chỗ thiếu T-06 ở mục 7)"):
    assert quoted in DOC_TEXT, quoted
CITED = set(re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", DOC_TEXT))
OTHERS = c.fact(cited_other=sorted(f"{file}::{function}" for file, function in CITED if file != TEST))["cited_other"]
assert len(OTHERS) == len(CITED) - 1, (len(OTHERS), len(CITED))  # the document also cites its own reading test, which came after the full run
FULL = c.log("AD-19a-pg-full.log")
assert "1123 passed" in FULL and not [line for line in FULL.split("\n") if line.startswith(("FAILED ", "SKIPPED [")) and any(name in line for name in OTHERS)], "a test the document cites failed or was skipped in the last full run"
c.fact(full_passed=1123)
# --- counters, schedule, items --------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [74, 73, 1, 12, 0, 8], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), r32_at=sched.group(6), r32_day=sched.group(7), since8=values[4], counters=values, new_item=61, thresholds=[20, 30, 60])
assert (N["next_review_run"], N["next_r32"]) == (82, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (61, 19, 38, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
WRAPPED = c.fact(wrapped_lines=len((W / "tmp" / "r75-ledger-wrapped.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")))["wrapped_lines"]
c.tally_folded()
RESULTS = (f"bộ mặc định trên SQLite trên cây `{ITEM}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({d(D['seconds'])} s); sàn tăng một phép thử đọc ma trận; "
           f"bốn tệp phép thử của bốn module: SQLite {FOUR['sqlite'][0]} đạt, {FOUR['sqlite'][1]} bỏ qua; PostgreSQL lab (`AMC_TEST_PG=1`) {FOUR['lab'][0]} đạt")
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
c.fact(enabled=EN)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
NEW_NOTE = review_note
MODEL_OLD = "`$W/tmp/r74.py` cho lượt có review 8 kèm việc của hạng mục,"
MODEL_NEW = f"`$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu (phiếu sang lưu trữ phần E), `$W/tmp/r74.py` cho lượt có review 8 kèm việc của hạng mục,"

# --- the sheet grows by one sentence per field, then leaves ledger section 8 for archive part E -------------------------------------
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5, before
for k in range(h, e):
    trust_text(c.rows[k])
c.brief(BRIEF, "5. Current baseline commit", f"Lúc đóng (lượt {AT} ngày {DAY}): tệp của hạng mục ở `{ITEM}`, sàn bộ mặc định đo trên cây `{ITEM}`.")
c.brief(BRIEF, "6. Scope", f"Tiến độ lượt {AT} ngày {DAY}: thêm mục «Dòng thêm bởi AD-19» vào `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` ({len(MROWS)} dòng, mỗi dòng một phép thử âm có thật của bốn module), hàm phép thử thứ hai đọc mục này, rồi đóng hạng mục; phần phép thử còn thiếu chuyển sang hạng mục {NEW}.")
c.brief(BRIEF, "10. Acceptance criteria", (
    f"Đối chiếu lúc đóng (lượt {AT} ngày {DAY}): (1) tài liệu có đủ (a) đến (f) cho cả bốn module, các điểm (d), (e), (f) có phép thử đọc kiểm bằng máy, (a), (b), (c) kiểm bằng cách đọc; (2) phép thử đọc tài liệu đạt trên SQLite và trên PostgreSQL lab (hai hàm); "
    f"(3) mọi phép thử của bốn module và của phần sản phẩm khác mà tài liệu dẫn ({len(OTHERS)} phép thử khác nhau) có mặt trong bộ đầy đủ có PostgreSQL chạy ở lượt kết thúc giai đoạn, không phép nào lỗi hoặc bỏ qua; hai hàm phép thử đọc tài liệu đạt trên SQLite và với nhánh PostgreSQL lab trong lượt đóng; (4) {G['operations']} thao tác được nêu cùng vai; (5) {G['gaps']} chỗ thiếu, mỗi chỗ có hạng mục (AD-52, AD-56, AD-59, AD-60, {NEW}) hoặc dòng ở mục 11 kèm mức độ (T-01, T-03, T-06, T-07, T-09); "
    f"(6) ruff đạt; bộ mặc định {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, thêm một phép thử với lý do ở trường 11; (7) tài liệu ghi rõ do một mô hình, một phiên viết, chưa có đánh giá độc lập, tối đa L3 trong lab. Đóng ở mức L3 trong lab."))
c.brief(BRIEF, "11. Test requirements", (
    f"Lượt {AT}: thêm hàm phép thử thứ hai vào `{TEST}` (đọc mục «Dòng thêm bởi AD-19» của ma trận): đỏ trước khi mục có mặt, đạt sau khi thêm, trên SQLite và với `AMC_TEST_PG=1`. Bốn tệp phép thử của bốn module chạy lại trên cây `{PREV}`: SQLite {FOUR['sqlite'][0]} đạt, {FOUR['sqlite'][1]} bỏ qua; lab {FOUR['lab'][0]} đạt. "
    f"Bộ mặc định trên cây `{ITEM}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi ({d(D['seconds'])} s); sàn tăng một phép thử thu thập và một phép đạt, ghi ở dòng «Sàn test»."))
c.brief(BRIEF, "14. Required evidence", (
    f"Thêm ở lượt {AT}: `closing-facts-75.json`, `summary-lines-75.txt`, nhãn giờ, phép kiểm đọc lại, công cụ của lượt trong danh sách hash (`r75_matrix.py`, `r75_doc.py`, `r75.py`); `$W/logs/{PREFIX}-*` (không kể tệp chứa token)."))
c.brief(BRIEF, "15. Stop, rollback, handoff", (
    f"Bàn giao từ lượt {AT}: AD-19 đóng; phần phép thử còn thiếu là hạng mục {NEW} (T-03, T-06 ở mục 11); ba chỗ thiếu chưa có hạng mục riêng vẫn mở ở mục 11 (T-01 mức trung bình, T-07 và T-09 mức thấp); lượt kế mở `AD-56` bằng phiếu 15 trường."))
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
assert len(GROWN) == 5 and max(GROWN.values()) <= 1500, (GROWN, after)
sheet = list(c.rows[h:e])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[1] == "" and sheet[2].startswith("Phiếu mở lúc") and sheet[3] == "" and sheet[4].startswith("Ưu tiên bậc") and sheet[5] == "", sheet[:3]
assert sheet[6] == "| Trường | Nội dung |" and sheet[7] == "|---|---|" and sheet[8].startswith("| 1. Task ID |") and sheet[17].startswith("| 10. Acceptance criteria |") and sheet[22].startswith("| 15. Stop, rollback, handoff |"), [line[:40] for line in sheet[6:9] + sheet[16:18] + sheet[22:]]
assert c.rows[h - 1] == "" and c.rows[e - 1] == "" and c.rows[e].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[e][:30])
trust_text(*sheet)
del c.rows[h:e]
OPENED = git("log", "--format=%h", "-S", BRIEF_HEAD, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert OPENED == "0647d0e" and f"mở AD-19 bằng phiếu (`{OPENED}`)" in c.rows[c._line("| Kế tiếp |")], OPENED
c.fact(opened=OPENED)
CLOSING = (f"Đóng ở lượt định kỳ {AT} ngày {DAY}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab; tài liệu đối chiếu với mã của bốn module bằng phép thử đọc); "
           f"không phải đánh giá bảo mật độc lập và không phải nghiệm thu nghiệp vụ. Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab sau ba lượt có kết quả của hạng mục (lượt mở, lượt có review quản trị lần thứ {N['review_no']}, lượt đóng). "
          f"(1) Tài liệu `{DOC}`: tài sản, chủ thể, ranh giới tin cậy, {G['operations']} thao tác kèm vai và hai lớp giữ, sự kiện audit, tám dòng bắt buộc được ánh xạ, {G['threats']} dạng đe dọa riêng, {G['gaps']} chỗ thiếu kèm mức độ; số của lab lấy từ catalog. "
          f"(2) Phép thử đọc `{TEST}`, hai hàm: tài liệu và mục mới của ma trận gắn với mã (mọi thao tác có dòng kèm vai và phép thử, mọi phép thử được dẫn có thật, mọi sự kiện audit, chính sách và hàm trigger có tên, tám dòng bắt buộc dẫn tới phép thử hoặc chỗ thiếu, mỗi chỗ thiếu có hạng mục hoặc dòng rủi ro kèm mức độ). "
          f"(3) Ma trận `{MATRIX}`: mục «Dòng thêm bởi AD-19», {len(MROWS)} dòng cho dòng 1 và 2, dòng 3, phần «gửi lại» của dòng 5 và dòng 6, mỗi dòng một phép thử âm có thật, đạt trên SQLite và trên lab trong lượt đóng (bốn tệp: SQLite {FOUR['sqlite'][0]} đạt, {FOUR['sqlite'][1]} bỏ qua; lab {FOUR['lab'][0]} đạt). "
          f"(4) {G['gaps']} chỗ thiếu: T-01, T-07, T-09 là dòng ở mục 11; T-03, T-06 là hạng mục {NEW}; T-02, T-04, T-05 thuộc AD-52, AD-59, AD-58, AD-60. "
          f"(5) ruff đạt; bộ mặc định {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi; không đổi tệp dưới `app/`, `migrations/` hay `catalog/`. Hạn chế còn mở ở phần «Thách thức» ngay dưới.")
CHALLENGE = (f"**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết tài liệu, phép thử và phần đối chiếu; chưa có người phản biện độc lập; đọc tài liệu này như một đánh giá bảo mật là đọc quá mức. "
             "(2) Các điểm (a), (b), (c) của tài liệu (tài sản, chủ thể, ranh giới tin cậy) kiểm bằng cách đọc; chỉ các điểm (d), (e), (f) có phép thử đọc bằng máy. "
             "(3) Lớp cơ sở dữ liệu của bốn module được tin theo cách đọc mã và theo phép thử âm ở API; chưa có phép thử SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt (T-03). "
             "(4) Trên lab, đột biến bỏ bộ lọc theo khách của ứng dụng vẫn xanh vì chính sách dòng giữ (T-09): ở nhánh đó phép thử không tự chứng minh được lớp ứng dụng. "
             "(5) Chính sách `incident_report` nhận `owner_id` do người viết đặt và trigger coi người đó là người phụ trách (T-01): mới ghi ở mục 11, chưa sửa mã, chưa có phép thử SQL thô; nếu người phản biện coi đây là lỗi nghiêm trọng thì nó đi trước mọi hạng mục. "
             "(6) Phép thử đọc bắt được phép thử bị xóa, thao tác bị đổi tên, chính sách bị đổi tên; nó không bắt được một lớp giữ đổi cách hoạt động mà giữ nguyên tên. "
             f"(7) Mười dòng của ma trận chỉ là phép thử đã có của bốn module cho dòng 1 và 2, dòng 3, phần «gửi lại» của dòng 5 và dòng 6; dòng 4, dòng 7, dòng 8 và phần webhook của dòng 5 không có phép thử mới cho bốn module. "
             "(8) Kết quả SQLite và lab của các phép thử được dẫn trong ma trận lấy từ một lần chạy trong lượt đóng, trên máy phát triển. "
             "(9) Hạng mục đóng vì mỗi chỗ thiếu đã có hạng mục hoặc dòng rủi ro kèm mức độ; các phép thử còn thiếu chưa tồn tại.")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f - 1] == "" and c.arows[f - 2].startswith("**Thách thức dành cho người phản biện.**") and c.arows[f - 3] == "" and c.arows[f - 4].startswith("**Kết quả.**"), c.arows[f - 4][:40]
assert not any(line.startswith("### AD-19 ") for line in c.arows), "AD-19 already has a sheet in the archive"
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f - 1:f - 1] = BLOCK
c.fact(block=len(BLOCK))

# --- archive: journal, decision, measurement ----------------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-13, {LOCK} đến {AT} | AD-19 | Thêm mục «Dòng thêm bởi AD-19» vào `{MATRIX}` trước «## Kiểm lại» bằng script giữ CRLF: {len(MROWS)} dòng, mỗi dòng một phép thử âm có thật của bốn module (dòng 1 và 2: bốn phép thử, mỗi module một; dòng 3: một; phần «gửi lại» của dòng 5: hai; dòng 6: ba), "
    f"commit đưa phép thử vào repo đọc từ Git, kết quả đo trong lượt này (bốn tệp phép thử của bốn module: SQLite {FOUR['sqlite'][0]} đạt, {FOUR['sqlite'][1]} bỏ qua; lab với `AMC_TEST_PG=1`: {FOUR['lab'][0]} đạt). Hàm phép thử thứ hai của `{TEST}` đọc mục này: đỏ trước khi mục có mặt, đạt sau khi thêm, trên SQLite và với nhánh PostgreSQL lab. "
    f"Tài liệu threat model trỏ hai chỗ thiếu {G['codes'][1]} và {G['codes'][2]} sang hạng mục mới `{NEW}` (quyết định ở phần B): phần phép thử còn thiếu cần mỗi phần một lượt và phép quét dòng 3 chờ độ rộng của G-9. "
    f"Đóng AD-19 ở mức L3 trong lab sau khi đối chiếu bảy điểm của trường 10 (phiếu, «Kết quả» và «Thách thức dành cho người phản biện» ở lưu trữ phần E). Bộ mặc định trên cây `{ITEM}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({d(D['seconds'])} s); sàn tăng một phép thử. "
    f"Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST}` ở đầu lượt trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng có nội dung), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt trước và đọc lại từng dòng mình sửa. "
    f"| `{ITEM}` (ma trận, phép thử, tài liệu), commit sổ, lưu trữ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` (không kể tệp chứa token) | Lượt {N['next_run']}: mở `AD-56` bằng phiếu 15 trường ở mục 8 trước khi viết mã |")
c.decision(f"| {DAY} | Đóng AD-19 với phần phép thử còn thiếu chuyển sang hạng mục riêng {NEW} ({G['codes'][1]}, {G['codes'][2]} của tài liệu threat model) | Mỗi phần (SQL thô cho con trỏ bản và giờ do cơ sở dữ liệu đặt; thân phản hồi lỗi; văn bản mang lệnh hoặc thẻ HTML; sự kiện audit không lộ sang tenant; quét dòng 3 cho mọi route) cần đọc migration và route rồi viết phép thử chạy trên SQLite và trên lab, không gọn trong phần còn lại của hạng mục; phép quét dòng 3 chờ quyết định G-9 về độ rộng; tiêu chí của hạng mục chỉ đòi mỗi chỗ thiếu có hạng mục hoặc dòng rủi ro kèm mức độ | Làm hết trong AD-19 (ba đến bốn lượt nữa, hoãn AD-56 và các hạng mục phần ngoài tín hiệu nghiệm thu); hoặc chỉ ghi {G['codes'][1]}, {G['codes'][2]} ở mục 11 mà không lập hạng mục (việc không có thứ tự ưu tiên) | {NEW} có thể tụt xuống cuối danh sách vì không có tín hiệu nghiệm thu của riêng nó; tài liệu threat model chưa có người phản biện độc lập | Vòng tự động (quyết định kỹ thuật trong phạm vi đã ủy quyền; chủ dự án có thể đổi) |")
c.measure(f"| Bốn tệp phép thử của bốn module (`tests/test_support_desk.py`, `tests/test_commercial.py`, `tests/test_billing.py`, `tests/test_influence.py`), cây `{PREV}`, lượt {AT} ngày {DAY} | SQLite: {FOUR['sqlite'][0]} đạt, {FOUR['sqlite'][1]} bỏ qua, 0 lỗi; PostgreSQL lab với `AMC_TEST_PG=1`: {FOUR['lab'][0]} đạt, {FOUR['lab'][1]} bỏ qua, 0 lỗi. Đo cho mười dòng của mục «Dòng thêm bởi AD-19» trong ma trận (AD-19) |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{ITEM}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({d(D['seconds'])} s). Sàn tăng một phép thử: hàm thứ hai của `{TEST}` đọc mục «Dòng thêm bởi AD-19» của ma trận (AD-19), không dùng fixture cơ sở dữ liệu |")

# --- the ledger: sections 7, 11, 9 --------------------------------------------------------------------------------------------------------
c.swap("| AD-19 |", "việc của hạng mục chưa bắt đầu | IN_PROGRESS |",
       f"việc của hạng mục làm ở lượt 21:42 và lượt {AT} ngày {DAY}: tài liệu `{DOC}`, phép thử đọc `{TEST}` (hai hàm) và mục «Dòng thêm bởi AD-19» của ma trận phép thử âm; đóng ở mức L3 trong lab, phiếu và thách thức phản biện ở lưu trữ phần E; phần phép thử còn thiếu là {NEW} | DONE |")
c.after("| AD-57 |", [
    f"| {NEW} | 5 · Phép thử âm còn thiếu của bốn module giai đoạn 3: SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; thân phản hồi lỗi; văn bản mang lệnh hoặc thẻ HTML; sự kiện audit của một tenant không lộ sang tenant khác; quét dòng 3 cho mọi route (độ rộng theo G-9) | "
    "Người tiếp quản và người phản biện bảo mật có phép thử cho các lớp đang chỉ được tin theo cách đọc mã (T-03, T-06 của `docs/AMC-THREAT-MODEL-STAGE3.md`); tín hiệu xong: mỗi phần có phép thử đạt trên SQLite và PostgreSQL lab, ghi ở ma trận; mỗi phần gọn trong một lượt. "
    f"Mở ở lượt {AT} ngày {DAY} khi đóng AD-19, theo quyết định ở lưu trữ phần B | OPEN |"])
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 20, 39, 0, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến {NEW}): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
c.after("| T-09 · Trên lab, đột biến bỏ bộ lọc theo khách của ứng dụng", [
    f"| {G['codes'][1]} · Chưa có phép thử SQL thô cho con trỏ bản, cho giờ do cơ sở dữ liệu đặt, và chưa có phép quét dòng 3 cho mọi route của bốn module (ghi trong `{DOC}`, mục 7) | Lớp thứ hai của các điểm cuối được tin theo cách đọc mã, chưa theo phép thử: một hồi quy ở chính sách dòng hoặc trigger của bốn module sẽ không được phát hiện | Vòng tự động ({NEW}); mức trung bình | Ghi từ lượt 21:42 ngày 13/12/2026; có hạng mục riêng từ lượt {AT} ngày {DAY} |",
    f"| {G['codes'][2]} · Trong bốn module chưa có phép thử cho thân phản hồi lỗi, cho văn bản mang lệnh hoặc thẻ HTML, và chưa có phép thử khẳng định sự kiện audit của một tenant không lộ sang tenant khác ở bốn module (ghi trong `{DOC}`, mục 7) | Một hồi quy ở lớp ứng dụng hoặc ở trang sẽ không được phát hiện bởi phép thử của module | Vòng tự động ({NEW}); mức thấp | Ghi từ lượt 21:42 ngày 13/12/2026; có hạng mục riêng từ lượt {AT} ngày {DAY} |"])
trust_text(c.rows[c._line("**M3 chốt lúc 01:00 ngày")])
c.swap("**M3 chốt lúc 01:00 ngày", "AD-14 đến AD-19.", f"AD-14 đến AD-18 (AD-19 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}).")

# --- the ledger: section 0 ---------------------------------------------------------------------------------------------------------------
c.counters(*NEW_COUNTERS, NEW_NOTE)
c.replace("| Lịch |", (
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {EN}, trạng thái `{ST}`: lịch của ứng dụng báo tạm dừng ở đầu lượt {RUN - 1} và lượt {RUN} trong khi cả hai lượt vẫn được kích hoạt và tới (lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {RUN - 1} nhả khóa lúc {PREV_RELEASE}); "
    f"đã báo chủ dự án ở mỗi lượt, vòng tự động không tự tạo lịch mới; mục 10 của sổ đã có dòng «Bật lại lịch tự động trên trang Automations». "
    f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(N['prev'])} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày {DAY}); {words(values[3])} lượt không có khóa; "
    f"review 8 gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
    f"lần rà 32 gần nhất ở đầu lượt {N['r32_at']} ngày {N['r32_day']} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |"))
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `AD-19` (đóng), không gọi mô hình. Thêm mục «Dòng thêm bởi AD-19» vào `{MATRIX}` ({len(MROWS)} dòng dẫn tới phép thử âm có thật của bốn module: dòng 1 và 2, dòng 3, phần «gửi lại» của dòng 5, dòng 6) kèm hàm phép thử thứ hai của `{TEST}` đọc mục này (đỏ trước khi thêm, đạt sau khi thêm); "
    f"bốn tệp phép thử của bốn module chạy lại: SQLite {FOUR['sqlite'][0]} đạt, {FOUR['sqlite'][1]} bỏ qua; PostgreSQL lab {FOUR['lab'][0]} đạt; mở hạng mục {NEW} cho phần phép thử còn thiếu ({G['codes'][1]}, {G['codes'][2]} ở mục 11); đóng AD-19 ở mức L3 trong lab (phiếu và thách thức phản biện ở lưu trữ phần E). "
    f"Bộ mặc định trên cây `{ITEM}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({d(D['seconds'])} s); sàn tăng một phép thử (lý do ở dòng «Sàn test»). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-19 (threat model cho bốn module mới của giai đoạn 3) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}, trong lượt có mục mới của ma trận và hàm phép thử đọc mục đó "
    f"(chi tiết ở bảng lượt và phần E của lưu trữ; thách thức phản biện ở ngay dưới phiếu). Việc kế: mở `AD-56` bằng phiếu 15 trường ở mục 8 trước khi viết mã, theo dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
c.swap(VK, "`AD-19` (threat model cho bốn module mới của giai đoạn 3) đang làm: tài liệu `docs/AMC-THREAT-MODEL-STAGE3.md` và phép thử đọc tài liệu đã có (`e001641`), còn dòng ma trận, quyết định về T-03 và T-06, rồi đóng hạng mục.",
      f"`AD-19` (threat model cho bốn module mới của giai đoạn 3) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}: tài liệu `{DOC}`, phép thử đọc tài liệu và mục «Dòng thêm bởi AD-19» của ma trận; phần phép thử còn thiếu là `{NEW}` ({G['codes'][1]}, {G['codes'][2]} ở mục 11).")
c.swap(VK, "làm cùng module tích hợp có webhook, sau AD-19.", "làm cùng module tích hợp có webhook; kế tiếp: mở bằng phiếu 15 trường ở mục 8 trước khi viết mã, thiết kế ghi ở lưu trữ phần B.")
c.swap(VK, MODEL_OLD, MODEL_NEW)
c.tail(VK, "Việc kế: `AD-19` đang làm (còn dòng ma trận và khâu đóng), rồi `AD-56`, rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ 9.",
       f"Việc kế: mở `AD-56` bằng phiếu 15 trường, rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `{NEW}` xếp sau nhóm đó trừ khi chủ dự án đổi.")
ST_ROW = c.rows[c._line("| Sàn test |")]
k0 = ST_ROW.index("Mặc định (SQLite): chạy lại ở lượt 21:42")
MARK = "lý do ghi ở trường 11 của phiếu AD-09, nay ở lưu trữ phần E.)."
k1 = ST_ROW.index(MARK) + len(MARK)
OLD_HEAD = ST_ROW[k0:k1]
trust_text(ST_ROW)
FLOOR_PREV = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", OLD_HEAD)
OLD_SECS = re.search(r"\(([\d,]+) s\)\. So với", OLD_HEAD).group(1)
c.rows[c._line("| Sàn test |")] = ST_ROW.replace(OLD_HEAD, (
    f"Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{ITEM}` (thêm một phép thử thu thập: hàm thứ hai của `{TEST}` đọc mục «Dòng thêm bởi AD-19» của ma trận phép thử âm, không dùng fixture cơ sở dữ liệu; lượt này không đổi tệp dưới `app/` hay `migrations/`): "
    f"{COLLECTED} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({d(D['seconds'])} s). So với sàn trước đó ({FLOOR_PREV.group(2)} đạt, {FLOOR_PREV.group(3)} bỏ qua): đạt thêm một phép thử, bỏ qua không đổi. Lý do ghi ở trường 11 của phiếu AD-19, nay ở lưu trữ phần E. "
    f"Trước đó, lượt 21:42 ngày {DAY} trên cây `e001641`: {FLOOR_PREV.group(1)} thu thập, {FLOOR_PREV.group(2)} đạt, {FLOOR_PREV.group(3)} bỏ qua ({OLD_SECS} s)."))
KT_ROW = c.rows[c._line("| Kiểm thử |")]
k0 = KT_ROW.index("Mặc định 1131 phép thử trên SQLite: 711 đạt")
MARK2 = "và của phiếu AD-19 ở mục 8)."
k1 = KT_ROW.index(MARK2) + len(MARK2)
trust_text(KT_ROW)
c.rows[c._line("| Kiểm thử |")] = KT_ROW.replace(KT_ROW[k0:k1], (
    f"Mặc định {COLLECTED} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DAY}, cây `{ITEM}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19, nay ở lưu trữ phần E)."))
c.tail("| Kế tiếp |", "tài liệu threat model của bốn module và phép thử đọc tài liệu (`e001641`)", (
    f"tài liệu threat model của bốn module và phép thử đọc tài liệu (`e001641`); Lượt {RUN} ({AT}): mục «Dòng thêm bởi AD-19» của ma trận ({len(MROWS)} dòng) với hàm phép thử đọc mục, mở {NEW}, đóng AD-19 ở mức L3 trong lab (`{ITEM}`)"))
# --- the checkpoint for the next run -------------------------------------------------------------------------------------------------------
k = c._line(CHECKPOINT)
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
assert CP.startswith("**Checkpoint cho lượt kế (ghi lúc ") and a0 < a1
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-56` (không còn hạng mục IN_PROGRESS) và mở hạng mục bằng phiếu 15 trường ở mục 8 TRƯỚC khi viết mã: trường 4 dẫn mẫu ở `docs/PR16-ONBOARDING.md`; nội dung ở dòng `| AD-56 |` của mục 7 (bộ nhận webhook đầu tiên theo điều lệ trong sandbox: tuyến `POST /v1/webhooks/` có xác minh chữ ký và idempotency nghiêm ngặt, cùng phép thử âm của dòng 5; một bộ nhận cho một provider thử, không nối nền tảng thật; thiết kế ghi ở lưu trữ phần B). "
    "Bắt đầu bằng: `docs/PRODUCT_SPEC_V1.md` (tuyến webhook), tìm `webhook` dưới `app/`, `migrations/` và `docs/` để biết module nào đã có tích hợp webhook, dòng 5 của `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, phần B của lưu trữ; quyết định thiết kế (xác minh chữ ký, idempotency, provider thử, chữ ký thử, bảng lưu sự kiện) ghi ở lưu trữ phần B; phép thử âm cháy trước (webhook lỗi hoặc phát lại không nhân đôi chi tiêu quảng cáo, đăng bài, thư hay hóa đơn). "
    f"Mở xong còn giờ thì làm theo phiếu; mỗi lần đổi `app/` hay `migrations/` theo quy trình `auto_runtime_lock.py`. Sau AD-56: AD-58, AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `{NEW}` (phép thử còn thiếu của bốn module) xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. ")
OLD_KH = "Khâu chốt: tệp của hạng mục (tài liệu, phép thử, dòng ma trận) commit riêng trước guard"
assert CP.count(OLD_KH) == 1
REST = CP[a1:].replace(OLD_KH, "Khâu chốt: tệp của hạng mục (mã, migration, phép thử, tài liệu module) commit riêng trước guard")
OLD_NOTE = f"Lịch: ở đầu lượt {RUN - 1} ứng dụng báo `enabled` 0, `paused` trong khi lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án. Đầu lượt {RUN} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới."
assert REST.count(OLD_NOTE) == 1
REST = REST.replace(OLD_NOTE, f"Lịch: ở đầu lượt {RUN - 1} và {RUN} ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả hai lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm.")
assert REST.count(MODEL_OLD) == 1
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST.replace(MODEL_OLD, MODEL_NEW)
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": "AD-19", "code": ITEM, "prev": PREV, "lock": LOCKFULL, "default": D, "collected": COLLECTED, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "doc": G, "matrix_rows": len(MROWS), "four": FOUR, "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "grown": GROWN, "gap": GAP, "prev_release": PREV_RELEASE}
    (EVIDENCE / "closing-facts-75.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")

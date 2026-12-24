"""Run 104 (AD-54b, item AD-54): close AD-54 at L3 in lab by verification, a records-only run (the code stays at 6dac3ab).
The 15-field sheet grows in ledger section 8 (fields 5, 6, 10, 11, 14, 15; growth of field 10 <= 700 and of field 11 <= 500
characters), then moves to archive part E with a closing paragraph, «Kết quả» and «Thách thức dành cho người phản biện». The
section 7 row turns DONE, the risk row of section 11 says closed, the dashboard rows, the counters, the schedule, the pointers
of «Kiểm thử» and «Sàn test», «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint are updated; the
archive gains the journal row, one decision and two measurements; one lesson is added.
The default suite is NOT rerun: the code did not change since the item commit, whose clean-tree suite of run 103 is the floor.
Usage: r104.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, ITEM, OTHER = "AD-54b", "2b99a1a", "6dac3ab", "AD-54", "AD-60"
EVIDENCE = W / "evidence" / "AD-54"
AGENT_DIR = Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_d59634d2-5ab8-4ad9-b1e4-ba0ad1cd0a8c")
c = Closing(repo, W, DRY, "r104")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
TESTFILE = "tests/test_review_lifecycle.py"
REDTEST = TESTFILE + "::test_history_keeps_the_order_of_events_that_share_one_clock_tick"


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value == 101:
        return "một trăm lẻ một"  # the ledger's own wording («một trăm lẻ một» for 101, «một trăm hai» for 102)
    if 100 <= value < 110:
        return "một trăm" + ("" if value == 100 else " " + units[value - 100])
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def comma(value):
    return value.replace(".", ",")


# --- facts: Git, the lock, the model, the automation, the fingerprint, the tests of this run and of run 103 --------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {})
CODE_SAME = c.fact(code_same=len(git(repo, "diff", "--stat", CODE, PREV, "--", "app", "tests", "migrations").strip()))["code_same"]
assert CODE_SAME == 0, CODE_SAME
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y") and datetime.fromtimestamp((W / "logs" / f"{PREFIX}-automation.log").stat().st_mtime).strftime("%Y-%m-%d") == LOCKDAY, DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-54a-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 60, GAP
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))
assert FPN["fingerprint_count"] == 214 and FPN["fingerprints"] == ["259476d9cfb0"], FPN
FP, FPCOUNT = FPN["fingerprints"][0], FPN["fingerprint_count"]
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check.out")
A = c.pytest_log("AD-54a-default.log", tree=CODE)["pytest"]
assert A["exit"] == 0 and "failed" not in A["line"], A
FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
assert FLOOR == [1234, 759, 475, 43], FLOOR
SQL = c.pytest_log(f"{PREFIX}-sqlite-1.log", tree=PREV)["pytest"]
LAB = c.pytest_log(f"{PREFIX}-lab-1.log", tree=PREV)["pytest"]
assert SQL["exit"] == 0 and LAB["exit"] == 0 and "failed" not in SQL["line"] and "failed" not in LAB["line"], (SQL["line"], LAB["line"])
SECS = c.fact(sql_s=comma(SQL["seconds"]), lab_s=comma(LAB["seconds"]))
CROSS = re.search(r"RESULT: CROSSCHECK (\d+)/(\d+)", (EVIDENCE / "crosscheck-104.txt").read_text(encoding="utf-8"))
assert CROSS and CROSS.group(1) == CROSS.group(2), CROSS and CROSS.group(0)
CROSS_OK, CROSS_TOTAL = c.fact(cross_ok=int(CROSS.group(1)), cross_total=int(CROSS.group(2)))["cross_ok"], int(CROSS.group(2))
WRAPPED = (W / "tmp" / "r104-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT_PATH = W / "tmp" / "r104-ledger-read.txt"
if REPORT_PATH.exists():
    REPORT = REPORT_PATH.read_text(encoding="utf-8")
    assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}"), (REPORT[:80], len(WRAPPED))
    meta = json.loads((AGENT_DIR / "metadata.json").read_text(encoding="utf-8"))
    assert (W / "tmp" / "r104-ledger-w.txt").stat().st_mtime < datetime.now().timestamp() - 60, "the wrapped ledger must be the one the agent read"
else:
    # a dry run before the agent has reported: the agent numbers are placeholders here and may never reach the real write
    assert DRY and "--agent-pending" in sys.argv[3:], "the report of the read-only agent is missing"
    meta = {"totalTokens": 0, "totalToolUseCount": 0, "totalDurationMs": 0}
AGENT = c.fact(agent_tokens=meta["totalTokens"], agent_tool_uses=meta["totalToolUseCount"], agent_seconds=round(meta["totalDurationMs"] / 1000))
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [103, 101, 2, 27, 4, 4], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
assert "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
# A scheduled activation that finds this run's lock is folded into the counter of runs without a lock.
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-54$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 34, 2, 3), (len(items), tally)
IA = c.fact(done_after=DONE + 1, open_after=tally["OPEN"], in_progress_after=tally["IN_PROGRESS"] - 1)
DONE_AFTER = IA["done_after"]
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_run=int(sched.group(5)), next_r32=131, since8=values[4], since32=values[5],
           counters=values, lines=len(WRAPPED), agent=AGENT, fields=15, step_ms="15,6")
T = c.fact(ordinal="thứ mười sáu")
# --- section 8: six fields of the AD-54 sheet grow, then the sheet moves to archive part E ------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)] and len(BEFORE_LEN) == N["fields"]
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
trust_text(*FIELDS.values())
c.brief(HEADING, "5. Current baseline commit", f"Lúc đóng (lượt {AT} ngày {DAY}): mã của hạng mục vẫn ở `{CODE}`; `{PREV}` chỉ ghi sổ.")
c.brief(HEADING, "6. Scope", f"Tiến độ lượt {AT} ngày {DAY}: rà trường 10 bằng lệnh ({CROSS_OK}/{CROSS_TOTAL} kiểm đạt), chạy lại tệp phép thử trên SQLite và PostgreSQL lab, đóng hạng mục ở mức L3.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Đối chiếu lúc đóng lượt {AT} ngày {DAY}: {CROSS_OK}/{CROSS_TOTAL} kiểm đối chiếu với mã, tệp phép thử và log đạt (phép thử hồi quy, ba dấu khác nhau, `next_entry_stamp`, khóa tư vấn, đột biến bị bắt, "
        f"bộ mặc định của lượt {N['prev']} 0 lỗi, mã không đổi kể từ `{CODE}`); chạy lại tệp: SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua; PostgreSQL lab {LAB['passed']} đạt. Đóng ở mức L3 trong lab.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN} (chỉ ghi sổ; mã không đổi kể từ `{CODE}` nên không chạy lại bộ mặc định: sàn giữ {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, đo ở lượt {N['prev']}): "
        f"SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua ({SECS['sql_s']} s); PostgreSQL lab {LAB['passed']} đạt ({SECS['lab_s']} s); fingerprint `{FP}` không đổi.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-54b-sqlite-1.log`, `AD-54b-lab-1.log`, `AD-54b-fp-check.out`, `AD-54b-crosscheck.log`; `$W/evidence/AD-54/closing-facts-104.json`, `crosscheck-104.txt`, `summary-lines-104.txt`; công cụ `$W/tmp/r104_crosscheck.py`, `r104.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: `{ITEM}` đóng ở mức L3 trong lab (phiếu, kết quả và thách thức phản biện ở lưu trữ phần E); lượt {N['next_run']} lấy khóa bằng mã `{OTHER}` và dựng giao diện phần bốn của trang `#/influence`.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
sheet = list(c.rows[start:end])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[6] == "| Trường | Nội dung |" and sheet[22].startswith("| 15. Stop, rollback, handoff |"), (len(sheet), sheet[6], sheet[-1][:40])
assert c.rows[start - 1] == "" and c.rows[end - 1] == "" and c.rows[end].startswith("## 9. Milestone hiện tại và tiêu chí")
trust_text(*sheet)
del c.rows[start:end]
OPENED = c.fact(opened=git(repo, "log", "--format=%h", "-S", HEADING, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1])["opened"]
assert OPENED == PREV, (OPENED, PREV)
CLOSING = (
    f"Đóng ở lượt định kỳ {AT} ngày {DAY}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử hồi quy tất định và cả tệp phép thử trên SQLite và PostgreSQL lab, đột biến trong bộ nhớ bị bắt, "
    f"bộ mặc định của lượt {N['prev']} trên cây sạch 0 lỗi); không phải đánh giá bảo mật độc lập và không phải nghiệm thu nghiệp vụ L4. "
    f"Phiếu mở ở commit `{OPENED}`, sau commit mã `{CODE}` của cùng lượt (sai trình tự «phiếu trước mã», ghi ở dòng mở phiếu); phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (
    f"**Kết quả.** Đóng ở mức L3 trong lab: rủi ro ghi ở mục 11 từ lượt 01:19 ngày 12/12/2026 được sửa gốc ở lượt {N['prev']} (`{CODE}`) và hạng mục đóng ở lượt {RUN} bằng kiểm chứng, không đổi mã. "
    "(1) Sự kiện mới của một bản duyệt nhận dấu thời gian sau sự kiện mới nhất của bản đó (`append()` ghi `created_at` bằng `next_entry_stamp()`; trên PostgreSQL sau khóa tư vấn theo bản duyệt); không thêm cột, không migration; "
    "dữ liệu cũ có dấu trùng giữ thứ tự cũ. "
    f"(2) Phép thử hồi quy `{REDTEST}` (đồng hồ đứng yên, `id` giảm dần) đỏ trên mã cũ, xanh trên SQLite và PostgreSQL lab; một đột biến trong bộ nhớ (trả về giờ đồng hồ) bị phép thử bắt. "
    f"(3) Bộ mặc định sau khi sửa, lượt {N['prev']} trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, 0 lỗi, là sàn; phép thử từng đỏ ở lượt {N['prev'] - 1} đạt trong lần đó. "
    f"(4) Lượt đóng: đối chiếu trường 10 bằng lệnh: {CROSS_OK}/{CROSS_TOTAL} kiểm đạt; chạy lại `{TESTFILE}` trên cây sạch `{PREV}`: SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua; PostgreSQL lab {LAB['passed']} đạt; "
    f"fingerprint `{FP}` ({FPCOUNT} khóa) không đổi; mã không đổi kể từ `{CODE}` nên bộ mặc định không chạy lại. "
    "(5) Ngoài phạm vi, chưa có hạng mục riêng: thứ tự của danh sách bản duyệt (`client_reviews`, cũng theo `created_at` rồi `id`).")
CHALLENGE = (
    "**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết mã, phép thử và ghi sổ; chưa có người phản biện độc lập; «L3 trong lab» chỉ chứng minh tích hợp trong lab, không phải nghiệm thu nghiệp vụ L4 và không phải đánh giá bảo mật độc lập. "
    "(2) Nhánh khóa tư vấn chỉ trên PostgreSQL không có đột biến riêng và chưa có phép thử hai người ghi đồng thời vào một bản duyệt: chỗ ấy dựa trên ngữ nghĩa khóa giao dịch, không phải một phép đo. "
    "(3) Dấu thời gian trôi về sau vài micrô giây mỗi sự kiện so với đồng hồ máy; dữ liệu cũ có dấu trùng giữ thứ tự cũ vì không viết lại. "
    "(4) Phép thử hồi quy ghim một ca: hai bình luận rồi một quyết định trong cùng một bước đồng hồ; tải cao và bước đồng hồ khác chưa đo, và hai lần chạy bộ mặc định sạch không phải bằng chứng thống kê. "
    "(5) Phiếu của hạng mục viết sau commit mã (lượt 103): sai trình tự, nên trường 10 mang dấu viết theo kết quả hơn là đặt trước. "
    f"(6) Sổ của lượt {RUN} do một tác tử chỉ đọc đọc thay phiên chính; con số đo trong «Kết quả» tra từ log và Git ở `$W/evidence/AD-54/`, không từ trí nhớ.")
f_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f_idx - 1] == "" and c.arows[f_idx - 2].startswith("**Thách thức dành cho người phản biện.**"), c.arows[f_idx - 2][:60]
assert not any(line.startswith(f"### {ITEM} ") for line in c.arows)
e_idx = next(n for n, line in enumerate(c.arows) if line.startswith("## E. Phiếu của hạng mục đã đóng"))
assert e_idx < f_idx and any(line.startswith("### AD-57 ") for n, line in enumerate(c.arows) if e_idx < n < f_idx)
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f_idx - 1:f_idx - 1] = BLOCK
c.fact(block=len(BLOCK))
# --- archive: journal, one decision, two measurements ------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Đóng {ITEM} ở mức L3 trong lab bằng kiểm chứng; chỉ ghi sổ, mã không đổi kể từ `{CODE}`: đối chiếu trường 10 bằng lệnh ({CROSS_OK}/{CROSS_TOTAL} kiểm đạt); "
    f"chạy lại `{TESTFILE}` trên cây sạch `{PREV}`: SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua ({SECS['sql_s']} s); PostgreSQL lab {LAB['passed']} đạt ({SECS['lab_s']} s); "
    f"bộ mặc định không chạy lại (sàn {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, đo ở lượt {N['prev']}); phiếu, «Kết quả» và «Thách thức dành cho người phản biện» chuyển sang lưu trữ phần E; dòng mục 7 sang DONE; "
    f"dòng rủi ro ở mục 11 ghi đã đóng. Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt {T['ordinal']} liên tiếp, "
    f"trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). "
    f"| commit sổ của lượt này (không có commit mã) | SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua; PostgreSQL lab {LAB['passed']} đạt; `$W/logs/AD-54b-*` (không kể tệp chứa token); `$W/evidence/AD-54/crosscheck-104.txt` "
    f"| Lượt {N['next_run']}: giao diện phần bốn (việc của sự kiện) của trang `#/influence` |")
c.decision(
    f"| {DAY} | Đóng `{ITEM}` ở mức L3 với phạm vi là thứ tự sự kiện trong một bản duyệt; thứ tự của danh sách bản duyệt (`client_reviews`, cũng theo `created_at` rồi `id`) không đưa vào hạng mục này mà ghi ở trường 7 và trường 15 "
    f"| Mã không đổi từ `{CODE}`: phép thử hồi quy tất định đỏ trên mã cũ, xanh trên SQLite và PostgreSQL lab, đột biến bị bắt, bộ mặc định của lượt {N['prev']} trên cây sạch 0 lỗi; chưa có báo cáo nào về hai bản duyệt đổi chỗ "
    "| Mở rộng hạng mục để sửa luôn danh sách bản duyệt (thêm thay đổi mã, fingerprint và một bộ mặc định nữa cho một lỗi chưa gặp); giữ hạng mục mở thêm (không còn việc kiểm chứng nào) "
    "| Hai bản duyệt cùng dấu trong danh sách vẫn có thể đổi chỗ; nhánh khóa tư vấn trên PostgreSQL chưa có phép thử ghi đồng thời "
    "| Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác) |")
c.measure(f"| Đóng {ITEM}: `{TESTFILE}` chạy lại trên cây sạch `{PREV}` (mã không đổi kể từ `{CODE}`) | SQLite: {SQL['passed']} đạt, {SQL['skipped']} bỏ qua ({SECS['sql_s']} s); PostgreSQL lab (`AMC_TEST_PG=1`): {LAB['passed']} đạt ({SECS['lab_s']} s); "
          f"đối chiếu trường 10 bằng lệnh: {CROSS_OK}/{CROSS_TOTAL} kiểm đạt (`$W/evidence/AD-54/crosscheck-104.txt`) |")
c.measure(f"| Bộ mặc định của lượt {N['prev']} trên SQLite, cây sạch `{CODE}`, là sàn khi đóng {ITEM} ở lượt {RUN} (không chạy lại: mã không đổi giữa `{CODE}` và `{PREV}`) | {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, 0 lỗi ({comma(A['seconds'])} s), đọc lại từ `$W/logs/AD-54a-default.log` |")
# --- section 7 and section 11 --------------------------------------------------------------------------------------------------------------
R54 = c.rows[c._line(f"| {ITEM} |")]
TAIL54 = "; phiếu ở mục 8; còn đóng hạng mục ở mức L3 | IN_PROGRESS |"
assert R54.endswith(TAIL54), R54[-200:]
c.swap(f"| {ITEM} |", TAIL54, f"; đóng ở mức L3 trong lab ở lượt {RUN} (đối chiếu trường 10 bằng lệnh, chạy lại tệp phép thử trên SQLite và PostgreSQL lab), phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
RISK = "| Trên máy có đồng hồ thô (15,6 ms một bước"
c.swap(RISK, "Đã xử lý ở lượt 103 (`6dac3ab`):", f"Đã xử lý ở lượt {N['prev']} (`{CODE}`), hạng mục đóng ở mức L3 trong lab ở lượt {RUN}:")
# --- section 0: dashboard, counters, schedule, pointers, previous run, current work, next work, checkpoint --------------------------------
DASH = "| Hạng mục của vòng tự động |"
DOLD = "DONE 23, OPEN 34, IN_PROGRESS 2 (AD-54, AD-60), BLOCKED 3"
assert c.rows[c._line(DASH)].count(DOLD) == 1
c.swap(DASH, DOLD, f"DONE {DONE_AFTER}, OPEN {IA['open_after']}, IN_PROGRESS {IA['in_progress_after']} (AD-60), BLOCKED 3")
c.items(len(items), DONE_AFTER)
c.fact(tally=dict(tally))
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt \d+ và lượt 103 \(lượt 103 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 102 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười lăm liên tiếp", lich)
assert ACTIVE, lich[-900:]
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt {T['ordinal']} liên tiếp"),
        ("Một trăm ba lượt định kỳ có khóa tính đến lượt này; trong đó một trăm lẻ một lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "một trăm bốn" and words(values[1] + 1) == "một trăm hai" and words(101) == "một trăm lẻ một" and words(103) == "một trăm ba"
KT = "| Kiểm thử |"
c.swap(KT, "trường 11 của phiếu AD-54 và AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E",
       "trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-54, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E")
c.swap("| Sàn test |", "Lý do ghi ở trường 11 của phiếu AD-54 ở mục 8.", "Lý do ghi ở trường 11 của phiếu AD-54, nay ở lưu trữ phần E.")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (DONE), không gọi mô hình. Đóng hạng mục ở mức L3 trong lab bằng kiểm chứng, chỉ ghi sổ: đối chiếu trường 10 của phiếu bằng lệnh ({CROSS_OK}/{CROSS_TOTAL} kiểm đạt); "
    f"chạy lại `{TESTFILE}` trên cây sạch `{PREV}` (mã không đổi kể từ `{CODE}`): SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua; PostgreSQL lab {LAB['passed']} đạt; bộ mặc định không chạy lại vì mã không đổi, "
    f"sàn giữ {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest (đo ở lượt {N['prev']}); fingerprint runtime `{FP}` không đổi ({FPCOUNT} trong tệp khóa). "
    f"Phiếu của {ITEM}, «Kết quả» và «Thách thức dành cho người phản biện» chuyển sang lưu trữ phần E; dòng mục 7 sang DONE; dòng rủi ro ở mục 11 ghi đã đóng. "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt {T['ordinal']} liên tiếp. |"))
NEXT_OLD = (f"Việc kế: lượt {RUN} lấy khóa bằng mã `{ITEM}` và đóng hạng mục (chạy lại phép thử hồi quy trên SQLite và PostgreSQL lab, rà từng tiêu chí ở trường 10, viết «Thách thức dành cho người phản biện», "
            f"chuyển phiếu sang lưu trữ phần E), rồi lượt {N['next_run']}")
NEXT_NEW = f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{OTHER}` và dựng giao diện phần bốn"
HD = "| Hạng mục đang làm |"
HD_OLD = (f"`{ITEM}` (thứ tự lịch sử duyệt khi đồng hồ thô) cũng đang làm (IN_PROGRESS): mã ở `{CODE}`, phiếu 15 trường ở mục 8, còn đóng ở mức L3. " + NEXT_OLD)
assert c.rows[c._line(HD)].count(HD_OLD) == 1, c.rows[c._line(HD)][-700:]
c.swap(HD, HD_OLD, f"`{ITEM}` (thứ tự lịch sử duyệt khi đồng hồ thô) đóng ở mức L3 trong lab ở lượt {RUN} (mã ở `{CODE}`, phiếu và thách thức phản biện ở lưu trữ phần E). " + NEXT_NEW)
assert c.rows[c._line("| Việc kế |")].count(NEXT_OLD) == 1
c.swap("| Việc kế |", NEXT_OLD, NEXT_NEW)
# Two stale wordings the full read of this run found (report of the read-only agent, list of stale rows): field 15 of the AD-60 sheet
# still plans the page of part four for run 104 (moved to run 105 by the checkpoint of run 103), and «Hạng mục đang làm» gives one
# hour for three page parts. The hours of the parts are read from field 10 of the AD-60 sheet, not typed.
HAND_OLD = f"rồi lượt {RUN} lấy khóa bằng mã `{OTHER}` và dựng giao diện phần bốn"
hand_rows = [i for i, r in enumerate(c.rows) if HAND_OLD in r]
assert len(hand_rows) == 1 and c.rows[hand_rows[0]].startswith("| 15. Stop, rollback, handoff |"), hand_rows
c.rows[hand_rows[0]] = c.rows[hand_rows[0]].replace(HAND_OLD, f"rồi lượt {N['next_run']} lấy khóa bằng mã `{OTHER}` và dựng giao diện phần bốn")
trust_text(c.rows[hand_rows[0]])
f10 = [r for r in c.rows if r.startswith("| 10. Acceptance criteria |") and "Tiến độ lượt" in r and "`68762f4`" in r]
assert len(f10) == 1
PARTS = {code: re.search(rf"Tiến độ lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{{4}}) \(`{code}`\)", f10[0]) for code in ("152d649", "1843293", "68762f4")}
assert all(PARTS.values()), {k: v and v.groups() for k, v in PARTS.items()}
c.fact(part_hours=[[m.group(1), m.group(2)] for m in PARTS.values()])
POLD = "giao diện phần một (ứng viên) ở `152d649`, phần hai (bản thảo) ở `1843293`, phần ba (hồ sơ thỏa thuận) ở `68762f4` từ lượt 02:43 ngày 15/12/2026"
assert c.rows[c._line(HD)].count(POLD) == 1, "the sentence of the three page parts was not found as expected"
c.swap(HD, POLD, "giao diện phần một (ứng viên) ở `152d649` từ lượt {0} ngày {1}, phần hai (bản thảo) ở `1843293` từ lượt {2} ngày {3}, phần ba (hồ sơ thỏa thuận) ở `68762f4` từ lượt {4} ngày {5}".format(
    *[part for code in ("152d649", "1843293", "68762f4") for part in PARTS[code].groups()]))
KE = "| Kế tiếp |"
KE_OLD = "(sai trình tự, đã ghi) |"
assert c.rows[c._line(KE)].count(KE_OLD) == 1 and c.rows[c._line(KE)].endswith(KE_OLD)
c.swap(KE, KE_OLD, f"(sai trình tự, đã ghi); Lượt {RUN} ({AT}): đóng {ITEM} ở mức L3 trong lab bằng kiểm chứng (đối chiếu trường 10 bằng lệnh {CROSS_OK}/{CROSS_TOTAL} đạt; SQLite {SQL['passed']} đạt, {SQL['skipped']} bỏ qua; lab {LAB['passed']} đạt; bộ mặc định không chạy lại vì mã không đổi) |")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
PRIO = re.search(r"Việc ưu tiên: lượt 104 lấy khóa bằng mã `AD-54` \(.*?ghi rõ điều đó\. Rồi lượt 105 lấy khóa bằng mã `AD-60` \(", cp)
assert PRIO and "chạy lại `tests/test_review_lifecycle.py`" in PRIO.group(0) and "«Thách thức dành cho người phản biện»" in PRIO.group(0), PRIO and PRIO.group(0)[-200:]
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{OTHER}` ("),
        ("Bắt đầu bằng: phiếu `AD-54` ở mục 8 (rồi `AD-60` ở mục 8), quyết định thiết kế ở lưu trữ phần B, mã ở `app/delivery.py`, ", "Bắt đầu bằng: phiếu `AD-60` ở mục 8, quyết định thiết kế ở lưu trữ phần B, "),
        ("tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 104", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}"),
        ("`active` ở đầu lượt 102 và lượt 103 (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        ("`$W/tmp/r91.py` cho lượt đóng hạng mục chỉ bằng tài liệu (tên lấy bằng script từ mã, đối chiếu trường 10 bằng lệnh, chạy lại nhánh lab và hành trình, không chạy lại bộ mặc định khi mã không đổi)",
         "`$W/tmp/r91.py` cho lượt đóng hạng mục chỉ bằng tài liệu (tên lấy bằng script từ mã, đối chiếu trường 10 bằng lệnh, chạy lại nhánh lab và hành trình, không chạy lại bộ mặc định khi mã không đổi) "
         "và `$W/tmp/r104.py` cho lượt đóng hạng mục bằng kiểm chứng không có tài liệu module (chạy lại tệp phép thử trên SQLite và PostgreSQL lab, phiếu sang lưu trữ phần E)")):
    assert cp.count(old) == 1, old[:60]
    c.swap(CP, old, new)
c.lesson("Đóng một hạng mục bằng kiểm chứng: đối chiếu trường 10 bằng lệnh, không bằng trí nhớ; chạy lại đúng tệp phép thử trên SQLite và trên PostgreSQL lab ở cây đã commit; mã không đổi thì không chạy lại bộ mặc định và ghi rõ điều đó. "
         "Cùng một tệp thu thập 17 biến thể ở cả hai nhánh vì ba hàm chỉ có nhánh postgres (không có lab thì ba biến thể đó bị bỏ qua): số bằng nhau ở hai nhánh không nghĩa là phép thử nào bị mất. Lượt 104.")
FACTS = {"run": RUN, "head": H, "code": CODE, "calls": CALLS, "app": APPF, "lock": LOCKFULL.group(0), "gap": GAP, "floor": FLOOR, "sqlite": SQL, "lab": LAB, "cross": [CROSS_OK, CROSS_TOTAL],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done_after": DONE_AFTER, "tally": dict(tally)}, "agent": AGENT,
         "grown": GROWN, "opened": OPENED, "block": len(BLOCK)}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-104.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())

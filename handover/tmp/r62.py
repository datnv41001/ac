"""Run 62: record the full PostgreSQL run of AD-55 and close the item. The sheet was opened and committed before the run (r62_brief.py);
the suite log is turned into facts by r62_parse.py (evidence/AD-55/full-run.json); every failure that is not one of the three known
tests of AD-44 must have a line in $W/tmp/r62_triage.json (cause, severity, a section 11 row, and an item when one is needed).
This script writes the measurement into ledger section 0, section 11 and section 12, marks AD-55 DONE, moves its sheet to archive
part E, adds the journal row and the measurement row of the archive. Nothing under app/, migrations/ or catalog/ is changed.
Usage: r62.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-55 · Chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3"
HEAD_CODE, PREFIX = "d70af2d", "AD-55a"
c = Closing(repo, W, DRY, "r62")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])
TEST = "--test" in sys.argv[3:]  # anchors are tried on the facts of the 15:53 run, read from a scratch folder; nothing is written
EVIDENCE = W / "tmp" / "r62-test-evidence" if TEST else W / "evidence" / "AD-55"


def words(value):
    """A count in words, lower case (12 → «mười hai», 62 → «sáu mươi hai»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def secs(value):
    return f"{value:.2f}".replace(".", ",")


def trust_text(*lines):
    for line in lines:
        c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(line))


def trust(prefix):
    """Numbers of a row that is about to be edited in place may stay."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


# --- facts ----------------------------------------------------------------------------------------------------------------------------------
H = c.head()
assert H["head"] == HEAD_CODE and H["backup"] == "8de27a6", H
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"] == {"before": 0, "after": 0, "used": 0}, CALLS
APP = c.automation(f"{PREFIX}-automation-check.log")
LOCK = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
RUN = json.loads((EVIDENCE / "full-run.json").read_text(encoding="utf-8"))
assert RUN["tree"] == HEAD_CODE and RUN["uncommitted"] == 0 and RUN["exit"] in (0, 1), (RUN["tree"], RUN["uncommitted"], RUN["exit"])
KNOWN = [line[len("FAILED "):].split(" - ")[0].strip() for line in (W / "logs" / "M1b-ad44-red.log").read_text(encoding="utf-8", errors="replace").split("\n") if line.startswith("FAILED ")]
assert len(KNOWN) == len(set(KNOWN)) == 3, KNOWN
failed = list(RUN["failed"])
NEW = [test for test in failed if test not in KNOWN]
GONE = [test for test in KNOWN if test not in failed]
STILL = [test for test in KNOWN if test in failed]
TRIAGE = json.loads((W / "tmp" / "r62_triage.json").read_text(encoding="utf-8"))
assert sorted(entry["test"] for entry in TRIAGE) == sorted(NEW), (sorted(entry["test"] for entry in TRIAGE), sorted(NEW))
CNT = dict(RUN["counts"])
R = c.fact(passed=CNT.get("passed", 0), failed=CNT.get("failed", 0), skipped=CNT.get("skipped", 0), xfail=CNT.get("xfailed", 0), errors=CNT.get("errors", 0) + CNT.get("error", 0),
           subtests=CNT.get("subtests", 0), seconds=RUN["seconds"], wall=RUN["wall_seconds"], exit=RUN["exit"], at_start=RUN["started"][:5], at_end=RUN["ended"][:5], tree=RUN["tree"],
           known=len(KNOWN), still=len(STILL), gone=len(GONE), new=len(NEW), summary=RUN["summary"], zero=0, run=62, next_run=63, review8_run=66, review32_run=65,
           review_no=7, next_review_no=8, rank=4, floor_skipped=0, slow_seconds=[entry["seconds"] for entry in RUN["slow"][:5]], slow_names=[entry["test"] for entry in RUN["slow"][:5]],
           names=("SAA-09", "AD-55a", "AMC_TEST_PG=1"))
assert R["failed"] + R["errors"] == len(failed) == R["still"] + R["new"], (R["failed"], R["errors"], len(failed), R["still"], R["new"])
S, E = RUN["started"][:5], RUN["ended"][:5]
test_row = c.rows[c._line("| Kiểm thử |")]
pg = re.search(r"\(lượt (\d\d:\d\d), cây mã `([0-9a-f]{7,40})`\): (\d+) đạt, (\d+) lỗi thuộc AD-44, (\d+) bỏ qua;", test_row)
assert pg, test_row[:400]
OLD = c.fact(old_at=pg.group(1), old_tree=pg.group(2), old_passed=int(pg.group(3)), old_old_failed=int(pg.group(4)), old_skipped=int(pg.group(5)), old_day="11/12/2026")
DP, DF, DS = R["passed"] - OLD["old_passed"], R["failed"] - OLD["old_old_failed"], R["skipped"] - OLD["old_skipped"]
c.fact(deltas=[abs(DP), abs(DF), abs(DS)])
probe1 = (W / "logs" / "AD-55a-skip-probe.log").read_text(encoding="utf-8", errors="replace")
probe2 = (W / "logs" / "AD-55a-skip-probe2.log").read_text(encoding="utf-8", errors="replace")
p1, p2 = re.search(r"(\d+) passed, (\d+) skipped in ([\d.]+)s", probe1), re.search(r"(\d+) passed, (\d+) skipped in ([\d.]+)s", probe2)
assert p1 and p2 and "pytest exit=0" in probe1 and "pytest exit=0" in probe2, (bool(p1), bool(p2))
named = [line.split(" ")[0] for line in probe2.split("\n") if " SKIPPED" in line]
assert len(named) == 1 and named[0].endswith("[postgres]") and named[0].startswith("tests/test_evidence_statement_scope.py::"), named
P = c.fact(p1_passed=int(p1.group(1)), p1_skipped=int(p1.group(2)), p1_seconds=float(p1.group(3)), p2_passed=int(p2.group(1)), p2_skipped=int(p2.group(2)), p2_seconds=float(p2.group(3)),
           probe_skip_id=named[0], rest=R["skipped"] - len(named), one=1)
assert P["rest"] >= 0 and P["p1_skipped"] == P["p2_skipped"] == 1, P
skip_text = (f"Bỏ qua: {R['skipped']} phép thử; {words(P['one'])} đã gọi tên nhờ chạy riêng tệp có điều kiện bỏ qua với `-rs` (`{P['probe_skip_id']}`: phòng thí nghiệm cổng nội dung chỉ có ở SQLite), "
             f"{words(P['rest'])} chưa gọi tên được vì lần chạy đầy đủ dùng `-q` không có `-rs` và không có junit XML")
floor = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[c._line("| Sàn test |")])
assert floor, c.rows[c._line("| Sàn test |")][:200]
FLOOR = c.fact(floor_code=floor.group(3), floor_collected=int(floor.group(4)), floor_passed=int(floor.group(5)), floor_skipped=int(floor.group(6)), floor_subtests=int(floor.group(7)))
items = [r for r in c.rows if re.match(r"\| AD-\d\d \| ", r)]
DONE = sum(r.rstrip().endswith("| DONE |") for r in items)
assert (len(items), DONE) == (57, 14), (len(items), DONE)
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [61, 61, 0, 12, 3, 28], values
assert (words(R["run"]), words(values[3])) == ("sáu mươi hai", "mười hai"), (words(R["run"]), words(values[3]))
c.tally_folded()
NEW_ITEMS = [entry["item"] for entry in TRIAGE if entry.get("item")]
N = c.fact(items=57 + len(NEW_ITEMS), items_done=15, items_open=39 + len(NEW_ITEMS), items_blocked=3, items_active=0)

known_text = (f"{R['still']} phép thử đã biết của AD-44" if R["still"] == R["known"] else f"{R['still']} phép thử đã biết của AD-44, còn {R['gone']} trong ba phép thử đó giờ đạt") + \
             ", do mã của revision lịch sử không khởi động ở cổng lược đồ 27"
new_text = f"{R['new']} lỗi mới" + ("" if not NEW else ": " + "; ".join(f"`{entry['test']}` ({entry['level']}; {entry['where']})" for entry in TRIAGE))


def signed(value):
    return ("+" if value > 0 else "") + str(value)


# --- section 8: the sheet leaves for the archive ----------------------------------------------------------------------------------------------
h, e = c._line(BRIEF), c._line("## 9. Milestone hiện tại và tiêu chí")
sheet = list(c.rows[h:e])
assert len(sheet) == 24 and sheet[2].startswith("Phiếu mở lúc") and sheet[8].startswith("| 1. Task ID") and sheet[22].startswith("| 15. Stop") and sheet[23] == "", [line[:30] for line in sheet[:4]]
trust_text(*sheet)
del c.rows[h:e]
assert c.rows[h - 1] == "" and c.rows[h].startswith("## 9.") and c.rows[h - 2].startswith("| 15. Stop"), (c.rows[h - 2][:30], c.rows[h][:30])

# --- section 7: AD-55 DONE, items for new failures -------------------------------------------------------------------------------------------
trust("| AD-55 |")
c.swap("| AD-55 |", "trước các phép thử lab của AD-05 | OPEN |", f"trước các phép thử lab của AD-05; đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}: bộ đầy đủ chạy một lần trên cây `{R['tree']}`, {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {new_text}), {R['skipped']} bỏ qua; số đo ở dòng «Bộ đầy đủ có PostgreSQL»; chi tiết và thách thức phản biện ở lưu trữ phần E | DONE |")
last = "| AD-56 |"
for n, entry in enumerate(NEW_ITEMS):
    row = f"| {57 + n:02d} | {R['rank']} · {entry['title']} | {entry['signal']} Mở ở lượt {R['run']} khi chạy lại bộ PostgreSQL đầy đủ (AD-55) | OPEN |"
    assert row.count(" | ") == 3 and row.endswith("| OPEN |"), row[:40]
    c.after(last, [row])
    last = f"| AD-{57 + n:02d} |"
c.items(N["items"], N["items_done"])
tally = dict(__import__("collections").Counter(r.rstrip().rsplit("|", 2)[-2].strip() for r in c.rows if re.match(r"\| AD-\d\d \| ", r)))
assert (sum(tally.values()), tally["DONE"], tally["OPEN"], tally["BLOCKED-OWNER"], tally.get("IN_PROGRESS", 0)) == (N["items"], N["items_done"], N["items_open"], N["items_blocked"], N["items_active"]), tally

# --- sections 0, 11 and 12 -----------------------------------------------------------------------------------------------------------------------
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | Không có hạng mục IN_PROGRESS: AD-55 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (số đo của bộ đầy đủ có PostgreSQL ở dòng cùng tên bên dưới). "
          + (f"Lỗi mới của bộ đầy đủ đã có hạng mục: {', '.join('`AD-%02d`' % (57 + n) for n in range(len(NEW_ITEMS)))}. " if NEW_ITEMS else "")
          + "Lượt kế lấy khóa với mã `AD-06`: module SAA-09 Support/Admin trong sandbox, lập phiếu ở mục 8 trước khi làm. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OLD_NEXT = c.rows[c._line("| Việc kế |")]
KEEP = OLD_NEXT[OLD_NEXT.index("Review quản trị lần thứ"):OLD_NEXT.index("Chờ chủ dự án:")]
assert KEEP.startswith("Review quản trị lần thứ 8") and "Không bao giờ để lệnh `env` đứng một mình" in KEEP, KEEP[:60]
TAIL = OLD_NEXT[OLD_NEXT.index("Chờ chủ dự án:"):]
assert TAIL.endswith(" |") and "thứ tự nâng cấp (AD-45)" in TAIL, TAIL[-60:]
c.replace("| Việc kế |",
          "| Việc kế | Theo thứ tự bảng mục 7: `AD-06` (SAA-09 Support/Admin, sandbox), rồi `AD-07`, `AD-08`, `AD-09` (mỗi module: lập phiếu 15 trường ở mục 8 trước khi làm rồi commit; đọc tín hiệu nghiệm thu của module ở `docs/AMC-WORK-BREAKDOWN.md`, đoạn «Module ở giai đoạn 3» ở mục 9, phần E và phần F của Master Instructions; kiểm kê mã đã có của module trước khi viết; migration có RLS, API, test âm liên tenant và brand, giao diện cho đúng người nhận, tài liệu). "
          "`AD-56` (bộ nhận webhook đầu tiên và phép thử dòng 5) làm cùng module tích hợp có webhook, sau AD-09. Sau khi đổi `app/` hay `migrations/`: chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, chạy lại nhánh PostgreSQL lab của các tệp liên quan; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn (số đo mới nhất ở dòng «Bộ đầy đủ có PostgreSQL»). " + KEEP + TAIL)
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `AD-55` (DONE), không gọi mô hình, không đổi mã. Mở phiếu rồi commit (`{HEAD_CODE}`); chạy bộ mặc định có nhánh PostgreSQL đầy đủ một lần trên cây đã commit, {S} đến {E}: {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {new_text}), {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({secs(RUN['seconds'])} s theo pytest). "
          f"Mã sản phẩm không đổi nên bộ SQLite không chạy lại (sàn: cây `{FLOOR['floor_code']}`, {FLOOR['floor_collected']} thu thập, {FLOOR['floor_passed']} đạt, {FLOOR['floor_skipped']} bỏ qua) |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 13/12/2026 lúc {APP['app']['checked']}). Ứng dụng báo `enabled` {APP['app']['enabled']}, trạng thái `{APP['app']['status']}`. {words(R['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ {R['review_no']}), lần thứ {R['next_review_no']} mở ở lượt {R['review8_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {R['review_no']}; review gần nhất ở đầu lượt 23:07 ngày 12/12/2026")
trust("| Sàn test |")
c.swap("| Sàn test |", "Cùng bộ có nhánh PostgreSQL (`AMC_TEST_PG=1`), lược đồ 27: số đo gần nhất là của lượt 15:53 trên cây mã `00813faf` (944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua); các lượt từ 18:57 đến 19:58 không chạy lại vì mã sản phẩm không đổi.",
       f"Cùng bộ có nhánh PostgreSQL (`AMC_TEST_PG=1`), lược đồ 27: số đo gần nhất ở dòng «Bộ đầy đủ có PostgreSQL» (chạy lại ở lượt {S} ngày {DAY['day']}); trước đó là lượt {OLD['old_at']} ngày {OLD['old_day']} trên cây mã `{OLD['old_tree']}` ({OLD['old_passed']} đạt, {OLD['old_old_failed']} lỗi thuộc AD-44, {OLD['old_skipped']} bỏ qua).")
c.swap("| Sàn test |", "Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46 và sau lượt này, nên số đo của lượt 15:53 chưa phản ánh các thay đổi đó;",
       f"Bộ PostgreSQL đầy đủ đã chạy lại ở lượt {S} ngày {DAY['day']} trên cây `{R['tree']}` (dòng «Bộ đầy đủ có PostgreSQL»), gồm thay đổi ba tệp `app/` của AD-46;")
c.swap("| Sàn test |", "bộ PostgreSQL đầy đủ chưa chạy lại sau thay đổi này.", f"bộ PostgreSQL đầy đủ chạy lại sau thay đổi này ở lượt {S} ngày {DAY['day']}.")
c.after("| Sàn test |", [
    f"| Bộ đầy đủ có PostgreSQL | Mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab; chạy ở lượt {S} đến {E} ngày {DAY['day']} trên cây `{R['tree']}` (sau M3; AD-55): {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua, {R['xfail']} xfail, {R['subtests']} subtest đạt ({secs(RUN['seconds'])} s theo pytest, {R['wall']} s theo đồng hồ; mã thoát {R['exit']}). "
    f"Lỗi: {known_text}; {new_text}. {skip_text}. So với lần trước (lượt {OLD['old_at']} ngày {OLD['old_day']}, cây `{OLD['old_tree']}`: {OLD['old_passed']} đạt, {OLD['old_old_failed']} lỗi, {OLD['old_skipped']} bỏ qua): đạt {signed(DP)}, lỗi {signed(DF)}, bỏ qua {signed(DS)}. "
    "Chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. Bằng chứng `$W/evidence/AD-55/`, log `$W/logs/AD-55a-pg-full.log` |"])
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: `AD-06`, module SAA-09 Support/Admin trong sandbox; khóa lượt kế lấy bằng mã `AD-06`. Lượt kế không mở đầu bằng review (lần thứ {R['next_review_no']} mở ở lượt {R['review8_run']}; lần rà 32 ở lượt {R['review32_run']}). "
          "Bắt đầu bằng: dòng «Việc kế», dòng `AD-06` ở mục 7, đoạn «Module ở giai đoạn 3» ở mục 9, dòng SAA-09 ở `docs/AMC-WORK-BREAKDOWN.md` (trạng thái «Đặc tả»; tín hiệu nghiệm thu «Báo sự cố → owner → SLA → xác nhận điều kiện khôi phục») và ở `docs/PRODUCT_SPEC_V1.md` (help center, ticket, SLA, incident, audit, feature flag, cấu hình model, connector, giá nội bộ), phần E và phần F của Master Instructions; kiểm kê mã đã có cho các việc đó trước khi viết; lập phiếu 15 trường ở mục 8 rồi commit trước khi đổi mã. "
          "Việc dang: không còn; cây sạch sau commit ghi sổ. Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` (mẫu: `$W/tmp/r62.py` cho lượt đo và đóng hạng mục, `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r58.py` cho lượt review); chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ và ngày lấy từ giờ ghi thật; một câu mô tả mỗi lượt, ở bảng lượt của lưu trữ. "
          "Bộ đầy đủ có PostgreSQL: số đo mới nhất ở dòng cùng tên; chỉ chạy lại khi kết thúc giai đoạn, trừ khi đổi `app/` hay `migrations/` (khi đó chạy lại nhánh PostgreSQL lab của các tệp liên quan và `auto_runtime_lock.py check` rồi `append --reason`). "
          "Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.swap("| Bộ test đầy đủ trên PostgreSQL mất khoảng", "| Chấp nhận có ghi chú; chạy lại sau khi chốt M3 (AD-55) |", f"| Chấp nhận có ghi chú; chạy lại sau khi chốt M3 ở lượt {S} ngày {DAY['day']} (AD-55); lần sau khi kết thúc giai đoạn |")
trust("| Từ lược đồ 27, cổng khởi động")
NOT_RERUN = "Bộ test đầy đủ trên PostgreSQL (khoảng 43 phút) và các kiểm tra nâng cấp `tests/check_*` chưa chạy lại với lược đồ 27"
assert c.rows[c._line("| Từ lược đồ 27, cổng khởi động")].count(NOT_RERUN) == 1
c.swap("| Từ lược đồ 27, cổng khởi động", NOT_RERUN,
       f"Bộ test đầy đủ trên PostgreSQL (khoảng 43 phút) đã chạy lại với lược đồ 27, lần gần nhất ở lượt {S} ngày {DAY['day']} (dòng «Bộ đầy đủ có PostgreSQL»); các kiểm tra nâng cấp `tests/check_*` chưa chạy lại với lược đồ 27")
PREVIOUS = f"Bộ PostgreSQL đầy đủ trên cây có sửa AD-43, đo ở lượt 15:53: 944 đạt, 3 lỗi, 2 bỏ qua, 43 subtest đạt (2556,57 s; 16:00:28 đến 16:43:12); ba phép thử còn lại là AD-44."
assert PREVIOUS in c.rows[c._line("| Từ lược đồ 27, cổng khởi động")]
c.swap("| Từ lược đồ 27, cổng khởi động", PREVIOUS,
       f"Bộ PostgreSQL đầy đủ chạy lại ở lượt {S} đến {E} ngày {DAY['day']} trên cây `{R['tree']}` sau M3: {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({secs(RUN['seconds'])} s); lỗi: {known_text}; {new_text}. Lần trước, cây có sửa AD-43, đo ở lượt 15:53: 944 đạt, 3 lỗi, 2 bỏ qua, 43 subtest đạt (2556,57 s; 16:00:28 đến 16:43:12); ba phép thử còn lại là AD-44.")
trust("| Ba phép thử chạy mã của revision lịch sử không khởi động được")
c.swap("| Ba phép thử chạy mã của revision lịch sử không khởi động được", "| Mở. Lượt 15:53 thử nới cổng lược đồ",
       f"| Mở. Vẫn đỏ ở lần chạy lại lượt {S} ngày {DAY['day']} ({R['still']} phép thử, đo ở AD-55). Lượt 15:53 thử nới cổng lược đồ")
ROWS11 = [entry["row11"].format(AT=AT, DAY=DAY) for entry in TRIAGE if entry.get("row11")]
for row in ROWS11:
    assert row.startswith("| ") and row.endswith(" |") and row.count(" | ") == 4, row[:40]
    trust_text(row)
if ROWS11:
    c.after("| Trên máy có đồng hồ thô", ROWS11)
trust("| Kiểm thử |")
c.swap("| Kiểm thử |", "Cùng bộ có nhánh PostgreSQL, lược đồ 27 (lượt 15:53, cây mã `00813faf`): 944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua; bộ đầy đủ này chưa chạy lại sau khi AD-46 đổi ba tệp `app/`, chỉ phép thử nhắm tới chạy trên lab (`6 passed in 15.39s`).",
       f"Cùng bộ có nhánh PostgreSQL, lược đồ 27: lần gần nhất ở lượt {S} ngày {DAY['day']} trên cây `{R['tree']}` sau M3 ({R['passed']} đạt, {R['failed']} lỗi ({known_text}; {new_text}), {R['skipped']} bỏ qua); lần trước: lượt {OLD['old_at']} ngày {OLD['old_day']}, cây mã `{OLD['old_tree']}` ({OLD['old_passed']} đạt, {OLD['old_old_failed']} lỗi thuộc AD-44, {OLD['old_skipped']} bỏ qua).")
c.swap("| Kiểm thử |", "Cả 337 phép bỏ qua cần PostgreSQL.", f"Cả 337 phép bỏ qua của lần đo lượt {OLD['old_at']} ngày {OLD['old_day']} cần PostgreSQL; phép thử bỏ qua của bộ SQLite hiện nay phân loại ở tệp kiểm kê bên dưới.")
c.swap("| Giai đoạn |", "hiện tại AD-55 rồi bốn module trong sandbox (AD-06 đến AD-09);", f"AD-55 đóng ở lượt {AT} ngày {DAY['day']}; hiện tại bốn module trong sandbox (AD-06 đến AD-09);")
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {N['items']} hạng mục (AD-00 đến AD-{56 + len(NEW_ITEMS):02d}): DONE {N['items_done']}, OPEN {N['items_open']}, IN_PROGRESS {N['items_active']}, BLOCKED {N['items_blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
trust("| Kế tiếp |")
M3CLOSED = re.search(r"Sau M3, chốt lúc (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}): AD-55 \(chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3\), rồi AD-06 đến AD-09 \(bốn module trong sandbox\), rồi AD-56 \(bộ nhận webhook đầu tiên và phép thử dòng 5\);", c.rows[c._line("| Kế tiếp |")])
assert M3CLOSED, c.rows[c._line("| Kế tiếp |")][:300]
M3AT = c.fact(closed_at=M3CLOSED.group(1), closed_day=M3CLOSED.group(2))
c.swap("| Kế tiếp |", M3CLOSED.group(0),
       f"Sau M3, chốt lúc {M3AT['closed_at']} ngày {M3AT['closed_day']}: AD-06 đến AD-09 (bốn module trong sandbox), rồi AD-56 (bộ nhận webhook đầu tiên và phép thử dòng 5); AD-55 đóng ở lượt {AT} ngày {DAY['day']};")
c.swap("| Kế tiếp |", f"Lượt 61 ({M3AT['closed_at']}): đóng M3 và AD-05 ở mức L3 trong lab, thêm AD-55 và AD-56",
       f"Lượt 61 ({M3AT['closed_at']}): đóng M3 và AD-05 ở mức L3 trong lab, thêm AD-55 và AD-56; Lượt {R['run']} ({AT}): chạy lại bộ PostgreSQL đầy đủ trên cây sau M3: {R['passed']} đạt, {R['failed']} lỗi ({known_text}; {new_text}), {R['skipped']} bỏ qua")

# --- archive: the run row, the measurement row, the closed sheet ------------------------------------------------------------------------------
slow = "; ".join(f"`{name}` ({secs(seconds)} s)" for name, seconds in zip(R["slow_names"], R["slow_seconds"]))
c.journal(f"| 2026-12-13, {LOCK} đến {AT} | AD-55 | Chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ một lần trên cây sau M3. Mở phiếu rồi commit (`{HEAD_CODE}`). Kết quả: {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({secs(RUN['seconds'])} s; {S} đến {E}); lỗi: {known_text}; {new_text}. "
          f"So với lần trước ({OLD['old_at']} ngày {OLD['old_day']}, cây `{OLD['old_tree']}`): đạt {signed(DP)}, lỗi {signed(DF)}, bỏ qua {signed(DS)}. Để gọi tên phép thử bỏ qua, chạy riêng `tests/test_auto_tooling.py` và `tests/test_evidence_statement_scope.py` với `-rs` ({P['p1_passed']} đạt, {P['p1_skipped']} bỏ qua, {secs(P['p1_seconds'])} s) rồi tệp thứ hai với `-v -rs` ({P['p2_passed']} đạt, {P['p2_skipped']} bỏ qua, {secs(P['p2_seconds'])} s): `{P['probe_skip_id']}` bỏ qua vì phòng thí nghiệm cổng nội dung chỉ có ở SQLite; {words(P['rest'])} phép thử bỏ qua còn lại chưa gọi tên được. Không đổi mã, không gọi mô hình. | Không có commit mã; `{HEAD_CODE}` (phiếu), phần ghi sổ ở commit của dòng này | "
          f"`{RUN['summary']}`, mã thoát {R['exit']}; bộ SQLite không chạy lại vì không đổi mã (sàn: cây `{FLOOR['floor_code']}`, {FLOOR['floor_passed']} đạt); ruff không chạy vì không đổi mã; bằng chứng `$W/evidence/AD-55/` | AD-06 |")
c.measure(f"| Mặc định có nhánh PostgreSQL (`AMC_TEST_PG=1`) trên lược đồ 27, cơ sở dữ liệu lab; cây sau M3, mã của commit `{R['tree']}` (AD-55) | {R['passed']} đạt, {R['failed']} lỗi, {R['skipped']} bỏ qua, {R['subtests']} subtest đạt ({secs(RUN['seconds'])} s; {S} đến {E}); `{RUN['summary']}`; mã thoát {R['exit']}. Lỗi: {known_text}; {new_text}. "
          f"Năm phép thử chậm nhất: {slow}. Log `$W/logs/AD-55a-pg-full.log` |")
if TRIAGE:
    c.decision(f"| 2026-12-13 | Xếp lỗi mới của bộ PostgreSQL đầy đủ sau M3: mỗi lỗi có dòng ở mục 11 kèm mức độ{', ' + ', '.join('AD-%02d' % (57 + n) for n in range(len(NEW_ITEMS))) + ' cho lỗi cần sửa mã' if NEW_ITEMS else ''} | Tín hiệu xong của AD-55 yêu cầu mọi lỗi không thuộc AD-44 có hạng mục hoặc dòng kèm mức độ; sửa trong cùng lượt sẽ để phép thử chạy mà chưa có nguyên nhân kiểm chứng | Sửa ngay từng lỗi trong lượt này; hoặc chạy lại bộ để lấy xanh | Nguyên nhân ghi theo vết lỗi ngắn của một lần chạy, chưa tái lập riêng | Vòng tự động |")
closing = f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong lab (toàn bộ phép thử của bộ mặc định chạy trên PostgreSQL lab ở lượt này); không phải nghiệm thu nghiệp vụ. Phiếu mở ở commit `{HEAD_CODE}`; phần ghi sổ ở commit của dòng lượt cùng tên."
result = (f"**Kết quả.** Bộ mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab, cây `{R['tree']}`: dòng tổng kết của pytest «{RUN['summary']}»; {S} đến {E} ({R['wall']} s theo đồng hồ), mã thoát {R['exit']}. "
          f"Lỗi: {known_text}; {new_text}. {skip_text}. So với lần trước (lượt {OLD['old_at']} ngày {OLD['old_day']}, cây `{OLD['old_tree']}`): đạt {signed(DP)}, lỗi {signed(DF)}, bỏ qua {signed(DS)}. Trong các phép thử đạt có những phép thử chỉ có nhánh PostgreSQL lab được viết từ M3, lần đầu chạy trong cùng một bộ.")
challenge = (f"**Thách thức dành cho người phản biện.** (1) Chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. (2) Một lần chạy: lỗi không tất định chỉ lộ ra khi chạy lại. (3) Danh sách phép thử lỗi lấy từ phần vết lỗi của log (chạy với `-q --tb=short`, không có junit XML): đủ tên tệp, tên hàm và tham số; lý do từng lỗi đọc từ vết lỗi ngắn. "
            f"(4) Bỏ qua trên PostgreSQL: {R['skipped']} phép thử, {words(P['one'])} đã gọi tên (`{P['probe_skip_id']}`), {words(P['rest'])} chưa gọi tên được vì lần chạy đầy đủ dùng `-q` không có `-rs` và không có junit XML; lần sau thêm `-rs --junitxml`. (5) Toàn bộ do một mô hình, một phiên tự làm và tự kiểm.")
PART_E = [sheet[0], "", closing, "", *sheet[4:23], "", result, "", challenge, ""]
assert PART_E[0].startswith(BRIEF) and PART_E[4].startswith("Ưu tiên bậc") and PART_E[-1] == "" and PART_E[22].startswith("| 15. Stop"), [line[:30] for line in PART_E[:5]]
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
c.arows[f:f] = ([""] if c.arows[f - 1] != "" else []) + PART_E
assert c.arows[next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động")) - 1] == ""

STALE = re.compile(r"AD-55`? (đang làm|tiếp tục)|còn báo cáo|chưa chạy lại")
spots = [f"L{n}: …{line[max(0, m.start() - 80):m.end() + 60]}…" for n, line in enumerate(c.rows, start=1) for m in STALE.finditer(line)]
(W / "tmp" / "r62_stale.txt").write_text(f"{len(spots)} spots\n" + "\n".join(spots) + "\n", encoding="utf-8")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line or "(00:58)" in line for line in fresh), "a dict repr or the time of a scratch run leaked into a new line"
print(json.dumps({"R": R, "OLD": OLD, "floor": FLOOR, "calls": CALLS, "app": APP, "new": NEW, "still": STILL, "gone": GONE, "triage": [entry["test"] for entry in TRIAGE], "deltas": [DP, DF, DS], "stale_spots": len(spots)}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    (EVIDENCE / "closing-facts.json").write_text(json.dumps({"head": HEAD_CODE, "at": AT, "day": DAY["day"], "run": RUN, "old": OLD, "floor": FLOOR, "known": KNOWN, "new": NEW, "still": STILL, "gone": GONE,
                                                   "triage": TRIAGE, "items": [N["items"], N["items_done"]], "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]}, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts.json written")

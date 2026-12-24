"""Run 74: management review 9 at the head of the run, then the first part of AD-19 (the threat model of the four sandbox modules
and the test that reads it; committed on their own before this script runs). The script writes the review into archive part A
above review 8, the journal row, two decisions, one measurement row and two lessons; resets the counter «từ review 8»; records
in the ledger that the application reported the schedule paused while this run was activated and the three gaps of the threat model
that have no item (section 11); the question for the project owner goes to archive part G as proposal G-10 (section 10 of the ledger
is protected as a whole). Nothing under app/, migrations/ or catalog/ is changed.
Usage: r74.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX, ITEM_CODE, PREV = "AD-19b", "e001641", "ac52a63"
BRIEF = "### AD-19 · Threat model cho bốn module mới của giai đoạn 3"
DOC = "docs/AMC-THREAT-MODEL-STAGE3.md"
TEST = "tests/test_threat_model_stage3.py"
CHECKPOINT = "**Checkpoint cho lượt kế"
EVIDENCE = W / "evidence" / "AD-19"
c = Closing(repo, W, DRY, "r74")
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


def minutes(hhmm):
    hour, minute = hhmm.split(":")
    return int(hour) * 60 + int(minute)


def sheet_i(field):
    start = c._line(BRIEF)
    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    found = [i for i in range(start, end) if c.rows[i].startswith(f"| {field} |")]
    assert len(found) == 1, (field, found)
    return found[0]


# --- facts: Git, the lock, the model, the automation, the suites -------------------------------------------------------------------
H = c.head()
assert H["head"] == ITEM_CODE and H["backup"] == PREV, H
c.commits(PREV, {ITEM_CODE: sorted([DOC, TEST])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation-check.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
D = c.pytest_log(f"{PREFIX}-default.log", tree=ITEM_CODE)["pytest"]
assert (D["exit"], D["passed"], D["skipped"], D["subtests"]) == (0, 711, 420, 43), D
COLLECTED = c.fact(collected=D["passed"] + D["skipped"], zero=0)["collected"]
c.values.update({d(D["seconds"])})
RED, PG = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-green-pg.log")
assert RED.startswith("1 failed") and PG.startswith("1 passed"), (RED, PG)
ATTEMPTS = [n for n in (1, 2, 3) if verdict(f"{PREFIX}-green{n}.log").startswith("1 failed")]
GREEN4 = verdict(f"{PREFIX}-green4.log")
assert GREEN4.startswith("1 passed") and len(ATTEMPTS) == 3, (ATTEMPTS, GREEN4)
c.fact(red_attempts=len(ATTEMPTS))
RUFF = c.log(f"{PREFIX}-ruff.log")
assert "All checks passed!" in RUFF and f"tree {ITEM_CODE} uncommitted=0" in RUFF, RUFF[:300]
assert any("ruff check app tests migrations scripts" in p.read_text(encoding="utf-8") for p in (repo / ".github" / "workflows").glob("*.y*ml")), "CI scope"
DOC_TEXT = (repo / DOC).read_text(encoding="utf-8")
DOC_ROWS = [line for line in DOC_TEXT.replace("\r\n", "\n").split("\n") if line.startswith("|")]
G = c.fact(operations=sum(1 for row in DOC_ROWS if re.search(r"`(GET|POST|PUT|PATCH|DELETE) /api/tenants/", row)), gaps=sum(1 for row in DOC_ROWS if row.startswith("| T-")),
           threats=sum(1 for row in DOC_ROWS if row.startswith("| D-")), citations=len(set(re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", DOC_TEXT))),
           codes=["T-01", "T-03", "T-06", "T-07", "T-09"])
assert (G["operations"], G["gaps"], G["threats"]) == (26, 9, 8), G
for quoted in ("chính sách `incident_report` nhận một dòng có `owner_id` do người viết đặt", "trigger `amc_acl.support_incident_transition()` sau đó coi người đó là người phụ trách",
               "có thể tự đặt mình là người phụ trách của sự cố do mình báo rồi nhận việc và đóng sự cố đó; chỉ trong phạm vi của chính họ",
               "Thao tác của người liên hệ của khách (báo sự cố, xác nhận điều kiện, ký, duyệt) không ghi sự kiện audit; vết của họ nằm ở bảng lịch sử của module",
               "Người vận hành không thấy các thao tác đó trong sổ audit chung",
               "đột biến bỏ bộ lọc theo khách của ứng dụng ở module PR & Influence không làm phép thử đỏ vì chính sách dòng giữ",
               "Dữ liệu được giữ bởi cơ sở dữ liệu, nhưng phép thử không tự chứng minh lớp ứng dụng ở nhánh đó"):
    assert quoted in DOC_TEXT, quoted[:50]
CAT = json.loads((EVIDENCE / "catalog.json").read_text(encoding="utf-8"))["counts"]
K = c.fact(tables=CAT["tables"], forced=CAT["tables_rls_forced"], policies=CAT["policies"], triggers=CAT["triggers"])
assert (K["tables"], K["forced"], K["policies"], K["triggers"]) == (14, 13, 33, 15), K
MODULE_CODE = git("log", "-1", "--format=%h", "--", "app/support_desk.py", "app/commercial.py", "app/billing.py", "app/influence.py",
                  "migrations/support_desk", "migrations/commercial", "migrations/billing", "migrations/influence")
assert MODULE_CODE == "73eebe9", MODULE_CODE

# --- facts of the review -------------------------------------------------------------------------------------------------------------
RV = json.loads((EVIDENCE / "review9-facts.json").read_text(encoding="utf-8"))
ROWS = RV["rows_since_review8"]
PROD, FAILED = [r for r in ROWS if not r["failed"]], [r for r in ROWS if r["failed"]]
assert len(ROWS) == 7 and len(PROD) == 6 and len(FAILED) == 1 and FAILED[0]["minutes"] == RV["minutes_longest"], (len(ROWS), len(PROD))
BY_ITEM = dict(Counter(r["item"] for r in ROWS))
assert BY_ITEM == {"AD-07": 1, "AD-08": 2, "AD-09": 3, "AD-19": 1}, BY_ITEM
LONGEST_ITEM = max(PROD, key=lambda r: r["minutes"])["item"]
SHEET10 = {sheet["item"]: sheet["fields"]["10"] for sheet in RV["sheets"]}
assert SHEET10 == {"AD-07": 1634, "AD-08": RV["sheets"][1]["fields"]["10"], "AD-09": RV["sheets"][2]["fields"]["10"]}, SHEET10
assert RV["rec66"] == "77d87e0" and RV["commits_since"] == RV["commit_kinds"]["code"] + RV["commit_kinds"]["docs"], RV["rec66"]
ARCHIVE_TEXT = "\n".join(c.arows)
R8 = next(line for line in c.arows if line.startswith("2. **Thời gian.**"))
PREV_WINDOW = int(re.search(r"Tám lượt giữ khóa (\d+) phút", R8).group(1))
RULE = [int(x) for x in re.search(r"tăng nhiều nhất (\d+) ký tự trong một lượt \(\d+ lượt có số đo\), không lượt nào quá (\d+) ký tự", ARCHIVE_TEXT).groups()]
assert "1440 px, 820 px và 390 px" in ARCHIVE_TEXT
AICOST = c.rows[c._line("| Chi phí AI |")]
LAST_CALL = re.findall(r"Lượt (\d\d:\d\d) \((AD-\d+)\): [^;|]*?\d+ lượt gọi", AICOST)[-1]
assert LAST_CALL[0] == "23:01" and re.search(r"^\| 2026-12-11, 2\d:\d\d đến 2\d:\d\d \| AD-35 \|", ARCHIVE_TEXT, re.M), LAST_CALL
LEDGER_TEXT = "\n".join(c.rows)
for needle in ("24/24 bản đầu phải sửa", "5/11 trường của bản nội bộ đã đúng bằng đề xuất tất định", "49 module, 37 vai trò, 24 workflow", "Lượt 23:01 (AD-35): 45 lượt gọi"):
    assert needle in LEDGER_TEXT, needle[:40]
AI = c.fact(first_drafts=int(re.search(r"(\d+)/\d+ bản đầu phải sửa", LEDGER_TEXT).group(1)), deterministic=int(re.search(r"(\d+)/\d+ trường của bản nội bộ", LEDGER_TEXT).group(1)),
            fields=int(re.search(r"\d+/(\d+) trường của bản nội bộ", LEDGER_TEXT).group(1)), charter=[int(x) for x in re.search(r"(49) module, (37) vai trò, (24) workflow", LEDGER_TEXT).groups()],
            last_call=LAST_CALL[0], last_call_day="11/12/2026", group=4, widths=[1440, 820, 390], thresholds=[20, 30, 60], rule=RULE)
assert (AI["first_drafts"], AI["deterministic"], AI["fields"], AI["charter"]) == (24, 5, 11, [49, 37, 24]), AI
for code, module in (("AD-57", "SAA-09"), ("AD-58", "AGY-03"), ("AD-59", "SAA-05"), ("AD-60", "MKT-14")):
    assert f"| {code} | 3 · {module}, phần ngoài tín hiệu nghiệm thu" in c.rows[c._line(f"| {code} |")], code
FULLROW = c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")]
PGM = re.search(r"trên cây `3f627c5` \(.*?\): (\d+) đạt, (\d+) lỗi", FULLROW)
PGFULL = c.fact(pg_passed=int(PGM.group(1)), pg_failed=int(PGM.group(2)), pg_skipped=int(re.search(r"(\d+) bỏ qua", FULLROW[PGM.end():]).group(1)))
assert (PGFULL["pg_passed"], PGFULL["pg_failed"], PGFULL["pg_skipped"]) == (1123, 3, 4), PGFULL
V = c.fact(total=RV["minutes_total"], prod=RV["minutes_productive"], avg=round(RV["minutes_productive"] / 6), longest_prod=max(r["minutes"] for r in PROD),
           failed_minutes=FAILED[0]["minutes"], shortest=RV["minutes_shortest"], over20=RV["over20"], over30=RV["over30"], over60=RV["over60"],
           hours=round(RV["minutes_total"] / 60, 1), prev_window=PREV_WINDOW, commits=RV["commits_since"], code=RV["commit_kinds"]["code"], docs=RV["commit_kinds"]["docs"],
           ledger=RV["ledger_chars"], archive=RV["archive_chars"], floor0=RV["floor"][0], floor1=RV["floor"][1], dry=RV["dry_logs"], scripts=RV["new_scripts"],
           first=ROWS[0]["start"], last=ROWS[-1]["start"], measure=1500, target_lines=200,
           journey_attempts=len(list((W / "logs").glob("AD-09c-journey-attempt*.log"))),
           spotcheck_failed={"AD-09c": len(list((W / "logs").glob("AD-09c-spotcheck-*.log"))), "AD-19a": len(list((W / "logs").glob("AD-19a-spotcheck-*.log")))})
assert (V["journey_attempts"], V["spotcheck_failed"], V["total"], V["prod"], V["failed_minutes"]) == (9, {"AD-09c": 5, "AD-19a": 1}, 278, 214, 64), V
assert (V["over20"], V["over30"], V["over60"], V["dry"], V["scripts"], PREV_WINDOW) == (6, 4, 1, 64, 110, 265), (V["over20"], V["over30"], V["over60"], V["dry"], V["scripts"], PREV_WINDOW)
assert RV["items"][0][0] == 58 and RV["items"][1][0] == 61 and RV["items"][0][1]["DONE"] == 16 and RV["items"][1][1]["DONE"] == 19, RV["items"]
IT = c.fact(items_from=RV["items"][0][0], items_to=RV["items"][1][0], done_from=RV["items"][0][1]["DONE"], done_to=RV["items"][1][1]["DONE"])
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [73, 72, 1, 12, 6, 7], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở lượt (\d+); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("8", "9", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN, REVIEW_NO = int(sched.group(5)), int(sched.group(4))
assert RUN == values[0] + 1, RUN
prevrow = c.rows[c._line("| Lượt trước |")]
PREV_TIMES = re.search(r"Lượt định kỳ 2026-12-13, (\d\d:\d\d) đến (\d\d:\d\d): `AD-19` \(IN_PROGRESS\), không gọi mô hình\.", prevrow)
assert PREV_TIMES, prevrow[:120]
GAP = minutes(LOCK) - minutes(PREV_TIMES.group(2))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=REVIEW_NO, prev_review_no=int(sched.group(3)), next_review_no=REVIEW_NO + 1, next_review_run=RUN + 8,
           next_r32=int(sched.group(8)), r32_at=sched.group(6), r32_day=sched.group(7), since8=values[4], first_window_run=RUN - 1 - len(PROD), script_runs=[RUN - 1 - len(PROD) - 1, values[0]],
           prev_end=PREV_TIMES.group(2), gap=GAP, gap_hours=GAP // 60, gap_minutes=GAP % 60, counters=values, window_rows=len(ROWS), window_productive=len(PROD), spotcheck_total=2, g10=REVIEW_NO + 1)
assert (N["next_review_run"], N["next_r32"], N["first_window_run"], GAP) == (82, 97, 67, 344), N
WRAPPED = c.fact(wrapped_lines=len((W / "tmp" / "r74-ledger-wrapped.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")))["wrapped_lines"]
c.tally_folded()
RESULTS = (f"bộ mặc định trên SQLite trên cây `{ITEM_CODE}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({d(D['seconds'])} s); sàn tăng một phép thử đọc tài liệu; "
           f"phép thử đọc tài liệu chạy riêng với `AMC_TEST_PG=1`: {PG}")
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
assert (EN, ST) == (0, "paused"), (EN, ST)
c.fact(enabled=EN)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], 0, values[5] + 1]
NEW_NOTE = f"Sau review quản trị lần thứ {REVIEW_NO}; review gần nhất ở đầu lượt {AT} ngày {DAY}"
MODEL_OLD = "`$W/tmp/r73.py` cho lượt kết thúc giai đoạn,"
MODEL_NEW = f"`$W/tmp/r74.py` cho lượt có review 8 kèm việc của hạng mục, `$W/tmp/r73.py` cho lượt kết thúc giai đoạn,"
OPENAT = re.search(r"đang làm \(IN_PROGRESS\) từ lượt (\d\d:\d\d) ngày", c.rows[c._line("| Hạng mục đang làm |")]).group(1)
c.fact(open_at=OPENAT)

# --- the review (archive part A, above review 8) -------------------------------------------------------------------------------------
W0 = N["first_window_run"]
HOURS = f"{V['hours']:.1f}".replace(".", ",")
LONGEST = " (lượt kết thúc giai đoạn, chờ bộ đầy đủ chạy ở nền)" if LONGEST_ITEM == "AD-19" else ""
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {REVIEW_NO}) · viết lúc {AT} ngày {DAY} ở đầu lượt {RUN} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: sáu lượt định kỳ có tiến triển và một lượt có khóa mà không ra kết quả, từ lượt {W0} (mở lúc {V['first']} ngày {DAY}) đến lượt {N['prev']} (mở lúc {V['last']} ngày {DAY}); "
    f"hạng mục của bảy dòng: AD-07: {BY_ITEM['AD-07']}; AD-08: {BY_ITEM['AD-08']}; AD-09: {BY_ITEM['AD-09']} (một dòng là lượt không ra kết quả); AD-19: {BY_ITEM['AD-19']} (lượt kết thúc giai đoạn). "
    f"Quy tắc là tám lượt có tiến triển sau một lần review; review này viết sau sáu vì sổ đã định ở lượt {W0 - 1} «lần thứ {REVIEW_NO} mở ở lượt {RUN}» và một lượt ở giữa không có kết quả: sổ của lượt này giữ như đã định và ghi rõ lệch này. "
    f"Số lấy bằng script từ bảng lượt của phần A, từ Git (từ `{RV['rec66']}`, commit ghi sổ của lượt {W0 - 1}, đến HEAD trước lượt này) và từ tệp của sổ tại hai commit: `$W/tmp/r74_review_facts.py`, kết quả ở `$W/evidence/AD-19/review9-facts.json`. "
    f"Chiến lược đã ghi ở lần rà 32 lần thứ hai (đầu lượt {W0 - 2}), không lặp lại. Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng bao); phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} và đọc lại từng dòng mình sửa. "
    f"Ghi chú vận hành: từ lúc lượt {N['prev']} kết thúc ({N['prev_end']} ngày {DAY}) đến lúc lượt này mở ({LOCK}) không có lượt nào tới ({GAP} phút); ở đầu lượt này ứng dụng báo lịch `enabled` {EN}, trạng thái `{ST}`.",
    "",
    f"1. **Giá trị đã tạo.** (a) Ba module còn lại của giai đoạn 3 đi tới tín hiệu nghiệm thu trong sandbox rồi đóng ở mức L3 trong lab: thương mại (AD-07: hợp đồng phạm vi công việc có các bản đánh số, ký đúng bản hiện tại), thanh toán (AD-08: thuê bao theo kỳ, đổi gói, hủy, cổng cấp việc), PR & Influence (AD-09: brief, duyệt theo số bản và digest, bàn giao); mỗi module có trang trong workspace (thanh toán chỉ cho nhân viên, hai module kia cho cả người liên hệ của khách) với hành trình Chromium ở {AI['widths'][0]} px, {AI['widths'][1]} px và {AI['widths'][2]} px, sáng và tối, bằng bàn phím. "
    f"(b) Giai đoạn kết thúc ở lượt {N['prev']}: bộ đầy đủ có PostgreSQL chạy lại trên cây sau giai đoạn ({PGFULL['pg_passed']} đạt, {PGFULL['pg_failed']} lỗi là ba phép thử đã biết của AD-44, {PGFULL['pg_skipped']} phép thử bỏ qua, 0 lỗi mới), báo cáo giai đoạn ở phần A. "
    f"(c) Ba hạng mục mới cho phần ngoài tín hiệu nghiệm thu: AD-58, AD-59, AD-60; số hạng mục từ {IT['items_from']} lên {IT['items_to']}, đã đóng từ {IT['done_from']} lên {IT['done_to']}. "
    f"(d) Bộ mặc định từ {V['floor0'][0]} phép thử thu thập ({V['floor0'][1]} đạt, {V['floor0'][2]} bỏ qua) lên {V['floor1'][0]} ({V['floor1'][1]} đạt, {V['floor1'][2]} bỏ qua) tại sàn của lượt {N['prev']}. "
    "(e) Chưa có người dùng thật nào được hỏi hay hưởng lợi; giá trị tới nay là khả năng kiểm trong lab.",
    "",
    f"2. **Thời gian.** Bảy lượt giữ khóa {V['total']} phút ({HOURS} giờ): sáu lượt có kết quả dùng {V['prod']} phút, trung bình {V['avg']}, dài nhất {V['longest_prod']}{LONGEST}, ngắn nhất {V['shortest']}; "
    f"một lượt giữ khóa {V['failed_minutes']} phút mà không ra kết quả (phiên đứng yên khi các kích hoạt định kỳ kế tiếp tới). {V['over20']} lượt trên 20 phút, {V['over30']} trên 30, {V['over60']} quá 60. "
    f"Cửa sổ trước dùng {V['prev_window']} phút cho tám lượt (review lần thứ {N['prev_review_no']}). Cả bảy lượt không gọi mô hình.",
    "",
    f"3. **Vấn đề lặp lại.** (a) Phép thử mới cần nhiều lần chạy vì kỳ vọng của người viết sai, không phải vì mã sai: hành trình Chromium của trang PR & Influence chạy {V['journey_attempts']} lần ở lượt giao diện của AD-09 mới đạt; cùng dạng với mục 3(d) của review lần thứ {N['prev_review_no']}. "
    f"(b) Khâu chốt vẫn tốn nhiều lần chạy thử: {V['dry']} tệp log có chữ «dry» trong tên trong bảy lượt, {V['scripts']} tệp script mới `r{N['script_runs'][0]}_` đến `r{N['script_runs'][1]}_`; ở lượt kết thúc giai đoạn bản xem trước lần đầu vẫn lộ danh sách công cụ bị nhân đôi và hai câu dính nhau, lỗi chỉ bắt được nhờ đọc bản xem trước. "
    f"(c) Phép kiểm đọc lại sau commit thất bại ở lỗi của chính phép kiểm, không phải của bản ghi: lượt giao diện của AD-09 {V['spotcheck_failed']['AD-09c']} lần, lượt kết thúc giai đoạn {V['spotcheck_failed']['AD-19a']} lần. "
    "(d) Lỗi chỉ hiện trên PostgreSQL lab xuất hiện ở mỗi module mới: lượt mở AD-07 (thao tác ký giữ khóa dòng trong khi PostgreSQL đòi dòng đó qua chính sách UPDATE chỉ dành cho nhân viên), lượt mở AD-08 (chính sách dòng không được nhắc `OLD` và `NEW` trong WITH CHECK), lượt mở AD-09 (đột biến bỏ bộ lọc theo khách của ứng dụng vẫn xanh vì chính sách dòng giữ). "
    f"(e) Một lượt nữa giữ khóa {V['failed_minutes']} phút mà không ra kết quả vì phiên đứng yên khi các kích hoạt định kỳ kế tiếp tới, dù ghi chú vận hành đã có (đọc `date` sau khi lấy khóa và trước mỗi lần ghi).",
    "",
    f"4. **Quá phức tạp.** Có, ở chỗ ghi chép: sổ tăng từ {V['ledger'][0]} lên {V['ledger'][1]} ký tự trong bảy lượt, lưu trữ từ {V['archive'][0]} lên {V['archive'][1]} ký tự; phần tăng chủ yếu ở phiếu của ba module (trường tiêu chí, phép thử, bằng chứng đều dài thêm mỗi lượt) và ở các dòng dài thêm mỗi lượt của mục 0 («Kế tiếp», «Việc kế», «Sàn test», checkpoint). "
    f"Độ dài sau khi đóng của trường 10 (tiêu chí nghiệm thu) của ba phiếu: AD-07 {SHEET10['AD-07']}, AD-08 {SHEET10['AD-08']}, AD-09 {SHEET10['AD-09']} ký tự, gồm đoạn «Kết quả» viết lúc đóng. "
    f"Thước «không trường dài nào của phiếu tăng quá {AI['rule'][1]} ký tự trong một lượt» (hứa ở review lần thứ 7, giữ được ở review lần thứ {N['prev_review_no']}: nhiều nhất {AI['rule'][0]} ký tự) không đo lại ở đây. "
    f"Mã sản phẩm không phình: {V['commits']} commit từ review lần thứ {N['prev_review_no']}, trong đó {V['code']} commit chạm `app/` hoặc `migrations/`, {V['docs']} commit chỉ chạm tài liệu (sổ, lưu trữ, bài học, tài liệu module).",
    "",
    "5. **Đào sâu một trường hợp.** Không. Mỗi module dùng hai lượt (AD-07: mở và giao diện; AD-08: mở và giao diện; AD-09: mở, một lượt đứng yên, giao diện); giai đoạn đóng ở lượt kế sau.",
    "",
    f"6. **Chức năng quan trọng đang bị bỏ.** (a) Năng lực AI: không lượt gọi mô hình nào kể từ lượt {AI['last_call']} ngày {AI['last_call_day']} (AD-35, đo ở trạng thái tắt bộ nhớ đệm prompt); chờ XD-02, AD-49, AD-50 và cách đọc câu cổng của AD-35; số đã đo trong sổ: {AI['first_drafts']} trên {AI['first_drafts']} bản đầu phải sửa trong benchmark WF-03, {AI['deterministic']} trên {AI['fields']} trường của bản nội bộ đã đúng bằng đề xuất tất định (AD-25). "
    "Đây là trụ cột của sản phẩm và là khoảng trống lớn nhất về giá trị. (b) Vòng khách duyệt hoặc từ chối bản bàn giao (AD-42); vòng đời run sau khi chia sẻ (AD-39). "
    f"(c) Ma trận {AI['charter'][0]} module × tín hiệu nghiệm thu và {AI['charter'][2]} workflow × phép kiểm (AD-10 đến AD-13): chưa có bức tranh toàn sản phẩm. "
    "(d) Nhu cầu thị trường và vấn đề thật của người dùng: chưa có bằng chứng nào (AD-20 chưa có phiếu; đề xuất G-8 chờ). (e) Hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử, vẫn đỏ ở lượt kết thúc giai đoạn).",
    "",
    f"7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab. Đường dương chỉ được cho thấy bởi hành trình Chromium với tài khoản tổng hợp; bốn hành trình của bốn module không thuộc bộ mặc định và không có CI; các tệp phép thử hành trình khác chưa chạy lại sau khi các tệp tĩnh dùng chung đổi. "
    f"Lớp cơ sở dữ liệu của bốn module được tin theo cách đọc mã và theo các phép thử âm ở API: tài liệu threat model của lượt này ghi {G['gaps']} chỗ thiếu, trong đó một chỗ mức trung bình chưa có hạng mục ({G['codes'][0]}: chính sách dòng của sự cố không bắt người phụ trách là nhân viên), một chưa có phép thử SQL thô cho con trỏ bản và giờ do cơ sở dữ liệu đặt ({G['codes'][1]}, của AD-19), và một đột biến vẫn xanh trên lab ({G['codes'][4]}). Chưa phép thử nào cho thấy người dùng thật dùng được.",
    "",
    f"8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt ở bảng lượt; mỗi module hai lượt. (b) Giảm số bước ở khâu chốt: script ghi sổ của mỗi lượt chép khối số liệu của script gần nhất và giữ dưới {V['target_lines']} dòng; phép kiểm đọc lại dựng kỳ vọng từ tệp sự thật; không thay hai việc đó bằng kiểm tự động mới. "
    "(c) Trước khi viết hành trình của một trang mới: in tên truy cập của các điều khiển trong trang rồi viết kỳ vọng theo đó. "
    f"(d) Một phép thử đọc tài liệu viết trước tài liệu: ở lượt này nó chạy đỏ vì thiếu tệp, rồi đỏ thêm {words(len(ATTEMPTS))} lần vì nội dung (hai dòng bắt buộc chưa dẫn phép thử nào; phép thử tự tìm dòng chỗ thiếu sai cách viết) trước khi đạt. "
    "(e) Mỗi dòng dài của mục 0 («Kế tiếp», «Việc kế») chỉ nhận một câu mỗi lượt; chi tiết đã có ở bảng lượt.",
    "",
    f"9. **Chuyển trọng tâm.** Giai đoạn bốn module trong sandbox đã xong. Trọng tâm kế không đổi ở hai việc đầu: AD-19 (threat model của bốn module vừa viết) rồi AD-56 (dòng 5 bắt buộc của phép thử âm: bộ nhận webhook). "
    "Bốn hạng mục phần ngoài tín hiệu nghiệm thu được xếp ở review này: (1) AD-58 (proposal, báo giá, hợp đồng, hóa đơn của AGY-03 ở sandbox, cùng mẫu với hợp đồng phạm vi công việc đã chứng minh); (2) AD-57 (help center, feature flag, cấu hình model, connector và giá nội bộ của SAA-09); (3) AD-60 (nghiên cứu và chọn KOL, thông cáo báo chí, hợp đồng và thù lao KOL của MKT-14); (4) AD-59 (nhà cung cấp thanh toán và nối cổng cấp việc vào đường điều phối thật của SAA-05, cần quyết định của chủ dự án). "
    "Sau AD-56 thứ tự là AD-58, AD-57, AD-60, AD-59. Khoảng trống lớn nhất vẫn là năng lực AI: việc tự làm được mà không cần quyết định mới về mô hình là đo và giảm tỉ lệ bản đầu phải sửa của các vai AI với model trình diễn ở phòng lab. Việc này chưa có hạng mục và không nằm trong thứ tự đã duyệt, nên lượt này ghi đề xuất G-10 ở lưu trữ phần G để chủ dự án quyết có đưa nó lên trước AD-58, AD-57, AD-60 và AD-59 hay không; chưa có quyết định thì giữ thứ tự đã duyệt.",
    "",
    f"10. **Đổi cách làm từ lượt này.** (1) Lượt này viết review rồi làm phần tài liệu và phép thử đọc tài liệu của AD-19. (2) Bộ đếm «từ review 8» đặt lại bằng review này; lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']} (tám lượt có tiến triển sau lượt này; mỗi lượt thất bại hoặc không có khóa dời thêm một lượt). "
    f"(3) Ứng dụng báo lịch tạm dừng ở đầu lượt này trong khi lượt vẫn được kích hoạt: vòng tự động không tự tạo lịch mới và báo chủ dự án. (4) Câu hỏi cho chủ dự án ghi ở đề xuất G-10 ở lưu trữ phần G: mục 10 của sổ được bảo vệ trọn phần, guard từ chối cả một dòng mới ở đó, nên ba tệp ghi chép được hoàn nguyên về commit trước khi ghi lại.",
]
c.review(REVIEW)
c.decision(f"| {DAY} | Thứ tự sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59; AD-19 và AD-56 đứng trước | Sổ giao việc xếp hạng mục phần ngoài tín hiệu nghiệm thu cho review 8 lần thứ {REVIEW_NO}; AD-58 và AD-57 làm được mà không cần quyết định mới của chủ dự án và tạo giá trị thấy được cho agency; AD-59 cần nhà cung cấp thanh toán và quyết định về nguồn đóng băng | Giữ thứ tự mã hiệu (AD-57, AD-58, AD-59, AD-60); làm AD-59 trước vì thanh toán chặn thu tiền | Thứ tự chưa xét được nhu cầu thật của người dùng (chưa có bằng chứng nào); chủ dự án có thể đổi | Vòng tự động theo ủy quyền của review; chủ dự án có thể bác |")
c.decision(f"| {DAY} | Cách chọn dạng đe dọa và mức «đủ» của một lớp trong tài liệu threat model của bốn module (AD-19) | Tám dòng bắt buộc của cổng phát hành là danh sách đã có; một lớp chỉ được ghi là «giữ» khi dẫn tới một phép thử có thật đạt trên SQLite và trên lab, mọi chỗ khác ghi là chỗ thiếu kèm mức độ | Viết tài liệu theo dạng đe dọa tự nghĩ ra; ghi một lớp là «đủ» khi mới đọc mã thấy có | Một lớp có phép thử vẫn có thể chỉ chứng minh fixture; {G['gaps']} chỗ thiếu phải được theo dõi ở mục 11 và ở các hạng mục | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.journal(
    f"| 2026-12-13, {LOCK} đến {AT} | AD-19 | Review quản trị lần thứ {REVIEW_NO} ở đầu lượt (viết sau {words(N['since8'])} lượt có tiến triển kể từ review lần thứ {N['prev_review_no']} và một lượt không ra kết quả; bảy lượt giữ khóa {V['total']} phút; giá trị, vấn đề lặp lại, thứ tự sau AD-56 là AD-58, AD-57, AD-60, AD-59; đề xuất G-10 ở lưu trữ phần G về một hạng mục chất lượng đầu ra của các vai AI). "
    f"Rồi việc của AD-19: đọc bốn module (tầng API, bốn migration, bốn tệp phép thử) và số đo trên lab bằng catalog ({K['tables']} bảng, {K['forced']} bảng bật và buộc chính sách dòng, {K['policies']} chính sách, {K['triggers']} trigger); viết phép thử đọc tài liệu trước, chạy đỏ vì chưa có tài liệu; "
    f"viết `{DOC}` (tài sản, chủ thể, ranh giới tin cậy, {G['operations']} thao tác kèm vai và hai lớp giữ, sự kiện audit, phép thử; tám dòng bắt buộc được ánh xạ; {G['threats']} dạng đe dọa riêng; {G['gaps']} chỗ thiếu kèm mức độ); phép thử đỏ thêm {words(len(ATTEMPTS))} lần vì nội dung rồi đạt trên SQLite và với nhánh PostgreSQL lab (`{ITEM_CODE}`). "
    f"Ba chỗ thiếu chưa có hạng mục ghi ở mục 11: {G['codes'][0]} mức trung bình, {G['codes'][3]} và {G['codes'][4]} mức thấp. Không đổi tệp dưới `app/`, `migrations/` hay `catalog/`. "
    f"Ứng dụng báo lịch `enabled` {EN}, trạng thái `{ST}` ở đầu lượt; từ {N['prev_end']} tới {LOCK} không có lượt nào tới ({GAP} phút). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng bao), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} và đọc lại từng dòng mình sửa; chỗ lệch đã biết: phiếu AD-19 có một dấu nháy lệch ở trường 10 và trường 5 còn ghi số đo cũ (đã sửa trong lượt này). "
    f"| `{ITEM_CODE}` (tài liệu và phép thử), commit sổ, lưu trữ, bài học của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` (không kể tệp chứa token) | Lượt {N['next_run']}: chốt AD-19 nếu đủ (dòng ma trận, quyết định về {G['codes'][1]} và {G['codes'][2]}), rồi mở AD-56 bằng phiếu; sau AD-56: AD-58, AD-57, AD-60, AD-59 |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{ITEM_CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({d(D['seconds'])} s). Sàn tăng một phép thử: `{TEST}` đọc tài liệu threat model (AD-19), không dùng fixture cơ sở dữ liệu |")
c.lesson(f"Phép thử đọc một tài liệu nên viết trước tài liệu: với threat model của bốn module (AD-19), phép thử chạy đỏ vì thiếu tệp, rồi sau khi tài liệu có mặt vẫn đỏ {words(len(ATTEMPTS))} lần vì nội dung (hai dòng bắt buộc chưa dẫn phép thử nào; phép thử tự tìm dòng chỗ thiếu sai cách viết); mỗi lần sửa một chỗ, tài liệu và phép thử cùng rõ hơn. Lượt {RUN}.")
c.lesson(f"`ruff check .` trên toàn cây báo lỗi ở thư mục ngoài phạm vi của dự án (`engineering/ops-cloud`); phạm vi của CI là bốn thư mục `app`, `tests`, `migrations`, `scripts`, và đó là lệnh cần chạy trước khi ghi «Ruff đạt». Lượt {RUN}.")
c.lesson(f"Mục 10 của sổ được bảo vệ trọn phần: guard từ chối cả một dòng mới, không chỉ sửa dòng có sẵn. Một câu hỏi cần chủ dự án quyết ghi ở đề xuất G-n ở lưu trữ phần G và ở báo cáo cuối lượt, không thêm dòng vào mục 10. Lượt {RUN}.")

# --- the ledger: section 0 ------------------------------------------------------------------------------------------------------------
c.counters(*NEW_COUNTERS, NEW_NOTE)
c.replace("| Lịch |", (
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {EN}, trạng thái `{ST}`: ở đầu lượt {RUN} lịch của ứng dụng báo tạm dừng trong khi lượt {RUN} vẫn được kích hoạt và tới; báo chủ dự án trong báo cáo cuối lượt, vòng tự động không tự tạo lịch mới. "
    f"Từ lúc lượt {N['prev']} kết thúc ({N['prev_end']} ngày {DAY}) đến lúc lượt này mở ({LOCK}) không có lượt nào tới ({GAP} phút). "
    f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(N['prev'])} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày {DAY}); {words(values[3])} lượt không có khóa; "
    f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ {REVIEW_NO}), lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
    f"lần rà 32 gần nhất ở đầu lượt {N['r32_at']} ngày {N['r32_day']} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |"))
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `AD-19` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau {words(N['since8'])} lượt có tiến triển kể từ review lần thứ {N['prev_review_no']} và một lượt không ra kết quả; xếp sau AD-56: AD-58, AD-57, AD-60, AD-59; đề xuất G-10 ở lưu trữ phần G về một hạng mục chất lượng đầu ra của các vai AI). "
    f"Việc của hạng mục: `{DOC}` (tài sản, chủ thể, ranh giới tin cậy, {G['operations']} thao tác kèm vai và hai lớp giữ, sự kiện audit, phép thử; tám dòng bắt buộc được ánh xạ; {G['threats']} dạng đe dọa riêng; {G['gaps']} chỗ thiếu kèm mức độ) và phép thử đọc tài liệu `{TEST}` (`{ITEM_CODE}`): đỏ trước khi có tài liệu, đỏ thêm {words(len(ATTEMPTS))} lần vì nội dung, rồi đạt trên SQLite và với nhánh PostgreSQL lab. "
    f"Ba chỗ thiếu chưa có hạng mục ghi ở mục 11 ({G['codes'][0]} mức trung bình, {G['codes'][3]} và {G['codes'][4]} mức thấp). Bộ mặc định trên cây `{ITEM_CODE}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({d(D['seconds'])} s); sàn tăng một phép thử (lý do ở dòng «Sàn test»). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt; từ {N['prev_end']} tới {LOCK} không có lượt nào tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `AD-19` đang làm (IN_PROGRESS) từ lượt {OPENAT} ngày {DAY}: phiếu ở mục 8, lập trước khi viết mã. Việc của hạng mục ở lượt {AT}: review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt; "
    f"tài liệu threat model `{DOC}` ({G['operations']} thao tác, {G['threats']} dạng đe dọa riêng, {G['gaps']} chỗ thiếu kèm mức độ) và phép thử đọc tài liệu `{TEST}` đã commit (`{ITEM_CODE}`), đạt trên SQLite và với nhánh PostgreSQL lab; "
    f"còn dòng ma trận, quyết định về hai chỗ thiếu {G['codes'][1]} và {G['codes'][2]}, rồi đóng hạng mục. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
c.swap(VK, "`AD-19` (threat model cho bốn module mới của giai đoạn 3) đã mở bằng phiếu ở mục 8 ở cùng lượt và đang làm: tài liệu, phép thử đọc tài liệu, dòng ma trận. `AD-57`, `AD-58`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của bốn module) còn mở; thứ tự của chúng so với AD-56 do review 8 lần thứ 9 xếp.",
      f"`AD-19` (threat model cho bốn module mới của giai đoạn 3) đang làm: tài liệu `{DOC}` và phép thử đọc tài liệu đã có (`{ITEM_CODE}`), còn dòng ma trận, quyết định về {G['codes'][1]} và {G['codes'][2]}, rồi đóng hạng mục. `AD-57`, `AD-58`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của bốn module) còn mở; review 8 lần thứ {REVIEW_NO} xếp sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59.")
c.swap(VK, "Review quản trị lần thứ 9 mở ở lượt 74, lần rà 32 kế tiếp ở đầu lượt 97.",
      f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt {RUN} (sau sáu lượt có tiến triển và một lượt không ra kết quả ở giữa), lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt), lần rà 32 kế tiếp ở đầu lượt {N['next_r32']}.")
c.swap(VK, MODEL_OLD, MODEL_NEW)
c.tail(VK, "Việc kế: `AD-19` đang làm, rồi `AD-56`.", f"Việc kế: `AD-19` đang làm (còn dòng ma trận và khâu đóng), rồi `AD-56`, rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ {REVIEW_NO}.")
ST_ROW = c.rows[c._line("| Sàn test |")]
k0 = ST_ROW.index("Mặc định (SQLite): chạy lại ở lượt 14:04")
MARK = "Lý do ghi ở trường 11 của phiếu AD-09, nay ở lưu trữ phần E."
k1 = ST_ROW.index(MARK) + len(MARK)
OLD_HEAD = ST_ROW[k0:k1]
trust_text(ST_ROW)
FLOOR_PREV = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", OLD_HEAD)
OLD_SECS = re.search(r"\(([\d,]+) s\)", OLD_HEAD).group(1)
c.rows[c._line("| Sàn test |")] = ST_ROW.replace(OLD_HEAD, (
    f"Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{ITEM_CODE}` (thêm một phép thử thu thập: `{TEST}` đọc tài liệu threat model, không dùng fixture cơ sở dữ liệu; lượt này không đổi tệp dưới `app/` hay `migrations/`): "
    f"{COLLECTED} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({d(D['seconds'])} s). So với sàn trước đó ({FLOOR_PREV.group(2)} đạt, {FLOOR_PREV.group(3)} bỏ qua): đạt thêm một phép thử, bỏ qua không đổi. Lý do ghi ở trường 11 của phiếu AD-19 ở mục 8. "
    f"Trước đó, lượt 14:04 ngày {DAY} trên cây `652e8fa`: {FLOOR_PREV.group(1)} thu thập, {FLOOR_PREV.group(2)} đạt, {FLOOR_PREV.group(3)} bỏ qua ({OLD_SECS} s; {MARK[0].lower() + MARK[1:]})."))
KT_ROW = c.rows[c._line("| Kiểm thử |")]
k0 = KT_ROW.index("Mặc định 1130 phép thử trên SQLite: 710 đạt")
MARK2 = "và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08 và AD-09, nay ở lưu trữ phần E)."
k1 = KT_ROW.index(MARK2) + len(MARK2)
trust_text(KT_ROW)
c.rows[c._line("| Kiểm thử |")] = KT_ROW.replace(KT_ROW[k0:k1], (
    f"Mặc định {COLLECTED} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DAY}, cây `{ITEM_CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» {MARK2[:-2]}, và của phiếu AD-19 ở mục 8)."))
c.tail("| Kế tiếp |", "mở AD-19 bằng phiếu (`0647d0e`)", (
    f"mở AD-19 bằng phiếu (`0647d0e`); Lượt {RUN} ({AT}): review quản trị lần thứ {REVIEW_NO} (sau sáu lượt có tiến triển; sau AD-56: AD-58, AD-57, AD-60, AD-59), tài liệu threat model của bốn module và phép thử đọc tài liệu (`{ITEM_CODE}`)"))
# --- the ledger: section 11 (the three gaps without an item) and archive part G (the question for the project owner: proposal G-10) ----
# Section 10 of the ledger is protected as a whole (the guard refuses a new row there too), so the question goes to part G.
assert not any(line.startswith("| G-10 |") for line in c.arows)
g9 = next(n for n, line in enumerate(c.arows) if line.startswith("| G-9 |"))
assert not any(line.startswith("| G-") for line in c.arows[g9 + 1:g9 + 4]) and c.arows[g9 + 1] == ""
c.arows[g9 + 1:g9 + 1] = [(
    f"| G-{N['g10']} | Thứ tự việc ở dòng «Việc kế» và checkpoint của sổ (mục 0 của sổ); một hạng mục mới ở mục 7 | Chưa có lượt gọi mô hình nào kể từ lượt {AI['last_call']} ngày {AI['last_call_day']}; benchmark WF-03 của AD-35: {AI['first_drafts']}/{AI['first_drafts']} bản đầu phải sửa; ở AD-25, {AI['deterministic']}/{AI['fields']} trường của bản nội bộ đã đúng bằng đề xuất tất định. "
    f"Đo và giảm tỉ lệ bản đầu phải sửa của các vai AI với model trình diễn ở phòng lab làm được mà không cần quyết định mới về model và không tốn phí nhà cung cấp, nhưng gọi mô hình cần ngân sách ghi ở phiếu và thứ tự đã duyệt sau AD-56 (AD-58, AD-57, AD-60, AD-59) không có hạng mục này. "
    f"Văn bản cũ: sau AD-56 là AD-58, AD-57, AD-60, AD-59. Văn bản mới nếu duyệt: sau AD-56 là hạng mục mới về chất lượng đầu ra của các vai AI (phiếu 15 trường do vòng tự động lập, ngân sách gọi mô hình ở phòng lab), rồi AD-58, AD-57, AD-60, AD-59 | Chờ duyệt |")]
c.after("| Trên máy có đồng hồ thô (15,6 ms một bước) hai sự kiện duyệt liên tiếp", [
    f"| {G['codes'][0]} · Lớp cơ sở dữ liệu của module hỗ trợ không bắt người phụ trách là nhân viên: chính sách `incident_report` nhận một dòng có `owner_id` do người viết đặt, và trigger `amc_acl.support_incident_transition()` sau đó coi người đó là người phụ trách (phát hiện khi viết `{DOC}`, mục 7) | "
    f"Một người có vai runtime và bằng chứng hợp lệ, viết SQL thô, có thể tự đặt mình là người phụ trách của sự cố do mình báo rồi nhận việc và đóng sự cố đó; chỉ trong phạm vi của chính họ (khách của người liên hệ, hoặc tenant của nhân viên). Chưa có phép thử SQL thô cho trường hợp này | Vòng tự động (AD-19); mức trung bình | Mở từ lượt {AT} ngày {DAY}; chưa có hạng mục riêng, chưa sửa mã |",
    f"| {G['codes'][3]} · Thao tác của người liên hệ của khách (báo sự cố, xác nhận điều kiện, ký, duyệt) không ghi sự kiện audit; vết của họ nằm ở bảng lịch sử của module (ghi trong `{DOC}`, mục 7) | Người vận hành không thấy các thao tác đó trong sổ audit chung | Vòng tự động (AD-19); mức thấp | Mở từ lượt {AT} ngày {DAY}; chưa quyết định có thêm sự kiện audit cho các thao tác này hay không |",
    f"| {G['codes'][4]} · Trên lab, đột biến bỏ bộ lọc theo khách của ứng dụng ở module PR & Influence không làm phép thử đỏ vì chính sách dòng giữ (ghi trong `{DOC}`, mục 7) | Dữ liệu được giữ bởi cơ sở dữ liệu, nhưng phép thử không tự chứng minh lớp ứng dụng ở nhánh đó | Vòng tự động (AD-19); mức thấp | Mở từ lượt {AT} ngày {DAY}; đột biến ghi «lớp khác giữ» ở lượt mở AD-09, chưa có phép thử riêng cho nhánh ứng dụng |"])
# --- the ledger: the sheet of AD-19 and the checkpoint -------------------------------------------------------------------------------
c.rows[sheet_i("5. Current baseline commit")] = (
    f"| 5. Current baseline commit | `main` tại `{PREV}` (đầu lượt: commit ghi sổ của lượt kết thúc giai đoạn); tệp của hạng mục ở `{ITEM_CODE}`; sàn bộ mặc định đo trên cây `{ITEM_CODE}`, bộ đầy đủ có PostgreSQL đo lần cuối trên cây `3f627c5` (lượt kết thúc giai đoạn; số đo ở dòng «Bộ đầy đủ có PostgreSQL»). |")
row10 = c.rows[sheet_i("10. Acceptance criteria")]
STRAY = "«Bộ đầy đủ có PostgreSQL`)"
assert row10.count(STRAY) == 1 and row10.count("`") == 1, (row10.count(STRAY), row10.count("`"))
c.rows[sheet_i("10. Acceptance criteria")] = row10.replace(STRAY, "«Bộ đầy đủ có PostgreSQL»)")
for field in ("10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    trust_text(c.rows[sheet_i(field)])
c.brief(BRIEF, "10. Acceptance criteria", (
    f"Tiến độ lượt {AT} ngày {DAY}: tài liệu viết đủ các mục (a) đến (f) cho cả bốn module và phép thử đọc tài liệu đạt trên SQLite và trên PostgreSQL lab (`{ITEM_CODE}`); phép thử đọc tài liệu kiểm bằng máy các điểm (d), (e), (f), các điểm (a), (b), (c) kiểm bằng cách đọc. "
    f"Chưa xong: dòng mới của ma trận và quyết định về hai chỗ thiếu {G['codes'][1]}, {G['codes'][2]} (làm trong hạng mục này hay lập hạng mục riêng khi đóng); ba chỗ thiếu chưa có hạng mục đã ghi ở mục 11."))
c.brief(BRIEF, "11. Test requirements", (
    f"Lượt {AT}: `{TEST}` có một hàm, không dùng fixture cơ sở dữ liệu; đỏ trước khi có tài liệu, đỏ thêm {words(len(ATTEMPTS))} lần vì nội dung tài liệu (hai dòng bắt buộc chưa dẫn phép thử; phép thử tìm dòng chỗ thiếu sai cách viết), rồi đạt; chạy riêng với `AMC_TEST_PG=1` cũng đạt. "
    f"Bộ mặc định trên cây `{ITEM_CODE}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi ({d(D['seconds'])} s); sàn tăng một phép thử thu thập và một phép đạt, ghi ở dòng «Sàn test». Ruff trên bốn thư mục đạt."))
c.brief(BRIEF, "14. Required evidence", (
    f"Thêm ở lượt {AT}: `$W/evidence/AD-19/catalog.json` (số đo trên lab bằng catalog), `review9-facts.json` (số của review quản trị lần thứ {REVIEW_NO}), `closing-facts-74.json`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token); "
    f"script `$W/tmp/r74_review_facts.py`, `r74_catalog.py`, `r74.py`."))
c.brief(BRIEF, "15. Stop, rollback, handoff", (
    f"Việc dang sau lượt {AT}: còn dòng ma trận, quyết định về {G['codes'][1]} và {G['codes'][2]}, rồi đóng hạng mục; ba chỗ thiếu chưa có hạng mục ({G['codes'][0]}, {G['codes'][3]}, {G['codes'][4]}) đã ghi ở mục 11. "
    f"Lịch của ứng dụng báo tạm dừng ở đầu lượt này trong khi lượt vẫn tới: đã báo chủ dự án."))
k = c._line(CHECKPOINT)
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
assert CP.startswith(f"**Checkpoint cho lượt kế (ghi lúc ") and a0 < a1
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-19` và chốt hạng mục nếu đủ: (1) thêm dòng cho bốn module vào `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` bằng script riêng giữ CRLF (mẫu `$W/tmp/r60_matrix.py`): một mục «Dòng thêm bởi AD-19» đặt trước «## Kiểm lại», mỗi dòng dẫn tới một phép thử âm có thật của bốn module theo dòng 1, 2, 3 và phần «gửi lại» của dòng 5, ghi commit, số dòng, tên phép thử, kết quả SQLite, kết quả PostgreSQL lab và mô tả, lấy từ log đã có của các lượt mở module; sau đó chạy lại phép thử đọc tài liệu và ruff. "
    f"(2) Quyết định về hai chỗ thiếu {G['codes'][1]} và {G['codes'][2]} của tài liệu (chưa có phép thử SQL thô cho con trỏ bản và giờ do cơ sở dữ liệu đặt, chưa quét dòng 3 cho mọi route, chưa thử thân phản hồi lỗi và văn bản mang lệnh hay thẻ HTML): mỗi phần gọn trong một lượt thì làm trong AD-19, nếu không thì lập hạng mục riêng khi đóng và ghi ở trường 15. "
    f"(3) Rà tiêu chí trường 10 rồi đóng AD-19: phiếu chuyển sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»; ba dòng {G['codes'][0]}, {G['codes'][3]}, {G['codes'][4]} ở mục 11 vẫn mở, ghi lại ở trường 15. (4) Còn giờ thì mở AD-56 bằng phiếu 15 trường. "
    f"Sau AD-56: AD-58, AD-57, AD-60, AD-59 (review 8 lần thứ {REVIEW_NO}); nếu chủ dự án duyệt đề xuất G-10 ở lưu trữ phần G (hạng mục về chất lượng đầu ra của các vai AI, lên trước AD-58, AD-57, AD-60, AD-59) thì lập phiếu 15 trường với ngân sách gọi mô hình ở phòng lab và xếp hạng mục đó lên trước. "
    f"Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu AD-19 ở mục 8, `{DOC}`, `{TEST}`, `$W/evidence/AD-19/catalog.json` (số đo trên lab bằng catalog). Việc dang: dòng ma trận, quyết định về {G['codes'][1]} và {G['codes'][2]}, khâu đóng hạng mục; cây sạch sau commit ghi sổ. ")
NEWCP = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + CP[a1:]
assert NEWCP.count(MODEL_OLD) == 1
c.rows[k] = NEWCP.replace(MODEL_OLD, MODEL_NEW)
c.note(CHECKPOINT, (
    f"Lịch: ở đầu lượt {RUN} ứng dụng báo `enabled` {EN}, `{ST}` trong khi lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới."))
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": "AD-19", "code": ITEM_CODE, "prev": PREV, "lock": LOCKFULL, "default": D, "collected": COLLECTED, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "review_facts": V, "doc": G, "catalog": K, "pg_full": PGFULL, "ai": AI, "attempts_red": len(ATTEMPTS)}
    (EVIDENCE / "closing-facts-74.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")

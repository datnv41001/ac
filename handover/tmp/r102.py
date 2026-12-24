"""Run 102: the page of AD-60, part three (agreement lines in the execution panel of a handed-over brief), committed on its own before
this script runs. No Python under app/ or migrations/ changed, so the fingerprint stays. The script first repairs the «Trước đó» link of
the floor row that the script of run 101 broke (an asserted swap, after printing nothing but the counts), then appends to four fields of
the sheet of AD-60 (within the caps of review 12), records the design of the agreement block as a decision, the journal row, three
measurements and one lesson; the default suite ran on the clean tree of the item commit and the floor keeps its numbers.
When the head of the floor row is demoted, the new text ENDS with the whole earlier head.
The default suite came back BELOW the floor by one: a failure in a file this run did not touch, the known coarse-clock risk of ledger
section 11 (two review events with one timestamp come back in the other order); that test passes alone; the floor keeps its numbers and
the root fix is the first work of the next run. The turn stalled with the lock held (from 00:10 to 02:32), so this is a short close.
Usage: r102.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a placeholder of the default-suite log
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-60k", "3439891", "68762f4", "AD-60"
PART1, PART2 = "152d649", "1843293"  # the trees of page parts one and two
DLOG = f"{PREFIX}-default.log"  # the real run of this run's suite; the provisional placeholder is no longer read
FILES = ["app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence_execution.py"]
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r102")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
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


def verdict(name):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git, the lock, the model, the automation, the suites and the journeys of the run -------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
CHECKED = re.search(r"now (\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):\d\d", c.log(f"{PREFIX}-prelock.log"))
CHECKDAY = c.fact(checked_day=f"{CHECKED.group(3)}/{CHECKED.group(2)}/{CHECKED.group(1)}")["checked_day"]
assert CHECKED.group(4) + ":" + CHECKED.group(5) == APPF["app"]["checked"] and CHECKED.group(1) + "-" + CHECKED.group(2) + "-" + CHECKED.group(3) == LOCKFULL.group(1), (CHECKED.groups(), APPF["app"])
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60j-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-pre.log")
DT = c.log(DLOG)
D = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert D["exit"] == 1 and DT.rstrip().split("\n")[-1].startswith("suite end "), D
FAILED = c.fact(failed=re.search(r"(\d+) failed", D["line"]).group(1))["failed"]
FLOOR = c.fact(floor=[1232, 758, 474, 43])["floor"]  # the floor keeps its numbers: this run is below it
assert D["passed"] + D["skipped"] + int(FAILED) == FLOOR[0] and FLOOR[1] - D["passed"] == int(FAILED) == 1 and D["skipped"] == FLOOR[2] and D["subtests"] == FLOOR[3], (D, FAILED)
SU = c.fact(suite_passed=D["passed"], suite_failed=int(FAILED), suite_skipped=D["skipped"], below=FLOOR[1] - D["passed"])
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]
# The agreement-line journey: red on the committed page (the panel held two blocks); run 1 with that journey alone, runs 2, 2b and 3
# with all three journeys of the file; run 2b repeated run 2 because the patch of the test file had refused to write; run 3 took the pictures.
RED = verdict(f"{PREFIX}-journey-red.log")
FIRST, ALL, OLD = verdict(f"{PREFIX}-journey-1.log"), verdict(f"{PREFIX}-journey-3.log"), verdict(f"{PREFIX}-journey-old.log")
RUNS = c.fact(runs={n: verdict(f"{PREFIX}-journey-{n}.log") for n in ("1", "2", "2b-unpatched", "3")})["runs"]
assert (RED[0], RED[1]) == ("1", None) and "dòng thỏa thuận" in c.log(f"{PREFIX}-journey-red.log"), RED
assert [(RUNS[n][0], RUNS[n][1]) for n in ("1", "2", "2b-unpatched", "3")] == [(None, "1"), ("1", "2"), ("1", "2"), (None, "3")], RUNS
assert (FIRST[0], FIRST[1]) == (None, "1") and (ALL[0], ALL[1]) == (None, "3"), (FIRST, ALL)
assert (OLD[0], OLD[1]) == (None, "1"), OLD
# The red test of the default suite, run alone three times after the suite; the hour its run ended; the stall of this turn.
SOLO = c.fact(solo={n: verdict(f"{PREFIX}-single-{n}.log") for n in ("1", "2", "3")})["solo"]
assert [SOLO[n][0] for n in SOLO] == [None] * 3 and [SOLO[n][1] for n in SOLO] == ["1"] * 3, SOLO
SOL = c.fact(solo_runs=len(SOLO), solo_passed=sum(int(SOLO[n][1]) for n in SOLO))
SSECS = c.fact(s1=SOLO['1'][4].replace('.', ','), s2=SOLO['2'][4].replace('.', ','), s3=SOLO['3'][4].replace('.', ','))
END = re.search(r"suite end (\d\d:\d\d:\d\d)", DT[-40:])
assert END and END.group(1) < LOCKFULL.group(2) and datetime.now().strftime("%d/%m/%Y") == DAY, END and END.groups()
SUITE_AT = c.fact(suite_at=END.group(1)[:5])["suite_at"]
STALL = c.fact(stall_from=datetime.fromtimestamp((W / "tmp" / "r102-fail-w.txt").stat().st_mtime).strftime("%H:%M"),
              resumed=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-single-1.log").stat().st_mtime).strftime("%H:%M"))
HELD = c.fact(lock_minutes=int((datetime.now() - datetime.fromisoformat(LOCKFULL.group(1) + "T" + LOCKFULL.group(2))).total_seconds() // 60))["lock_minutes"]
REDTEST = "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]"
SEC11 = c.fact(risk_section=11)["risk_section"]  # the section of the ledger that holds the risk table
SCREENS = W / "evidence" / "AD-60" / "screens-102"
shots = sorted(p.name for p in SCREENS.glob("*.png"))
assert len(shots) == 60, shots[:3]
OBS = {name: json.loads((SCREENS / filename).read_text(encoding="utf-8")) for name, filename in (("", "browser-observations.json"), ("drafts", "browser-observations-drafts.json"), ("agreements", "browser-observations-agreements.json"))}
assert [len(OBS[name]["readings"]) for name in ("", "drafts", "agreements")] == [24, 18, 18], [len(OBS[name]["readings"]) for name in OBS]
STAGES = sorted({r["stage"] for name in OBS for r in OBS[name]["readings"]})
READINGS = sum(len(OBS[name]["readings"]) for name in OBS)
assert len(STAGES) == 10 and len({(name, r["stage"], *r["viewport"], r["theme"]) for name in OBS for r in OBS[name]["readings"]}) == READINGS == 60, STAGES
MEAS = c.fact(steps=OBS["agreements"]["steps"], stages=len(STAGES), shots=len(shots), readings=READINGS)
STEP = MEAS["steps"]
c.fact(browser=OBS["agreements"].get("browser"))
assert set(STEP) == {"add_line_to_card_ms", "stale_approval_to_card_ms", "approve_to_card_ms"}, STEP
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [101, 99, 2, 27, 2, 2], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
assert "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 35, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
TALLY = c.tally_folded()["tally"]
assert TALLY == values[3] == 27, TALLY
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
meta = json.loads(Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_e1800621-a438-49b4-a2ac-20384f7b7c86\metadata.json").read_text(encoding="utf-8"))
AGENT = c.fact(agent_tokens=meta["totalTokens"], agent_tool_uses=meta["totalToolUseCount"], agent_seconds=round(meta["totalDurationMs"] / 1000))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, after_next=RUN + 2, review_no=int(sched.group(3)), next_review_run=int(sched.group(5)), next_r32=131, since8=values[4], since32=values[5],
           counters=values, pg_run=73, lines=499, agent=AGENT)
T = c.fact(routes=29, staff=16, client=2, reads=11, part=3, journey_runs=len(RUNS), red_runs=2, page_defects=0, test_faults=1, screen=[1440, 820, 390],
           cap10=700, cap11=500, agreement_routes=6, agreement_writes=3, ruff_repo=285)
# --- the repair of the floor row: the «Trước đó» link of the floor of run 100 gets its time and tree back --------------------------------
k = c._line("| Sàn test |")
trust_text(c.rows[k])
LOST = "Trước đó, lượt giao diện phần một của AD-60: `app/static/influence-desk.js`"
BACK = "Trước đó, lượt 22:52 ngày 14/12/2026 trên cây sạch `" + PART1 + "` (giao diện phần một của AD-60: `app/static/influence-desk.js`"
assert c.rows[k].count(LOST) == 1 and c.rows[k].count(BACK) == 0, (c.rows[k].count(LOST), c.rows[k].count(BACK))
c.swap("| Sàn test |", LOST, BACK)
TABLE = c.fact(table_run=N["prev"] - 1)["table_run"]
# --- the sheet of AD-60 (ledger section 8): four fields grow by what this run measured, within the caps of review 12 -----------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
BEFORE = {n: len(row) for n, row in FIELDS.items()}
assert BEFORE == {"1": 256, "2": 1741, "3": 1081, "4": 1169, "5": 264, "6": 2660, "7": 773, "8": 1776, "9": 3900, "10": 4463, "11": 3117, "12": 853, "13": 427, "14": 2437, "15": 3743}, BEFORE
trust_text(FIELDS["10"], FIELDS["11"], FIELDS["14"], FIELDS["15"])  # the numbers already in the four fields stay trusted
c.brief(HEADING, "10. Acceptance criteria", f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): giao diện phần ba (hồ sơ thỏa thuận của brief đã bàn giao) có hành trình Chromium đạt: nhân viên thêm dòng thỏa thuận trên ứng viên, lập phiên bản mới từ digest đã đọc, ghi đã gửi hợp đồng rồi ghi đã ký chỉ sau khi khách duyệt bản hiện tại; người liên hệ của khách duyệt theo phiên bản và digest đang thấy, duyệt bản cũ bị từ chối rồi trang đọc lại; dòng đã ký không nhận bản mới. Chưa làm: giao diện phần bốn, năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements", f"Lượt {RUN}: `tests/browser_influence_execution.py` (ngoài bộ mặc định) ba hành trình, {ALL[1]} đạt, hành trình hồ sơ thỏa thuận đỏ trên trang cũ; `tests/browser_influence.py` chạy lại {OLD[1]} đạt; bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua: dưới sàn {SU['below']} đạt, ở `test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` (rủi ro đồng hồ thô ghi ở mục {SEC11}; tệp lượt này không đổi; riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc còn nợ); ruff đạt; không fingerprint mới.")
c.brief(HEADING, "14. Required evidence", f"Thêm lượt {RUN}: `$W/logs/AD-60k-journey-red.log`, `AD-60k-journey-1.log` đến `AD-60k-journey-3.log` (với `AD-60k-journey-2b-unpatched.log`), `AD-60k-journey-old.log`, `AD-60k-default.log`, `AD-60k-single-1.log` đến `AD-60k-single-3.log`; ảnh và ba tệp số đo ở `$W/evidence/AD-60/screens-102/`; công cụ `$W/tmp/r102.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `AD-54` để sửa gốc rủi ro đồng hồ thô của lịch sử duyệt (phép thử `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` đỏ ở lượt {RUN}: hai sự kiện cùng dấu thời gian quay lại đảo thứ tự; viết phép thử hồi quy tất định, sửa gốc, commit, chạy lại cả bộ mặc định, ghi cả hai lần), rồi lượt {N['after_next']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {TABLE}), thêm hành trình vào `tests/browser_influence_execution.py` bằng hàm `tools` của tệp ấy (hằng số mới không trùng tên hằng số sẵn có), rồi giao diện phần năm; sau đó tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Câu hỏi thiết kế còn nợ giữ nguyên: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát; ngày giờ, địa chỉ và số điện thoại trong thư vẫn bị luật kiểm đếm là số liệu.")
FIELDS2 = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
GROWN = c.fact(grown={n: len(FIELDS2[n]) - BEFORE[n] for n in FIELDS})["grown"]
assert GROWN["10"] <= T["cap10"] and GROWN["11"] <= T["cap11"] and GROWN["10"] > 0 and GROWN["11"] > 0, GROWN
# --- archive: decision, journal, measurements ---------------------------------------------------------------------------------------------------
c.decision(f"| {DAY} | Khối hồ sơ thỏa thuận trong panel thực thi của trang `#/influence` ({T['agreement_routes']} route phần ba: {T['agreement_writes']} ghi của nhân viên từ vai editor, một lần duyệt của người liên hệ của khách, hai lần đọc), đọc từ mã server của `app/influence_execution.py`: thẻ dòng nêu ứng viên, số phiên bản và digest, mẫu đơn đồng ý và digest của bản khách thấy, phí viết bằng chữ số kèm đơn vị tiền và đơn vị tính, lịch sử phiên bản, bước hợp đồng, lần duyệt còn tính; nút «Ghi đã ký» chỉ hiện sau khi khách duyệt bản hiện tại; dòng đã ký không có form và không có nút; form duyệt của khách chỉ hiện khi chưa có lần duyệt nào tính cho bản hiện tại "
           f"| Khách cần duyệt đúng bản họ đọc và cần thấy vì sao một dòng chưa ký được; nhân viên ghi hợp đồng đi từng bước như máy chủ giữ "
           f"| Một form duyệt luôn hiện (khách gửi lại lần duyệt đã có: máy chủ trả bản ghi đứng, nhưng form thừa); cho ký trước khi duyệt để máy chủ từ chối "
           f"| Trang tin máy chủ về thứ tự bước hợp đồng và về điều kiện ký; số tiền hiện nguyên văn dạng chữ số (không định dạng theo thị trường) "
           f"| Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác) |")
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Giao diện phần ba của AD-60 (`{CODE}`): khối hồ sơ thỏa thuận trong panel «Pha thực thi» của thẻ brief đã bàn giao. Nhân viên thêm dòng thỏa thuận trên ứng viên (mẫu đơn đồng ý, digest của bản khách thấy, phí, đơn vị tiền, đơn vị tính), lập phiên bản mới từ số phiên bản và digest đang thấy, ghi đã gửi hợp đồng, ghi đã ký chỉ sau khi khách duyệt bản hiện tại; người liên hệ của khách duyệt theo phiên bản và digest đang thấy. "
    f"Lượt này cũng sửa lại nối «Trước đó» của dòng «Sàn test» mà script lượt {N['prev']} làm mất giờ và cây. Hành trình Chromium của phần ba trong `tests/browser_influence_execution.py`: đỏ trên trang cũ (panel chưa có khối hồ sơ thỏa thuận); trên trang mới {T['journey_runs']} lần chạy: lần một, hành trình riêng, {FIRST[1]} đạt; {T['red_runs']} lần đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử mỗi lần: hằng số phí mới đè tên hằng số của hành trình phần một), ở lần hai và ở lần chạy lại không đổi tệp; lần bốn đạt với cả ba hành trình ({ALL[1]} đạt, {ALL[4]} s); {MEAS['stages']} màn × ba độ rộng × sáng tối, {MEAS['readings']} lần đọc tương phản đạt; hành trình brief có sẵn chạy lại {OLD[1]} đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}` (xong lúc {SUITE_AT}): {FLOOR[0]} thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, {FLOOR[3]} subtest đạt ({SECS} s): dưới sàn {FLOOR[1]} đạt, sàn giữ nguyên; lỗi ở `{REDTEST}` (nhận `['approved', 'comment']`, mong `['comment', 'approved']`: khớp rủi ro đồng hồ thô đã ghi ở mục {SEC11}; tệp lượt này không đổi, máy đang tải tiến trình của dự án khác; chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt); gốc chưa sửa. Ruff đạt trên tệp đã đổi; không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới. Lượt giữ khóa {HELD} phút: bị treo từ {STALL['stall_from']} tới {STALL['resumed']} rồi chốt ngắn; cây sạch suốt, không thao tác ghi dở. Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười bốn liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). "
    f"| `{CODE}` (trang `app/static/influence-desk.js`, `app/static/influence-desk.css`, hành trình) và commit sổ của lượt này | ba hành trình {ALL[1]} đạt, {MEAS['shots']} ảnh và ba tệp số đo ở `$W/evidence/AD-60/screens-102/`; bộ mặc định {FLOOR[0]} thu thập ({SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, {FLOOR[3]} subtest; dưới sàn {SU['below']}) trên cây `{CODE}`; `$W/logs/AD-60k-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: sửa gốc rủi ro đồng hồ thô (AD-54); lượt {N['after_next']}: giao diện phần bốn (việc của sự kiện) của trang `#/influence` |")
c.measure(f"| Ba hành trình của `tests/browser_influence_execution.py` (Chromium {OBS['agreements'].get('browser', '')}, ngoài bộ mặc định), cây `{CODE}`, lượt {AT} ngày {DAY} | {ALL[1]} đạt, 0 lỗi ({ALL[4]} s theo pytest) ở lần chạy lấy ảnh; hành trình phần ba trên trang đã commit: {RED[0]} lỗi ở bước một (panel chưa có khối hồ sơ thỏa thuận); trên trang mới {T['journey_runs']} lần chạy (lần một: hành trình riêng {FIRST[1]} đạt; lần hai: {RUNS['2'][0]} lỗi; lần ba, chạy lại không đổi tệp: {RUNS['2b-unpatched'][0]} lỗi; lần bốn: cả ba hành trình {ALL[1]} đạt). "
          f"{MEAS['stages']} màn (bốn của phần một, ba của phần hai, ba của phần ba: mới lập, đã duyệt, đã ký) × {T['screen'][0]} px, {T['screen'][1]} px, {T['screen'][2]} px × sáng và tối: {MEAS['readings']} lần đọc tương phản, 0 lỗi, tràn ngang 0, animation đang chạy 0; {MEAS['shots']} ảnh. Thời gian từ bấm tới thẻ đổi (ms, dữ liệu tổng hợp, phần ba): thêm dòng {STEP['add_line_to_card_ms']}, duyệt bản cũ tới lúc đọc lại {STEP['stale_approval_to_card_ms']}, duyệt {STEP['approve_to_card_ms']} |")
c.measure(f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`, lượt {AT} ngày {DAY} | {OLD[1]} đạt ({OLD[4]} s): thẻ brief đã bàn giao vẫn không đưa nút nào cho tới khi panel thực thi được mở |")
c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua): dưới sàn {SU['below']} đạt, sàn giữ nguyên. Phép thử đỏ: `{REDTEST}` ở tệp lượt này không đổi (nhận `['approved', 'comment']`, mong `['comment', 'approved']`; rủi ro đồng hồ thô ở mục {SEC11}, mở từ lúc ghi ở dòng đó); chạy riêng {SOL['solo_runs']} lần sau đó: {SOL['solo_passed']} đạt ({SSECS['s1']} s, {SSECS['s2']} s, {SSECS['s3']} s) |")
# --- the ledger: section 7, section 0, floors, next work, checkpoint --------------------------------------------------------------------------
row60 = c.rows[c._line(f"| {ITEM} |")]
TAIL60 = re.search(r"giao diện phần một ở `" + PART1 + r"`, phần hai ở `" + PART2 + r"` \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}: khối bản thảo trong panel thực thi, hai hành trình Chromium 2 đạt\); còn giao diện phần ba đến năm, tài liệu và đóng L3 \| IN_PROGRESS \|$", row60)
assert TAIL60, row60[-260:]
c.swap(f"| {ITEM} |", TAIL60.group(0), f"giao diện phần một ở `{PART1}`, phần hai ở `{PART2}`, phần ba ở `{CODE}` (lượt {AT} ngày {DAY}: khối hồ sơ thỏa thuận trong panel thực thi, ba hành trình Chromium {ALL[1]} đạt); còn giao diện phần bốn, năm, tài liệu và đóng L3 | IN_PROGRESS |")
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt 100 và lượt 101 \(lượt 101 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 100 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười ba liên tiếp báo hoạt động trở lại", lich)
assert ACTIVE
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {CHECKDAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ mười bốn liên tiếp báo hoạt động trở lại"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "một trăm hai" and words(values[1] + 1) == "một trăm"
# The head of the floor row is demoted: the new text ENDS with the whole earlier head (time and tree included).
assert c.rows[k].count(LOST) == 0 and c.rows[k].count(BACK) == 1
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `" + PART2 + r"` \(", c.rows[k])
assert HEADM and c.rows[k].count(HEADM.group(0)) == 1, HEADM
EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch `{CODE}` (giao diện phần ba của AD-60: `app/static/influence-desk.js`, `app/static/influence-desk.css` và tệp hành trình `tests/browser_influence_execution.py` mà bộ mặc định không thu thập (AD-38); lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`): "
       f"{FLOOR[0]} phép thử thu thập, {SU['suite_passed']} đạt, {SU['suite_skipped']} bỏ qua, {SU['suite_failed']} lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s): dưới sàn {FLOOR[1]} đạt, sàn giữ nguyên; lỗi ở `{REDTEST}` (thứ tự hai sự kiện cùng dấu thời gian: rủi ro đồng hồ thô ở mục {SEC11}, đã gặp lần hai; tệp lượt {RUN} không đổi; chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc chưa sửa). " + EARLIER)
assert c.rows[k].count(EARLIER) == 1 and c.rows[k].count(BACK) == 1 and c.rows[k].index(EARLIER) < c.rows[k].index(BACK)
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KT = re.search(r"lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `" + PART2 + "`", kt)
assert KT and kt.count(KT.group(0)) == 1
c.swap("| Kiểm thử |", KT.group(0), f"lần đạt sàn gần nhất: {KT.group(0)}; lượt {SUITE_AT} ngày {DAY} trên cây `{CODE}`: {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, {FLOOR[3]} subtest đạt, dưới sàn {SU['below']} đạt (lỗi ở `{REDTEST}`, tệp lượt {RUN} không đổi, riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc còn nợ)")
RISKROW = c.rows[c._line("| Trên máy có đồng hồ thô")]
trust_text(RISKROW)
assert RISKROW.count("(đã gặp một lần ở lượt 01:19)") == 1, RISKROW[-160:]
c.swap("| Trên máy có đồng hồ thô", "(đã gặp một lần ở lượt 01:19)", f"(đã gặp hai lần: lượt 01:19 ngày 12/12/2026 và lượt {RUN}, {SUITE_AT} ngày {DAY} trên cây `{CODE}`, khi máy còn tải; lần sau chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; sửa gốc ở lượt {N['next_run']})")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Giao diện phần ba của hạng mục ở `{CODE}`: khối hồ sơ thỏa thuận trong panel «Pha thực thi» của thẻ brief đã bàn giao (thêm dòng trên ứng viên, lập phiên bản từ digest đã đọc, gửi hợp đồng, ký sau lần duyệt của khách; người liên hệ của khách duyệt theo phiên bản và digest đang thấy). Lượt này sửa lại nối «Trước đó» của dòng «Sàn test». "
    f"Hành trình Chromium của phần ba đỏ trên trang cũ; trên trang mới {T['journey_runs']} lần chạy (lần một: hành trình riêng {FIRST[1]} đạt; hai lần đỏ: {T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử mỗi lần; lần bốn: ba hành trình {ALL[1]} đạt); hành trình brief có sẵn chạy lại {OLD[1]} đạt. "
    f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua: dưới sàn {SU['below']} đạt (lỗi ở `test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]`, rủi ro đồng hồ thô ở mục {SEC11}; tệp lượt này không đổi; chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc còn nợ); ruff đạt trên tệp đã đổi. Lượt bị treo khi giữ khóa (từ {STALL['stall_from']} tới {STALL['resumed']}), tiếp lại rồi chốt ngắn; cây sạch, không thao tác ghi dở. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười bốn liên tiếp |"))
DL = "| Hạng mục đang làm |"
DONE1 = re.search(r"giao diện phần một \(ứng viên\) ở `" + PART1 + r"`, phần hai \(bản thảo\) ở `" + PART2 + r"` từ lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}; còn giao diện phần ba đến năm,", c.rows[c._line(DL)])
assert DONE1
c.swap(DL, DONE1.group(0), f"giao diện phần một (ứng viên) ở `{PART1}`, phần hai (bản thảo) ở `{PART2}`, phần ba (hồ sơ thỏa thuận) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần bốn, năm,")
NEXT_OLD = f"Việc kế: lượt {RUN} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence`"
NEXT_NEW = f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-54` để sửa gốc rủi ro đồng hồ thô (phép thử `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]`), rồi lượt {N['after_next']} dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence`"
c.swap(DL, NEXT_OLD, NEXT_NEW)
c.swap(DL, "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi các phần bốn, năm, tài liệu", "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi giao diện phần năm, tài liệu")
VK = "| Việc kế |"
c.swap(VK, NEXT_OLD, NEXT_NEW)
c.swap(VK, f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{PART1}`, phần hai ở `{PART2}`), rồi giao diện phần bốn, năm (mã phần một ở `7f27941`",
       f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{PART1}`, phần hai ở `{PART2}`, phần ba ở `{CODE}`), rồi giao diện phần năm (mã phần một ở `7f27941`")
L101 = dict(line.split("=", 1) for line in (EVIDENCE / "labels-101.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
trust_text(c.rows[c._line("| Kế tiếp |")])
c.tail("| Kế tiếp |", f"; Lượt {N['prev']} ({L101['AT']}): giao diện phần hai của AD-60 (bản thảo: thêm, lập phiên bản theo digest, kiểm phạm vi, đánh dấu đã kiểm; hai hành trình Chromium 2 đạt, `{PART2}`)",
       f"; Lượt {N['prev']} ({L101['AT']}): giao diện phần hai của AD-60 (bản thảo: thêm, lập phiên bản theo digest, kiểm phạm vi, đánh dấu đã kiểm; hai hành trình Chromium 2 đạt, `{PART2}`); Lượt {RUN} ({AT}): giao diện phần ba của AD-60 (hồ sơ thỏa thuận: thêm dòng trên ứng viên, lập phiên bản theo digest, khách duyệt theo phiên bản và digest, gửi hợp đồng rồi ký sau lần duyệt; ba hành trình Chromium {ALL[1]} đạt, `{CODE}`; nối «Trước đó» của «Sàn test» sửa lại; bộ mặc định dưới sàn {SU['below']} lỗi ở `test_review_lifecycle.py` (rủi ro đồng hồ thô đã ghi ở mục {SEC11}, gốc còn nợ); lượt treo từ {STALL['stall_from']} tới {STALL['resumed']} rồi chốt ngắn)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
assert CP.count("(1) TRƯỚC khi vẽ mỗi phần:") == 1 and CP.count("(2) mỗi phần:") == 1 and CP.count("Việc ưu tiên:") == 1
b2 = CP.index("(2) mỗi phần:")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-54` và sửa gốc rủi ro đồng hồ thô của lịch sử duyệt (phép thử `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` đỏ ở lượt {RUN} lúc {SUITE_AT}: hai sự kiện cùng dấu thời gian quay lại đảo thứ tự, rủi ro ghi ở mục {SEC11}; đọc phiếu `AD-54` và mã lịch sử duyệt trước, viết phép thử hồi quy tất định ghim đồng hồ và mã, sửa gốc, chạy phép thử trên SQLite và PostgreSQL lab, fingerprint mới vì đổi `app/`, commit, chạy lại cả bộ mặc định, ghi cả hai lần chạy), rồi lượt {N['after_next']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`, `influence_versions=[1, 2, 3, 4, 5, 6]`; giao diện phần một ở `{PART1}`, phần hai ở `{PART2}`, phần ba ở `{CODE}`) và dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt 100; mẫu: `$W/tmp/r102.py` cho lượt thêm một phần trang và sửa một dòng sổ, `$W/tmp/r101.py`, `$W/tmp/r100.py`). "
    f"Thứ tự: (0) Bài học lượt 98 giữ hiệu lực: đọc `date` ngay sau khi lấy khóa, sau mỗi bước và ngay khi một tác tử chạy nền trả lời; khóa tới sáu mươi phút mà còn việc thì dừng ở trạng thái nhất quán (một phần trang một lượt là đủ tiến triển). Một lượt bị treo khi giữ khóa mà tiếp lại được (lượt {RUN}: treo từ {STALL['stall_from']} tới {STALL['resumed']}) thì chốt ngắn theo số đo thật rồi nhả khóa, không mở việc mới. "
    f"(1) TRƯỚC khi vẽ mỗi phần: đọc route của phần đó ở `app/influence_execution.py` (bảng đủ ở lưu trữ phần B), thêm hành trình vào `tests/browser_influence_execution.py` bằng hàm `tools` của tệp ấy (mẫu của phần ba: `confirm`, `reveal`; hằng số mới của hành trình không trùng tên hằng số sẵn có trong tệp: lỗi của lượt {RUN}), viết bước mới, chạy đỏ trên trang cũ rồi vẽ; chỉ chạy lại sau khi script vá thoát 0 (script vá từ chối ghi thì tệp chưa đổi); khẳng định về khối trong panel đặt sau khi panel mở và sau phép thử chờ nạp; chữ trong `<details>` đóng đọc bằng `text_content` (lỗi của lượt 101); nút nằm trong `<details>` đóng không được tính là đang hiện khi trả tiêu điểm (lỗi của lượt 100). "
)
REST = CP[b2:]
SCHEDOLD = f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {N['prev'] - 1} và lượt {N['prev']} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
assert REST.count(SCHEDOLD) == 1
REST = REST.replace(SCHEDOLD, f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {N['prev']} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới.")
CLOSE_OLD = "chạy `--dry` và đọc bản xem trước rồi mới ghi;"
assert REST.count(CLOSE_OLD) == 1
REST = REST.replace(CLOSE_OLD, "chạy `--dry`, in mọi chỗ đổi của mọi dòng bị đổi (kể cả dòng «Sàn test») rồi đọc hết bản xem trước rồi mới ghi (lỗi của lượt 101: nối «Trước đó» mất giờ và cây, chỉ bị spot check bắt sau commit);")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Khi hạ đầu sàn cũ của dòng «Sàn test» xuống nối «Trước đó», chữ mới phải kết thúc bằng NGUYÊN đầu cũ («Trước đó, lượt <giờ> ngày <ngày> trên cây sạch `<cây>` («): lượt {N['prev']} thay cả đầu cũ và kết thúc bằng «Trước đó, lượt », nên nối của sàn trước mất giờ và cây; chỉ spot check sau commit bắt được, lượt {RUN} sửa lại. Mọi dòng bị đổi phải được in ra và đọc TRƯỚC khi ghi, không chỉ những dòng dài. Trong một tệp nhiều hành trình, hằng số mới không được trùng tên hằng số sẵn có (lượt {RUN}: phí của phần ba đè tên phí của phần một); và chỉ chạy lại khi script vá thoát 0. Một lượt bị treo khi giữ khóa (lượt {RUN}: tiếp lại sau hơn hai tiếng) thì chốt ngắn theo số đo thật rồi nhả khóa; một phép thử đỏ ở tệp lượt không đụng tới được ghi là dưới sàn, không chạy lại để lấy xanh. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "page part three (no Python change), one repaired link, default suite below the floor by one (known coarse-clock risk), stalled turn, short close", "code": CODE, "prev": PREV, "page1": PART1, "page2": PART2,
             "lock": LOCKFULL.group(2), "lock_day": LOCKDAY, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "failed": FAILED, "solo": SOLO, "suite_at": SUITE_AT, "stall": STALL, "lock_minutes": HELD, "floor": FLOOR, "journey": {"red": RED, "first": FIRST, "all": ALL, "old": OLD, "runs": RUNS},
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "files": sorted(FILES), "steps": STEP, "shots": len(shots),
             "readings": MEAS["readings"], "grown": GROWN, "sheet_before": BEFORE, "facts": T, "stages": STAGES}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")

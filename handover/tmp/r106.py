"""Run 106 (AD-60m, item AD-60): the design question of a wrong declared figure is decided (a declared outcome is never edited; it will
be withdrawn and declared again: a decision row in archive part B, the requirement in field 8 of the sheet before any code), and page
part five (measured outcomes) of #/influence is committed on its own before this script runs; its Chromium journey was red on the old
page, then green; the four earlier journeys and the brief journey pass on the new page. The default suite ran once, on the clean tree
of the item commit (the floor keeps its numbers: no Python changed).
Six fields of the AD-60 sheet grow (6, 8, 10, 11, 14, 15; growth of field 10 <= 700 and of field 11 <= 500 characters); the section 7
row and the MKT-14 risk row of section 11 get the page commit; the dashboard keeps its numbers; the counters, the schedule, the
head of the floor row (the earlier head demoted behind the whole «Trước đó» link), the head of «Kiểm thử», «Lượt trước»,
«Hạng mục đang làm» (the doubled «đang làm» of its opening removed: found by the full read), «Việc kế», «Kế tiếp» and the checkpoint
are updated. The archive gains a decision row, the journal row and two measurement rows; one lesson is added.
Usage: r106.py <repo> <W> [--dry] [--provisional]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a marked placeholder of the suite log while the suite still runs
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402
from run_docs_lib import summary_of  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-60m", "fbe74e9", "0a26104", "AD-60"
FILES = ["app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence_execution.py"]
EVIDENCE = W / "evidence" / "AD-60"
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
c = Closing(repo, W, DRY, "r106")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
DUP = "dựng giao diện phần bốn dựng giao diện phần bốn"
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"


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


def comma(value):
    return value.replace(".", ",")


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def end_hour(name):
    """The hour a suite log ends («suite end HH:MM:SS», its last line)."""
    last = c.log(name).rstrip().split("\n")[-1]
    found = re.search(r"^suite end (\d\d:\d\d):\d\d$", last)
    assert found, last
    return c.fact(**{name + "_end": found.group(1)})[name + "_end"]


# --- facts: Git, the lock, the model, the automation, the fingerprint, the journeys, the suite ---------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})
assert all(f.startswith("app/static/") or f.startswith("tests/browser_") for f in FILES), FILES  # nothing that the fingerprint covers
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y") and datetime.fromtimestamp((W / "logs" / f"{PREFIX}-automation.log").stat().st_mtime).strftime("%Y-%m-%d") == LOCKDAY, DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60l-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 90, GAP
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))
assert FPN["fingerprint_count"] == 214 and FPN["fingerprints"] == ["259476d9cfb0"], FPN
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check.out")


def journey(name):
    """The verdict of one journey log (pytest -q; a red log has no «passed»): exit code, line, seconds, passed, failed, skipped."""

    def count(word):
        return int((re.search(rf"(\d+) {word}", line) or re.search(r"(0) nothing", "0 nothing")).group(1))

    text = c.log(name)
    line, secs = summary_of(text)
    key = name.replace("-", "_")
    return c.fact(**{key: {"exit": int(re.search(r"pytest exit=(\d+)", text).group(1)), "line": line, "seconds": comma(secs), "passed": count("passed"), "failed": count("failed"), "skipped": count("skipped")}})[key]


RED, GREEN, ALL, BRIEF = (journey(f"{PREFIX}-{name}.log") for name in ("journey-red-1", "journey-1", "journeys-all-1", "journey-brief"))
assert RED["failed"] == 1 and RED["exit"] == 1 and "Locator expected to contain text 'Chưa có kết quả đo nào.'" in c.log(f"{PREFIX}-journey-red-1.log"), RED  # red on the old page
assert GREEN["passed"] == 1 and GREEN["exit"] == 0 and ALL["passed"] == 5 and ALL["exit"] == 0 and BRIEF["passed"] == 1 and BRIEF["exit"] == 0, (GREEN, ALL, BRIEF)
assert GREEN["failed"] == ALL["failed"] == BRIEF["failed"] == 0 and "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
SETUP = c.log(f"{PREFIX}-journey-red-0-setup-error.log")
SETUP_N = c.fact(setup_errors=int(re.search(r"(\d+) error in", SETUP).group(1)), reason_min=1, reason_max=240)
assert "pytest exit=1" in SETUP and "'str' object has no attribute 'post'" in SETUP and "1 error in" in SETUP, SETUP[-300:]
SCREENS = EVIDENCE / "screens-106"
OBS = json.loads((SCREENS / "browser-observations-outcomes.json").read_text(encoding="utf-8"))
STEPS = c.fact(steps=OBS["steps"])["steps"]
WIDTHS = [int(v[0]) for v in OBS["viewports"]]  # the order of the file: wide, medium, narrow
STAGES = sorted({r["stage"] for r in OBS["readings"]})
assert WIDTHS == [1440, 820, 390] and OBS["themes"] == ["light", "dark"] and OBS["synthetic"] is True and STAGES == ["outcome-declared", "outcome-reconciled"], (WIDTHS, STAGES)
READING = c.fact(reading={
    "count": len(OBS["readings"]), "pictures": len(list(SCREENS.glob("*.png"))), "files": len(list(SCREENS.glob("browser-observations*.json"))), "browser": OBS["browser"], "widths": WIDTHS,
    "ratios": {mode: round(min(r["minimum_ratio"] for r in OBS["readings"] if r["theme"] == mode), 2) for mode in OBS["themes"]}})["reading"]
assert READING["pictures"] == 84 and READING["files"] == 5 and READING["count"] == 12, READING
assert all(r["contrast_failures"] == 0 and r["unresolved"] == 0 and r["running_motion"] == 0 and r["reflow"] for r in OBS["readings"]), READING
assert {(r["stage"], tuple(r["viewport"]), r["theme"]) for r in OBS["readings"]} == {(s, tuple(v), t) for s in STAGES for v in OBS["viewports"] for t in OBS["themes"]}, "every stage at every width in both themes, once"
assert sorted(STEPS) == sorted(["add_outcome_to_card_ms", "reconcile_to_card_ms", "stale_reconcile_to_card_ms"]), STEPS


def ratio(value):
    """A ratio with two decimals and a comma, as the facts register it."""
    return f"{value:.2f}".replace(".", ",")


DT = c.log(DLOG)
A = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and A["exit"] == 0 and "failed" not in A["line"], DT.split("\n")[0]
FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
assert FLOOR == [1234, 759, 475, 43], FLOOR
SUITE_AT = end_hour(DLOG)
SECS = c.fact(secs={"suite": comma(str(A["seconds"])), "red": comma(str(RED["seconds"])), "green": comma(str(GREEN["seconds"])), "all": comma(str(ALL["seconds"])), "brief": comma(str(BRIEF["seconds"]))})["secs"]
# --- the read-only agent -------------------------------------------------------------------------------------------------------------------
WRAPPED = (W / "tmp" / "r106-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (W / "tmp" / "r106-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "G. THE OWED DESIGN QUESTION" in REPORT, (REPORT[:60], len(WRAPPED))
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [105, 103, 2, 27, 6, 6], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
assert "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, next_next_run=RUN + 2, next_review_run=int(sched.group(5)), next_r32=131, counters=values, lines=len(WRAPPED),
           fields=15, ordinal="mười tám")
assert words(RUN) == "một trăm sáu" and words(values[1] + 1) == "một trăm bốn"
# --- section 8: six fields of the AD-60 sheet grow --------------------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)] and len(BEFORE_LEN) == N["fields"]
trust_text(*(c.rows[i] for i in range(start, end)))
WHAT = ("nhân viên ghi kết quả đo về một ứng viên hoặc bản thảo của brief với địa chỉ bài đăng, ngày đăng, bốn số, nguồn số liệu và ngày của nguồn; "
        "tổng «đã đối soát» và «đã khai» do máy chủ tính lúc đọc; chọn tệp biên lai thì trang điền mã SHA-256 của tệp rồi đối soát một lần theo phiên bản đã đọc; "
        "đối soát từ trang còn giữ phiên bản cũ bị từ chối rồi kết quả được đọc lại; người liên hệ của khách chỉ đọc")
c.fact(sha_bits=256)  # the digest the page computes of a receipt file
LEFT = "Chưa làm: mã của lối rút lại một kết quả đã khai và nút «Rút lại» của trang, tài liệu module và đóng L3."
c.brief(HEADING, "6. Scope", f"Quyết định lượt {AT} ngày {DAY} cho phần đo lường (câu hỏi còn nợ từ lượt 97; lưu trữ phần B): một kết quả đã khai không sửa mà rút lại rồi khai lại; mã của lối rút lại cần migration v7 của dòng influence, làm sau khi tài liệu module xong.")
c.brief(HEADING, "8. Functional requirements", "Thêm ở lượt 106, trước khi viết mã: nhân viên rút lại một kết quả đang `declared` theo phiên bản đã đọc, kèm lý do dài 1 đến 240 ký tự; trạng thái thành `withdrawn`; kết quả đã rút lại không vào tổng «đã đối soát» lẫn «đã khai» nhưng vẫn đọc được; rút lại lần hai, rút lại kết quả đã đối soát hoặc rút lại với phiên bản cũ trả 409; mỗi lần rút lại để lại đúng một sự kiện audit.")
c.brief(HEADING, "10. Acceptance criteria", f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): giao diện phần năm (đo lường kết quả của brief đã bàn giao) có hành trình Chromium đạt: {WHAT}. {LEFT}")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: `tests/browser_influence_execution.py` (ngoài bộ mặc định) năm hành trình, {ALL['passed']} đạt ở lần chạy lấy ảnh, hành trình đo lường đỏ trên trang cũ (một lần chạy trước đó lỗi dựng fixture: thiếu `indirect=True`, không phải bằng chứng đỏ); `tests/browser_influence.py` chạy lại {BRIEF['passed']} đạt; "
        f"bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số; ruff đạt trên tệp hành trình; không có fingerprint mới (tệp dưới `app/static`).")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60m-journey-red-0-setup-error.log` (thiếu `indirect=True`: lỗi dựng fixture), `AD-60m-journey-red-1.log` (đỏ trên trang cũ), `AD-60m-journey-1.log`, `AD-60m-journeys-all-1.log`, `AD-60m-journey-brief.log`, `AD-60m-default.log`; "
        f"{READING['pictures']} ảnh và {READING['files']} tệp số đo ở `$W/evidence/AD-60/screens-106/`; công cụ `$W/tmp/r106.py`, `r106_patch_test.py`, `r106_patch_test2.py`, `r106_patch_page.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: lượt {N['next_run']} mở bằng review 8 lần thứ {sched.group(4)} rồi lấy khóa bằng mã `{ITEM}` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có; "
        f"lượt {N['next_next_run']}: mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8) rồi nút «Rút lại» của trang, thêm bước vào hành trình đo lường; sau đó đóng ở mức L3 trong lab. "
        f"Giới hạn mang theo: trang chưa rút lại được kết quả đã khai; chưa có API liệt kê nhân viên của tenant cho editor.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
# --- section 7 and section 11 --------------------------------------------------------------------------------------------------------------
TAIL60 = "; còn giao diện phần năm, tài liệu và đóng L3 | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith("bốn hành trình Chromium 4 đạt)" + TAIL60), c.rows[c._line(f"| {ITEM} |")][-200:]
c.swap(f"| {ITEM} |", "bốn hành trình Chromium 4 đạt)" + TAIL60,
       f"bốn hành trình Chromium 4 đạt), phần năm ở `{CODE}` (lượt {AT} ngày {DAY}: khối đo lường kết quả trong panel thực thi, năm hành trình Chromium {ALL['passed']} đạt); còn mã lối rút lại và nút «Rút lại», tài liệu và đóng L3 | IN_PROGRESS |")
RISK_OLD = "giao diện phần một, hai, ba và bốn của trang `#/influence` ở `152d649`, `1843293`, `68762f4` và `e7c2ee0` (trang đọc các phần đã có mã, từ phần ứng viên đến phần việc của sự kiện)"
risk_rows = [i for i, r in enumerate(c.rows) if r.startswith("| MKT-14 ở sandbox (AD-09")]
assert len(risk_rows) == 1 and c.rows[risk_rows[0]].count(RISK_OLD) == 1, risk_rows
c.swap(c.rows[risk_rows[0]][:24], RISK_OLD, f"giao diện phần một đến phần năm của trang `#/influence` ở `152d649`, `1843293`, `68762f4`, `e7c2ee0` và `{CODE}` (trang đọc cả năm phần đã có mã)")
# --- archive: decision, journal and two measurements ------------------------------------------------------------------------------------
c.decision(
    f"| {DAY} | AD-60: xử lý một kết quả đo đã khai mà số bị sai thế nào (câu hỏi còn nợ từ lượt viết mã phần năm, trả lời trước khi vẽ giao diện phần năm) | "
    "Cơ sở dữ liệu ghim «khai giữ bài đăng, số liệu, nguồn, tác giả»: quyền UPDATE chỉ sáu cột (trạng thái, digest biên lai, giờ và người đối soát, phiên bản, giờ sửa) và trigger `influence_outcome_fixed` từ chối mọi thay đổi khác, "
    "các phép thử âm đang ghim điều đó; không có đường nào thì một số khai sai nằm mãi trong tổng «đã khai» | "
    "Sửa tại chỗ số đã khai: trái luật ghim ở cơ sở dữ liệu, phải nới phép thử âm và làm mất bản khai đầu; không làm gì: tổng sai vĩnh viễn | "
    "Một kết quả đã đối soát vẫn không có đường sửa (thuộc chủ dự án nếu cần); migration v7 phải nới CHECK của trạng thái và thêm một chuyển trạng thái; lượt viết mã phải cập nhật phép thử khởi động của dòng influence | "
    f"Vòng tự động (quyết định kỹ thuật ở lượt {RUN}, phiếu ghi trước mã; mã ở lượt sau) |")
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Giao diện phần năm (đo lường kết quả của brief đã bàn giao) của trang `#/influence` ở `{CODE}`: khối thứ năm trong panel thực thi — {WHAT}. "
    f"Hành trình Chromium `test_staff_declare_outcomes_and_reconcile_one_with_a_receipt_from_the_page` đỏ trên trang cũ ({RED['failed']} lỗi: khối chưa có), xanh trên trang mới ({GREEN['passed']} đạt, {SECS['green']} s); một lần chạy trước đó lỗi dựng fixture do thiếu `indirect=True` ({SETUP_N['setup_errors']} lỗi, không phải bằng chứng đỏ); "
    f"cả năm hành trình của tệp {ALL['passed']} đạt ({SECS['all']} s), hành trình brief chạy lại {BRIEF['passed']} đạt ({SECS['brief']} s). "
    f"Ảnh: {READING['pictures']} tệp của năm hành trình ở {READING['widths'][0]} px, {READING['widths'][1]} px và {READING['widths'][2]} px, sáng và tối, bằng bàn phím, trong đó {READING['count']} tệp của hành trình này (hai trạng thái: «đã khai» và «đã đối soát»); "
    f"tỷ lệ tương phản thấp nhất của hành trình này {ratio(READING['ratios']['light'])} (sáng) và {ratio(READING['ratios']['dark'])} (tối); nhấn-đến-thẻ {STEPS['add_outcome_to_card_ms']} / {STEPS['reconcile_to_card_ms']} / {STEPS['stale_reconcile_to_card_ms']} ms (ghi kết quả, đối soát, đối soát bị từ chối), trình duyệt `{READING['browser']}`. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({SECS['suite']} s); sàn không đổi số; không có fingerprint mới. "
    f"Quyết câu hỏi thiết kế còn nợ (dòng quyết định của lượt này ở phần B): một kết quả đã khai không sửa mà rút lại rồi khai lại; yêu cầu ghi ở trường 8 của phiếu trước mã; mã của lối rút lại ở lượt sau tài liệu module. "
    f"Sửa cách diễn đạt «đang làm … đang làm» ở đầu dòng «Hạng mục đang làm» (bản đọc trọn sổ của lượt này bắt được). Sổ do một tác tử chỉ đọc đọc trọn ({N['lines']} dòng bọc); phiên chính không đọc trọn sổ, đối chiếu bằng delta và đọc từng dòng cần sửa. "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt; lượt thứ {N['ordinal']} liên tiếp báo hoạt động trở lại, mở {GAP} phút sau khi lượt {N['prev']} nhả khóa. "
    f"| `{CODE}` (`app/static/influence-desk.js`, `app/static/influence-desk.css`, `tests/browser_influence_execution.py`) và commit sổ của lượt này | năm hành trình {ALL['passed']} đạt; hành trình brief {BRIEF['passed']} đạt; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-60m-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: review 8 lần thứ {sched.group(4)} rồi tài liệu module của năm phần |")
c.measure(f"| Hành trình Chromium của giao diện phần năm (AD-60), cây `{CODE}` | một hành trình đỏ trên trang cũ ({RED['failed']} lỗi, {SECS['red']} s); một lần chạy lỗi dựng fixture do thiếu `indirect=True` ({SETUP_N['setup_errors']} lỗi: phép thử nhận chữ «sqlite» thay vì fixture); xanh trên trang mới ({GREEN['passed']} đạt, {SECS['green']} s); cả năm hành trình của tệp: {ALL['passed']} đạt ({SECS['all']} s); hành trình brief: {BRIEF['passed']} đạt ({SECS['brief']} s); "
          f"{READING['pictures']} ảnh của năm hành trình, {READING['count']} lần đọc tương phản của hành trình đo lường, không lỗi tương phản, không phép đo nào bỏ ngỏ; nhấn-đến-thẻ ghi kết quả {STEPS['add_outcome_to_card_ms']} ms, đối soát {STEPS['reconcile_to_card_ms']} ms, đối soát bị từ chối {STEPS['stale_reconcile_to_card_ms']} ms |")
c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS['suite']} s); sàn không đổi số |")
# --- section 0: counters, schedule, floor head, test head, previous run, current work, next work, checkpoint ---------------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt \d+ và lượt 105 \(lượt 105 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 104 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười bảy liên tiếp", lich)
assert ACTIVE, lich[-900:]
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"),
        ("Một trăm năm lượt định kỳ có khóa tính đến lượt này; trong đó một trăm ba lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `e7c2ee0` \(", c.rows[k])
assert HEADM and c.rows[k].count(HEADM.group(0)) == 1, HEADM
EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch `{CODE}` (giao diện phần năm của {ITEM}: `app/static/influence-desk.js`, `app/static/influence-desk.css` và tệp hành trình `tests/browser_influence_execution.py` mà bộ mặc định không thu thập (AD-38); "
                                      f"lượt này không đổi tệp mã Python dưới `app/` ngoài `app/static` hay `migrations/`): {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS['suite']} s); sàn không đổi số. " + EARLIER)
assert c.rows[k].count(EARLIER) == 1
KHEAD3 = re.search(r"\(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, sàn không đổi số;", c.rows[c._line("| Kiểm thử |")])
assert KHEAD3 and KHEAD3.group(3) == "e7c2ee0", KHEAD3 and KHEAD3.groups()
c.swap("| Kiểm thử |", KHEAD3.group(0), f"(lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`, sàn không đổi số; lượt {KHEAD3.group(1)} ngày {KHEAD3.group(2)} trên cây `{KHEAD3.group(3)}`: sàn không đổi số;")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Quyết câu hỏi thiết kế còn nợ: một kết quả đo đã khai không sửa mà rút lại rồi khai lại (dòng quyết định ở lưu trữ phần B; yêu cầu ghi ở trường 8 của phiếu trước mã; mã ở lượt sau). "
    f"Giao diện phần năm (đo lường kết quả của brief đã bàn giao) của trang `#/influence` ở `{CODE}`: khối thứ năm trong panel thực thi — {WHAT}. "
    f"Hành trình Chromium đỏ trên trang cũ, xanh trên trang mới (một lần chạy trước đó lỗi dựng fixture); cả năm hành trình của tệp {ALL['passed']} đạt, hành trình brief chạy lại {BRIEF['passed']} đạt; {READING['pictures']} ảnh của năm hành trình ở ba bề rộng, sáng và tối, bằng bàn phím. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt; sàn không đổi số; ruff đạt; không có fingerprint mới. "
    f"Sửa cách diễn đạt ở đầu dòng «Hạng mục đang làm». Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp. |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
assert sum(r.count(DUP) for r in c.rows) == 0, "the doubled phrase repaired at run 105 is back"
c.swap(HD, "| Hạng mục đang làm | `AD-60` đang làm (IN_PROGRESS;", "| Hạng mục đang làm | `AD-60` (IN_PROGRESS;")
c.swap(HD, "phần bốn (việc của sự kiện) ở `e7c2ee0` từ lượt 04:54 ngày 15/12/2026; còn giao diện phần năm, tài liệu",
       f"phần bốn (việc của sự kiện) ở `e7c2ee0` từ lượt 04:54 ngày 15/12/2026, phần năm (đo lường) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn mã của lối rút lại, nút «Rút lại» của trang, tài liệu")
NEXT_RUN = N["next_run"]
c.swap(HD, "Việc kế: lượt 106 lấy khóa bằng mã `AD-60` và dựng giao diện phần năm (đo lường kết quả; quyết câu hỏi thiết kế còn nợ về sửa một số khai trước khi vẽ) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. `AD-35`",
       f"Việc kế: lượt {NEXT_RUN} mở bằng review 8 lần thứ {sched.group(4)} rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có; câu hỏi số khai sai đã quyết ở lượt {RUN} (lưu trữ phần B: rút lại rồi khai lại); lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang `#/influence` (quyết định của lượt 100; thứ tự của review 8 lần thứ 12); rồi đóng AD-60 ở mức L3 trong lab. `AD-35`")
c.swap(VK, "Việc kế: lượt 106 lấy khóa bằng mã `AD-60` và dựng giao diện phần năm (đo lường kết quả; quyết câu hỏi thiết kế còn nợ về sửa một số khai trước khi vẽ) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`, phần bốn ở `e7c2ee0`); sau phần năm, với mã của năm phần (phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`), tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab",
       f"Việc kế: lượt {NEXT_RUN} mở bằng review 8 lần thứ {sched.group(4)} rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (mã của năm phần: phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`; giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`, phần bốn ở `e7c2ee0`, phần năm ở `{CODE}`; câu hỏi số khai sai đã quyết ở lượt {RUN} ở lưu trữ phần B: rút lại rồi khai lại); "
       f"lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang; sau đó đóng `AD-60` ở mức L3 trong lab")
KE = "| Kế tiếp |"
KE_OLD = "sửa hai dòng bị lặp chữ từ lượt 104 |"
assert c.rows[c._line(KE)].count(KE_OLD) == 1 and c.rows[c._line(KE)].endswith(KE_OLD)
c.swap(KE, KE_OLD, f"sửa hai dòng bị lặp chữ từ lượt 104; Lượt {RUN} ({AT}): quyết câu hỏi số khai sai (rút lại rồi khai lại; lưu trữ phần B, yêu cầu ở trường 8 trước mã), giao diện phần năm (đo lường) của AD-60 (`{CODE}`): hành trình đỏ trên trang cũ rồi năm hành trình {ALL['passed']} đạt, hành trình brief {BRIEF['passed']} đạt, bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số |")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        ("Việc ưu tiên: lượt 106 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;", f"Việc ưu tiên: lượt {NEXT_RUN} mở bằng review 8 lần thứ {sched.group(4)} (viết theo số của script; mô hình `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục, `$W/tmp/r91.py` cho lượt chỉ có tài liệu) rồi lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;"),
        ("phần ba ở `68762f4`, phần bốn ở `e7c2ee0`) và dựng giao diện phần năm (đo lường kết quả) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt 100; mẫu: `$W/tmp/r102.py`",
         f"phần ba ở `68762f4`, phần bốn ở `e7c2ee0`, phần năm ở `{CODE}`) và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có; lượt sau nữa: mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence) và nút «Rút lại» của trang `#/influence` (quyết định của lượt 100 và của lượt {RUN} ở lưu trữ phần B; mẫu: `$W/tmp/r97.py` cho mã của một phần có migration, `$W/tmp/r102.py`"),
        ("`$W/tmp/r105.py` cho lượt thêm một phần trang, sửa hai dòng bị lặp chữ và cập nhật dòng rủi ro, `$W/tmp/r101.py`",
         "`$W/tmp/r105.py` cho lượt thêm một phần trang, sửa hai dòng bị lặp chữ và cập nhật dòng rủi ro, `$W/tmp/r106.py` cho lượt quyết một câu hỏi thiết kế (dòng quyết định ở lưu trữ phần B, yêu cầu ghi vào phiếu trước mã) và phần trang cuối cùng, `$W/tmp/r101.py`"),
        ("(3) tài liệu `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md`, cập nhật dòng MKT-14, đóng `AD-60` ở mức L3 trong lab (mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`; ở lượt đóng chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, bộ đầy đủ chạy lần cuối ở lượt 73); câu hỏi thiết kế còn nợ: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát (ghi ở trường 15) — quyết trước khi vẽ giao diện phần năm, sửa phiếu trước mã nếu thêm route.",
         f"(3) sau tài liệu: mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence: `withdrawned` trong hai CHECK, một chuyển trạng thái declared → withdrawn của nhân viên có lý do, route `PUT …/outcomes/<id>/withdraw`, phép thử SQLite và lab, đột biến trên lab, fingerprint mới) rồi nút «Rút lại» của trang và bước mới trong hành trình đo lường; sau đó cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab (mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`; ở lượt đóng chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, bộ đầy đủ chạy lần cuối ở lượt 73). "
         f"Câu hỏi thiết kế đã quyết ở lượt {RUN} (lưu trữ phần B): một kết quả đã khai không sửa mà rút lại rồi khai lại; yêu cầu ghi ở trường 8 của phiếu, trước mã."),
        ("quyết định thiết kế ở lưu trữ phần B, `$W/tmp/r78.py` (lượt chỉ có giao diện của một hạng mục đã mở)",
         f"quyết định thiết kế ở lưu trữ phần B, `$W/tmp/r106.py` (lượt quyết một câu hỏi thiết kế và phần trang cuối cùng), `$W/tmp/r90.py` (lượt có review 8 kèm giao diện của hạng mục), `$W/tmp/r78.py` (lượt chỉ có giao diện của một hạng mục đã mở)"),
        ("`active` ở đầu lượt 104 và lượt 105 (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        ("tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 106", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT_RUN}")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert "Lần review 8 kế (lần thứ 13) ở đầu lượt 107" in c.rows[c._line(CP)] and NEXT_RUN == 107
c.lesson(f"Trước khi quyết cách sửa một bản ghi, đọc luật của bảng ở cơ sở dữ liệu (quyền UPDATE theo cột, trigger, các phép thử âm đang ghim): ở phần đo lường của AD-60 lượt {RUN} câu trả lời là rút lại rồi khai lại, không phải sửa tại chỗ. "
         f"Một hành trình thêm vào tệp phải giữ nguyên cả dòng `@pytest.mark.parametrize(\"api\", [\"sqlite\"], indirect=True)`: thiếu `indirect=True` thì phép thử nhận chữ «sqlite» thay vì fixture và lỗi hiện ra ở bước dựng fixture (lượt {RUN}), trông như lỗi của fixture. Lượt {RUN}.")
FACTS = {"run": RUN, "head": H, "code": CODE, "calls": CALLS, "app": APPF, "lock": LOCKFULL.group(0), "gap": GAP, "floor": FLOOR, "suite": A, "journeys": {"red": RED, "green": GREEN, "all": ALL, "brief": BRIEF},
         "steps": STEPS, "screens": READING, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "grown": GROWN}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())

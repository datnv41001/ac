"""Run 81: the code of part one of AD-58 (service catalog, quotes, the client's order, the statement of work a staff member writes from the order) is
committed; this script records the run: five fields of the sheet grow, the section 7 row, the counters, the schedule row, the previous run, the item in
progress, the next work, the test floor rows, the runtime fingerprint row and the checkpoint of the ledger; a journal row, one decision and two measurement
rows of the archive; one lesson. No item file is touched here (they were committed before the guard).
Usage: r81.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-58b", "dd78d98", "4b4d231", "AD-58"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r81")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/database.py", "app/main.py", "app/quote_models.py", "app/quotes.py", "migrations/apply.py", "migrations/quotes/001_catalog.sql",
         "migrations/quotes_contract.py", "migrations/registry-runtime.lock.json", "tests/test_body_identifier_inventory.py", "tests/test_quotes.py"]
COUNT_WORD = {3: "ba", 4: "bốn", 5: "năm", 6: "sáu", 7: "bảy", 8: "tám"}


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


# --- facts: Git, the lock, the model, the automation, the logs of the run -----------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58a-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
RED = c.log(f"{PREFIX}-quotes-red-sqlite.log")
assert "No module named 'app.quotes'" in RED and "1 error" in RED, "the red run must be the missing module"
FIRST = c.log(f"{PREFIX}-quotes1-sqlite.log")
EXIT1 = c.fact(exit_import=int(re.search(r"pytest exit=(\d+)", FIRST).group(1)))["exit_import"]
assert "NameError: name 'get_db' is not defined" in FIRST and EXIT1 == 4, EXIT1
RUFF1 = c.log(f"{PREFIX}-ruff1.log")
UNDEFINED = c.fact(ruff_code="F821", undefined=RUFF1.count("F821 Undefined name `get_db`"))["undefined"]
assert UNDEFINED > 0, UNDEFINED
GREEN = {n: verdict(f"{PREFIX}-quotes{n}-sqlite.log") for n in (2, 3, 4, 5, 6)}
assert [(GREEN[n][0], GREEN[n][1], GREEN[n][2]) for n in GREEN] == [("2", "2", "4"), ("1", "3", "4"), (None, "4", "4"), ("2", "2", "4"), (None, "4", "4")], GREEN
LAB = {n: verdict(f"{PREFIX}-quotes{n}-lab.log") for n in (1, 2, 3)}
assert [(LAB[n][0], LAB[n][1], LAB[n][2]) for n in LAB] == [("2", "6", None), ("2", "6", None), (None, "8", None)], LAB
assert 'near "%"' in c.log(f"{PREFIX}-quotes5-sqlite.log") and 'near "%"' in c.log(f"{PREFIX}-quotes2-lab.log")
COMM = {"sqlite": verdict(f"{PREFIX}-commercial-sqlite.log"), "lab": verdict(f"{PREFIX}-commercial-lab.log")}
assert [(COMM[k][0], COMM[k][1], COMM[k][2]) for k in COMM] == [(None, "5", "5"), (None, "10", None)], COMM
assert "columns too narrow: 0" in c.log(f"{PREFIX}-widths.log")
assert "1 passed" in c.log(f"{PREFIX}-inventory.log") and "All checks passed!" in c.log(f"{PREFIX}-ruff-final.log")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-lock-check-1.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-1.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-2.log") and c.log(f"{PREFIX}-lab-migrate-1.log").count("schema version 27 ready") >= 1
APPENDS = [datetime.fromtimestamp((W / "logs" / f"{PREFIX}-lock-append{name}.log").stat().st_mtime).strftime("%H:%M") for name in ("-1",)]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS))["fingerprints"][0]
assert len(KEYS) == 198 and len({KEYS[-1], KEYS[-2]}) == 2 and all(len(key) == 64 for key in KEYS[-2:])
# --- the floor row is read before the default suite is compared with it -------------------------------------------------------------------
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "00baf8e", san[:200]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
DT = c.log(f"{PREFIX}-default.log")
assert DT.split("\n")[0] == f"tree {CODE} uncommitted=1" and DT.split("\n")[1] == "uncommitted files:  M docs/AMC-AUTO-DEV-LEDGER.md;", DT.split("\n")[:3]
D = c.pytest_log(f"{PREFIX}-default.log")["pytest"]
assert D["exit"] == 0 and "ended" in DT, D
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
assert GROWTH == [4, 4] and D["passed"] + D["skipped"] - OLD[0] == 8 and D["subtests"] == OLD[3], (D, OLD)
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [80, 79, 1, 12, 6, 14], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), since8=values[4], counters=values)
assert (N["next_review_run"], N["next_r32"]) == (82, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 21, 37, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=[RUN - 7, RUN - 6, RUN - 5, RUN - 4, RUN - 3, RUN - 2, RUN - 1, RUN])["paused_runs"]
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
MODEL_OLD = "`$W/tmp/r80.py` cho lượt mở một hạng mục bằng phiếu ngay sau khi hạng mục trước đóng (kèm hai bài học còn nợ, một câu đo đặt lại ở dòng «Sàn test» và bản sửa của `run_close.py` để dòng lưu trữ cũng được kiểm số),"
MODEL_NEW = "`$W/tmp/r81.py` cho lượt viết mã của một hạng mục đã mở khi phiếu được bổ sung trước mã ở cùng lượt (năm trường của phiếu lớn lên, sàn mới, fingerprint mới, một quyết định và hai số đo), " + MODEL_OLD
RUNLIST = ", ".join(str(n) for n in PAUSED[:-1]) + f" và {RUN}"
T = c.fact(totals=["13.500.000", "18.500.000"], price="185000.00", codes=[42501, 55000], line_version=2, tables=4, functions=5, collected=8, pinned=2, narrow=0,
           inventory=1, screen=[1440, 820, 390], migration_line="001", sqlite_runs=[2, 3, 4, 5, 6], lab_runs=[1, 2, 3], doc="docs/PR16-ONBOARDING.md")
WRAPPED = (W / "tmp" / "r81-ledger-wrap.txt").read_text(encoding="utf-8").split("\n")
LINES_READ = c.fact(lines_read=sum(1 for r in WRAPPED if r.strip()))["lines_read"]
assert c.values and all(value in c.values for value in ("42501", "55000", "1440", "001"))

# --- the sheet of AD-58 (ledger section 8): five fields grow by what this run measured --------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Lượt 80 (`AD-58a`) mở hạng mục bằng phiếu này" in FIELDS["1"]
trust_text(*FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Chốt ở lượt {RUN}: bốn bảng (`service_items`, `quotes`, `quote_lines`, `orders`) trong dòng migration riêng `migrations/quotes/001_catalog.sql` với bảng phiên bản `amc_acl.quote_versions` mức 1; trigger `quote_step` trên bảng báo giá là trọng tài của chuyển trạng thái (nháp đi tới đã gửi hoặc đã rút do nhân viên; đã gửi đi tới đã đặt hàng hoặc từ chối do người liên hệ của đúng khách, hoặc đã rút do nhân viên; cùng trạng thái thì chỉ báo giá nháp đổi điều khoản); dòng báo giá nhận theo phiên bản (`line_version`), bảng dòng và bảng đơn hàng chỉ nhận thêm (trigger); đơn hàng được chèn trước khi báo giá chuyển sang đã đặt hàng, vì chính sách chèn của đơn hàng chỉ nhận khi báo giá đang ở trạng thái đã gửi; mỗi trigger của PostgreSQL có bản giữ tương ứng trong SQLite (`GUARDS` của `app/quote_models.py`).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY}: chuỗi nghiệm thu của phần một đạt trên SQLite và PostgreSQL lab: ba dịch vụ; báo giá hai dòng (tổng {T['totals'][0]} do máy chủ tính); sửa theo digest (phiên bản dòng {T['line_version']}, tổng {T['totals'][1]}); gửi; đổi đơn giá không đổi báo giá đã gửi; người liên hệ đặt hàng kèm digest và số đơn đặt hàng; nhân viên lập SOW từ đơn hàng (giá {T['price']}; phạm vi bằng lời dẫn và các dòng; lặp lại trả về cùng một SOW); khách ký SOW. "
        f"Phép thử âm chéo tenant, chéo khách đạt trên cả hai nhánh; SQL thô trên lab: đơn hàng của người ngoài, của nhân viên, với digest khác, trên báo giá đã rút đều bị từ chối ({T['codes'][0]}); sửa tiêu đề của báo giá đã đặt hàng bị từ chối ({T['codes'][1]}); cổng khởi động đạt trên PostgreSQL lab; mỗi thao tác ghi của nhân viên để lại một sự kiện audit, đặt hàng của người liên hệ không ghi sự kiện audit; ruff đạt; bộ mặc định trên sàn mới; fingerprint mới ghi (`{FP12}`). "
        "Chưa làm: trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_quotes.py` có {T['functions']} hàm, {T['collected']} phép thử thu thập; SQLite {GREEN[6][1]} đạt, {GREEN[6][2]} bỏ qua; PostgreSQL lab {LAB[3][1]} đạt, 0 bỏ qua ở lần chạy thứ ba (hai lần đầu đỏ như ghi ở phần D); phép thử của module thương mại chạy lại trên cây mới: SQLite {COMM['sqlite'][1]} đạt, {COMM['sqlite'][2]} bỏ qua; lab {COMM['lab'][1]} đạt; phép thử kiểm kê chạy riêng sau khi thêm hai route có mã định danh trong thân: {T['inventory']} đạt, hai mục ghim mới; bề rộng varchar đo bằng script: {T['narrow']} cột quá hẹp; bộ mặc định {COLLECTED} phép thử thu thập trên SQLite ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi).")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-58b-quotes-red-sqlite.log` (đỏ trước khi có mã), `AD-58b-quotes1-sqlite.log` đến `AD-58b-quotes6-sqlite.log`, `AD-58b-quotes1-lab.log` đến `AD-58b-quotes3-lab.log`, `AD-58b-commercial-sqlite.log`, `AD-58b-commercial-lab.log`, `AD-58b-widths.log`, `AD-58b-inventory.log`, `AD-58b-lab-migrate-1.log`, `AD-58b-default.log`; công cụ `$W/tmp/r81_sheet.py` (bổ sung phiếu trước khi viết mã), `r81_widths.py`, `r81_anchors.py`, `r81_anchors2.py`, `r81_facts.py`, `r81.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã ở `{CODE}`; lượt {N['next_run']} mở bằng review quản trị lần thứ {N['next_review_no']} (kiểm lại số của các dòng lưu trữ ghi trước lượt {N['prev']}, khi công cụ ghi sổ chưa kiểm dòng lưu trữ), rồi lấy khóa bằng mã `{ITEM}` và làm phần còn lại của phần một: trang cho đúng người nhận (nhân viên thấy biểu giá, báo giá nháp, sửa, gửi, rút và thao tác lập SOW từ đơn hàng; người liên hệ của khách chỉ thấy báo giá đã gửi của khách mình, từ chối hoặc đặt hàng kèm digest và số đơn đặt hàng; hành trình Chromium ở {T['screen'][0]} px, {T['screen'][1]} px và {T['screen'][2]} px, sáng và tối, bằng bàn phím), tài liệu của phần theo cấu trúc của `{T['doc']}`, rồi hợp đồng và phụ lục, rà tiêu chí và đóng ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert max(GROWN.values()) <= 1500, GROWN
c.fact(grown=GROWN)

# --- archive: journal, decision, measures -------------------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần một của AGY-03 ngoài tín hiệu nghiệm thu (phép thử cháy trước khi có mã: 1 lỗi thu thập, chưa có `app/quotes.py`). Trước khi viết mã, phiếu được bổ sung ở trường 6, trường 8 và trường 10: SOW của đơn hàng do nhân viên lập bằng một thao tác riêng, không nằm trong yêu cầu đặt hàng của khách, vì chính sách chèn của AD-07 chỉ nhận SOW do nhân viên viết; dòng báo giá nhận theo phiên bản. "
    f"Module: bốn bảng trong dòng migration riêng `migrations/quotes/001_catalog.sql` với chính sách dòng và trigger giữ chuyển trạng thái; API dưới `/api/tenants/<tenant_id>/commercial`: biểu giá dịch vụ (chỉ nhân viên), báo giá (nhân viên lập, sửa theo digest, gửi, rút; người liên hệ của khách đọc bản đã gửi, từ chối, đặt hàng kèm digest và số đơn đặt hàng), thao tác lập SOW từ đơn hàng của nhân viên (giá bằng tổng báo giá, phạm vi bằng lời dẫn và các dòng, lặp lại trả về cùng một SOW). "
    f"Năm hàm phép thử trong `tests/test_quotes.py`: chuỗi nghiệm thu, phép thử âm chéo tenant và chéo khách với SQL thô, audit, cổng khởi động. SQLite {GREEN[6][1]} đạt, {GREEN[6][2]} bỏ qua; PostgreSQL lab {LAB[3][1]} đạt, 0 bỏ qua ở lần chạy thứ ba (hai lần đầu đỏ như ghi ở phần D); phép thử của module thương mại chạy lại: lab {COMM['lab'][1]} đạt; phép thử kiểm kê {T['inventory']} đạt với hai mục ghim mới; ruff đạt; fingerprint ghi một lần trước khi migrate của lab (`{FP12}`); lab migrate một lần. Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ tám liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc, không kể dòng trống); phiên làm việc đọc các dòng mình sửa. | `{CODE}` (mã, migration, phép thử, hai mục ghim của bảng kiểm kê) và commit sổ của lượt này | bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest) trên cây `{CODE}`; `$W/evidence/AD-58/`, `$W/logs/AD-58b-*` (không kể tệp chứa token) | Lượt {N['next_run']}: review quản trị lần thứ {N['next_review_no']} ở đầu lượt, rồi phần còn lại của phần một `{ITEM}` (trang với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab) |")
c.decision(
    f"| {DAY} | SOW của một đơn hàng do nhân viên lập bằng một thao tác riêng (lập SOW từ đơn hàng), không do yêu cầu đặt hàng của khách lập; SOW nối với đơn hàng qua khóa yêu cầu `order:` và mã đơn hàng; trigger của cơ sở dữ liệu là trọng tài của chuyển trạng thái báo giá; đơn hàng được chèn trước khi báo giá chuyển sang đã đặt hàng; dòng báo giá nhận theo phiên bản "
    f"| Chính sách chèn `sow_add` và `sow_revision_add` của dòng thương mại đã đóng (AD-07) chỉ nhận SOW do nhân viên viết, với tác giả là chính người thao tác, nên một SOW lập trong yêu cầu của người liên hệ khách sẽ bị từ chối ở cấp dòng; chính sách chèn của đơn hàng chỉ nhận khi báo giá đang ở trạng thái đã gửi; một báo giá đã gửi không được đổi nên mỗi lần sửa nháp là một phiên bản dòng mới "
    f"| Sửa chính sách của dòng thương mại đã đóng hay nâng phiên bản của nó (đụng hợp đồng đã nghiệm thu); lập SOW bằng một tên hệ thống có cổng riêng cho đường của khách (một đường ghi mà không có tác nhân trong sổ audit); bảng nối thứ năm giữa đơn hàng và SOW; để ứng dụng tự kiểm chuyển trạng thái (SQLite không có chính sách dòng, hai nhánh sẽ lệch nhau) "
    f"| Khách phải chờ một thao tác của nhân viên mới có SOW để ký; liên kết nằm ở quy ước chuỗi của khóa yêu cầu, không có ràng buộc duy nhất ở cấp bảng giữa hai tác giả (khóa dòng của báo giá xếp tuần tự thao tác); mới có bằng chứng hợp nhất trong sandbox, chưa có người dùng thật | Vòng tự động |")
c.measure(f"| `tests/test_quotes.py` trên PostgreSQL lab (`AMC_TEST_PG=1`), cây chưa commit `{CODE}`, lượt {AT} ngày {DAY} | {LAB[3][1]} đạt, 0 bỏ qua, 0 lỗi ({LAB[3][4]} s theo pytest) ở lần chạy thứ ba; lần thứ nhất: {LAB[1][0]} lỗi, {LAB[1][1]} đạt ở nhánh postgres (lỗi của phép thử: hai hàm đọc số liệu dùng engine của API mà không đặt tác tử nên chính sách dòng trả 0 và rỗng); lần thứ hai: {LAB[2][0]} lỗi, {LAB[2][1]} đạt (hai lỗi ở hai nhánh sqlite vì sửa đầu dùng `%s` của psycopg nên SQLite không chạy được; sáu phép thử của nhánh postgres đạt). Trên SQLite: {GREEN[6][1]} đạt, {GREEN[6][2]} bỏ qua ở lần thứ tư và thứ sáu; lần thứ nhất: lỗi nhập `get_db` khi thu thập (thoát mã {EXIT1}); lần thứ hai: {GREEN[2][0]} lỗi, {GREEN[2][1]} đạt (thông báo từ chối thiếu chữ digest, thân PUT còn `request_key`); lần thứ ba: {GREEN[3][0]} lỗi, {GREEN[3][1]} đạt (thông báo của lần gửi lại thiếu chữ digest); lần thứ năm: {GREEN[5][0]} lỗi, {GREEN[5][1]} đạt (cùng lỗi `%s`). Lần cháy trước khi có mã trên cây `{PREV}`: 1 lỗi thu thập |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{CODE}` (chỉ sổ điều hành chưa commit: phần bổ sung phiếu của lượt này), lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). Sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua: tệp phép thử mới `tests/test_quotes.py` của AD-58 ({T['functions']} hàm, {T['collected']} phép thử thu thập: ba hàm dùng fixture `api` cho ba đạt và ba bỏ qua, một hàm thuần cho một đạt, một hàm chỉ có ý nghĩa trên lab cho một bỏ qua). Ruff trên bốn thư mục đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa), ghi sau fingerprint `{KEYS[-2][:12]}` của lượt {N['prev']}, trước khi chạy migrate của lab; phép thử của module thương mại trên cây này: lab {COMM['lab'][1]} đạt, 0 lỗi |")

# --- the ledger: section 7, counters, schedule, previous run, item in progress, next work, floors, fingerprint, checkpoint ---------------
c.swap(f"| {ITEM} |", "quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS",
       f"quyết định thiết kế ở lưu trữ phần B. Mã phần một ở `{CODE}` (lượt {RUN}, {AT} ngày {DAY}): biểu giá, báo giá, đơn hàng, thao tác lập SOW từ đơn hàng, năm hàm phép thử; còn trang, tài liệu của phần, hợp đồng và phụ lục, phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (ba|bốn|năm|sáu|bảy|tám) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
assert PAUSEDOLD.group(1) == COUNT_WORD[values[0] - 73]
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần một của AGY-03 ngoài tín hiệu nghiệm thu (commit `{CODE}`): trước khi viết mã, phiếu bổ sung ở ba trường (SOW của đơn hàng do nhân viên lập bằng một thao tác riêng; dòng báo giá theo phiên bản); bốn bảng trong dòng migration riêng với chính sách dòng và trigger giữ chuyển trạng thái; API của biểu giá dịch vụ, báo giá, đơn hàng của khách và thao tác lập SOW từ đơn hàng; một quyết định mới ở lưu trữ phần B. "
    f"`tests/test_quotes.py` với {T['functions']} hàm: SQLite {GREEN[6][1]} đạt, {GREEN[6][2]} bỏ qua; PostgreSQL lab {LAB[3][1]} đạt, 0 bỏ qua ở lần chạy thứ ba (hai lần đầu đỏ vì lỗi của phép thử); phép thử của module thương mại chạy lại đạt. Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s); sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua (lý do ở dòng «Sàn test»). Ruff đạt; fingerprint `{FP12}` ghi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ tám liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), mã phần một ở `{CODE}` (lượt {AT} ngày {DAY}): biểu giá dịch vụ, báo giá, đơn hàng của khách, thao tác lập SOW từ đơn hàng và năm hàm phép thử đã có; còn trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} mở bằng review quản trị lần thứ {N['next_review_no']}, rồi lấy khóa bằng mã `{ITEM}` và làm phần còn lại theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
OPENED = re.search(r"`AD-58` \(phần ngoài tín hiệu nghiệm thu của AGY-03: [^()]+\) đã mở bằng phiếu ở mục 8 ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, quyết định thiết kế ở lưu trữ phần B\.", vk)
assert OPENED, "the sentence about AD-58 of run 80 must be in the row"
c.swap(VK, OPENED.group(0),
       f"`AD-58` (phần ngoài tín hiệu nghiệm thu của AGY-03: biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW; hợp đồng và phụ lục sau) đã có mã phần một ở `{CODE}` (lượt {AT} ngày {DAY}): biểu giá, báo giá có dòng chụp giá theo phiên bản, đơn hàng của khách theo digest, thao tác lập SOW từ đơn hàng; năm hàm phép thử đạt trên SQLite và PostgreSQL lab.")
c.swap(VK, MODEL_OLD, MODEL_NEW)
TAILOLD = re.search(r"Việc kế: lấy khóa bằng mã `AD-58` và viết mã phần một theo phiếu \(phép thử cháy trước, rồi migration và API\), rồi AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "the tail of the next work must be in the row"
c.swap(VK, TAILOLD.group(0), f"Việc kế: phần còn lại của `AD-58` (trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab), rồi AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (thêm tệp phép thử của AD-58, `tests/test_quotes.py`: {T['functions']} hàm, {T['collected']} phép thử thu thập, {GREEN[6][1]} đạt, {GREEN[6][2]} bỏ qua; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (ba hàm dùng fixture `api` cho ba đạt và ba bỏ qua; một hàm thuần cho một đạt; một hàm chỉ có ý nghĩa trên lab cho một bỏ qua); không phép thử nào khác đổi trạng thái. "
    f"Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56, nay ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:200]
c.swap("| Kiểm thử |", KHEAD.group(0), (
    f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56 ở lưu trữ phần E)."))
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPENDS[0]} ngày {DAY} khi thêm module báo giá của AD-58 (`app/quotes.py`, `app/quote_models.py`, `app/database.py`, `app/main.py`, `migrations/apply.py`, `migrations/quotes/`, `migrations/quotes_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 1} fingerprint trong tệp khóa;", f"{len(KEYS) - 1} fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 80 \(\d\d:\d\d\): mở AD-58 bằng phiếu 15 trường ở mục 8 trước khi viết mã, bảy quyết định thiết kế ở lưu trữ phần B, ba bài học vào tệp bài học \(hai bài của lượt 79 còn nợ, một bài về công cụ ghi sổ chưa kiểm dòng lưu trữ\), câu đo của lượt 78 đặt lại ở dòng «Sàn test», sửa `run_close.py` để dòng lưu trữ được kiểm số, không viết mã", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-200:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần một của AD-58 (`{CODE}`): biểu giá dịch vụ, báo giá có dòng chụp giá theo phiên bản, đơn hàng của khách theo digest, thao tác lập SOW từ đơn hàng; {T['functions']} hàm phép thử đạt trên SQLite và PostgreSQL lab")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} mở bằng review quản trị lần thứ {N['next_review_no']} (mẫu: `$W/tmp/r66.py` và `$W/tmp/r74.py` cho lượt có review 8 kèm việc của hạng mục; review kiểm lại số của các dòng lưu trữ ghi trước lượt {N['prev']} bằng script, vì khi đó công cụ ghi sổ chưa kiểm dòng lưu trữ, lỗi thì sửa trong commit sổ của review), rồi lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `{CODE}`) và làm phần còn lại của phần một theo phiếu ở mục 8, theo thứ tự: "
    f"(1) trang của phần một cho đúng người nhận ở `app/static`: nhân viên (từ vai editor) thấy biểu giá, báo giá nháp, sửa, gửi, rút và thao tác lập SOW từ đơn hàng; người liên hệ của khách chỉ thấy báo giá đã gửi của khách mình, từ chối hoặc đặt hàng kèm digest và số đơn đặt hàng; đạt ở {T['screen'][0]} px, {T['screen'][1]} px và {T['screen'][2]} px, sáng và tối, bằng bàn phím, với hành trình Chromium (mẫu: `$W/tmp/r78.py` cho lượt chỉ có giao diện của một hạng mục đã mở, `$W/tmp/r64.py`; trong phép thử duyệt phải import fixture `client` của `tests/browser_c3_content_gate.py`); "
    f"(2) tài liệu của phần theo cấu trúc của `{T['doc']}`, ghi mức L đã đạt và phần chưa làm; (3) hợp đồng và phụ lục: bổ sung phiếu ở trường 6, trường 8 và trường 10 trước khi viết mã (câu hỏi cho chủ dự án đã ghi ở dòng «Chờ chủ dự án» và ở trường 15; không tự quyết), rồi phép thử cháy trước, migration, API; "
    "(4) rà từng tiêu chí của trường 10, viết «Thách thức dành cho người phản biện», đóng ở mức L3 trong lab (phiếu sang lưu trữ phần E); mỗi lần đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason` trước khi chạy migrate của lab; commit tệp của hạng mục trước guard. Không gọn trong một lượt thì dừng ở trạng thái nhất quán và để IN_PROGRESS. "
    f"Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, quyết định của AD-58 ở lưu trữ phần B, mã ở `app/quotes.py`, `migrations/quotes/001_catalog.sql` và `tests/test_quotes.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (ba|bốn|năm|sáu|bảy|tám) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu|bảy|tám) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
LABOLD = " và của bộ nhận webhook ở mức 1; ghi fingerprint"
assert SCHEDOLD and REST.count(MODEL_OLD) == 1 and REST.count(LABOLD) == 1, (bool(SCHEDOLD), REST.count(MODEL_OLD), REST.count(LABOLD))
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace(MODEL_OLD, MODEL_NEW).replace(LABOLD, ", của bộ nhận webhook ở mức 1 và của báo giá ở mức 1; ghi fingerprint")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson("Trước khi viết mã của một module mới, đọc chính sách chèn của module lân cận đã đóng: lượt 81 định để yêu cầu đặt hàng của khách lập luôn SOW, nhưng chính sách `sow_add` của AD-07 chỉ nhận SOW do nhân viên viết với tác giả là chính người thao tác, nên thiết kế đổi trong phiếu trước khi viết mã (một thao tác riêng của nhân viên lập SOW từ đơn hàng). Ở tệp phép thử mới, hàm đọc số liệu phải theo đúng cách của module: trên PostgreSQL đọc bằng chủ migration có đặt bối cảnh, vì đọc bằng engine của API mà không có tác tử thì chính sách dòng trả 0 và rỗng, trong khi SQLite vẫn xanh. Lượt 81.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "green": GREEN, "lab": LAB, "commercial": COMM, "fingerprint": FP12,
             "fingerprints_before": KEYS[-2][:12], "fingerprint_count": len(KEYS), "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "gap": GAP, "prev_release": PREV_RELEASE, "grown": GROWN, "appends": APPENDS, "files": sorted(FILES), "lines_read": LINES_READ}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-81.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")

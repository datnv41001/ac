"""Run 64: the support desk page of AD-06 (SAA-09) with its Chromium journey, the startup fence test and two status lines; the
item stays IN_PROGRESS until the reviewer's check of the next run closes it. The records are short (decision of the seventh
review): the work is described once, in the journal row; every other row gets one sentence. Every number comes from the test
logs, the observations file, the lock logs, the lock file or the ledger row it replaces; the day is read from the clock.
Usage: r64.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX, CODE, PREV = "AD-06b", "08f04f6", "a0e589b"
BRIEF = "### AD-06 · SAA-09 Support/Admin trong sandbox"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
UI = W / "evidence" / "AD-06" / "support-ui"
c = Closing(repo, W, DRY, "r64")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 64 → «sáu mươi bốn»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
LAB = c.fact(lab=log(f"{PREFIX}-lab.log"), fence_try=log(f"{PREFIX}-lab-fence-1.log"), fence_again=log(f"{PREFIX}-lab-fence-2.log"))
assert (LAB["lab"]["passed"], LAB["lab"]["failed"], LAB["lab"]["skipped"]) == (6, 0, 0), LAB
assert (LAB["fence_try"]["passed"], LAB["fence_try"]["failed"], LAB["fence_again"]["passed"]) == (5, 1, 6), LAB
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0, D
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
B = c.fact(journey=log(f"{PREFIX}-browser.log"))
assert (B["journey"]["passed"], B["journey"]["failed"], B["journey"]["skipped"]) == (1, 0, 0), B
OBS = json.loads((UI / "browser-observations.json").read_text(encoding="utf-8"))
ratios = [row["minimum_ratio"] for row in OBS["readings"]]
assert all((row["contrast_failures"], row["unresolved"], row["running_motion"], row["reflow"]) == (0, 0, 0, True) for row in OBS["readings"]), OBS["readings"]
V = c.fact(browser=OBS["browser"], steps=OBS["steps"], readings=len(OBS["readings"]), min_ratio=min(ratios), min_ratio_text=f"{min(ratios):.3f}".replace(".", ","),
           max_samples=max(row["text_samples"] for row in OBS["readings"]), shots=len(list(UI.glob("*.png"))), widths=tuple(w for w, _ in OBS["viewports"]),
           themes=len(OBS["themes"]), stages=sorted({row["stage"] for row in OBS["readings"]}))
assert (V["readings"], V["shots"], V["widths"], V["themes"], len(V["stages"])) == (18, 18, (1440, 820, 390), 2, 3), V
numbered = sorted(((int(re.search(r"-(\d+)\.log$", p.name).group(1)), p) for p in (W / "logs").glob(f"{PREFIX}-browser-*.log") if re.search(r"-\d+\.log$", p.name)))


def verdict(path):
    """`passed` or `failed` from the last pytest summary line of one journey log."""
    line = next((l for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed)", l)), "")
    return "passed" if " passed" in line and "failed" not in line else "failed"


attempts = {n: verdict(p) for n, p in numbered}
server = [n for n, p in numbered if "Exception in ASGI" in p.read_text(encoding="utf-8", errors="replace")]
settled = (W / "tmp" / "r64_settle_fix2.py").stat().st_mtime
final = [n for n, p in numbered if p.stat().st_mtime > settled]
assert final and final == list(range(final[0], final[0] + len(final))) and not [n for n in final if n in server]
J = c.fact(attempts=len(numbered), passed=sorted(n for n, v in attempts.items() if v == "passed"), failed=sorted(n for n, v in attempts.items() if v == "failed"),
           server_error_runs=len(server), server_error_last=max(server), final_runs=len(final), final_first=final[0],
           final_passed=sum(attempts[n] == "passed" for n in final), tiny=0.01)
assert (J["attempts"], len(J["failed"]), J["final_runs"], J["final_passed"], J["final_first"]) == (27, 19, 4, 4, 24), J
# How many attempts logged a server exception is read from the logs, not typed; the evidence that the cause is gone is that
# no attempt after the last one that failed with such an exception logs another.
assert J["server_error_runs"] == len(server) and J["server_error_last"] == max(server) < J["final_first"] and not [n for n in range(max(server) + 1, J["attempts"] + 1) if n in server], J
LOCKF, APPEND, BEFORE = c.log(f"{PREFIX}-lock-check-fence.log"), c.log(f"{PREFIX}-lock-append.log"), c.log(f"{PREFIX}-lock-check-before.log")
FP = re.search(r"fingerprint\s+: ([0-9a-f]{64})", LOCKF).group(1)
OLD_FP = re.search(r"fingerprint\s+: ([0-9a-f]{64})", BEFORE).group(1)
assert "RESULT: APPROVABLE" in LOCKF and "RESULT: APPROVED" in APPEND and "RESULT: APPROVED" in BEFORE and re.search(r"already recorded\s+: True", APPEND)
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
L = c.fact(fingerprints=len(lock), fp=FP, fp_short=FP[:12], before_short=OLD_FP[:12], appends=len(list((W / "logs").glob(f"{PREFIX}-lock-append*.log"))))
assert L["fingerprints"] == 188 and L["appends"] == 1 and FP in lock and list(lock)[-1] == FP and L["before_short"] == "3a2fb4e63ecb", L
TEST = (repo / "tests" / "test_support_desk.py").read_text(encoding="utf-8")
TRACE = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), fence_states=len(re.findall(r'"(?:DROP TABLE|UPDATE|INSERT INTO) amc_acl\.support_versions', TEST)),
           widths=V["widths"], manifest="support-ui-sha256.txt")
assert (C["tests"], C["fence_states"]) == (4, 3), C
assert "| SAA-09 | Support/Admin | in_progress |" in TRACE and TRACE.count("| SAA-09 | Support/Admin |") == 1
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=64, prev=63, next_run=65, review8_run=66, review32_run=65, review_no=7, next_review_no=8, prefix=PREFIX, code=CODE,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)), lesson_flake=97 + 2,
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1102, 697, 405, 43, "3740781", "13/12/2026"), N
# The startup fence is one function that runs on PostgreSQL only: one skipped variant more; the journey is not collected by the default suite.
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (0, 1, 1), N
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [63, 63, 0, 12, 5, 30], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 63, one commit below HEAD (the code); it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {CODE: sorted([
    "app/database.py", "app/static/app.js", "app/static/design-system.css", "app/static/index.html", "app/static/interface-icons.svg", "app/static/screens.js",
    "app/static/support-desk.css", "app/static/support-desk.js", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md", "migrations/registry-runtime.lock.json",
    "migrations/support_contract.py", "tests/browser_support_desk.py", "tests/test_support_desk.py"])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
before_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}
assert (words(N["run"]), words(values[3])) == ("sáu mươi bốn", "mười hai"), (words(N["run"]), words(values[3]))
STEP = V["steps"]
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"tệp `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['lab']['passed']} đạt, {LAB['lab']['skipped']} bỏ qua ({d(LAB['lab']['seconds'])} s); "
           f"hành trình Chromium `tests/browser_support_desk.py`: {B['journey']['passed']} đạt ({d(B['journey']['seconds'])} s)")
FP = L["fp_short"]

# --- section 0: one sentence per row -----------------------------------------------------------------------------------------------------
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-06` đang làm (IN_PROGRESS) từ lượt 02:19 ngày {DAY['day']}. Lượt này: giao diện của module hỗ trợ với hành trình Chromium, phép thử cổng khởi động và hai dòng tài liệu SAA-09 (`{CODE}`); "
          f"còn rà của người phản biện theo từng tiêu chí rồi đóng hạng mục. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = "`AD-06` (SAA-09 Support/Admin, sandbox; mở ở lượt 63 với phần dữ liệu và API đã có phép thử: còn giao diện, phép thử cổng khởi động và tài liệu của module rồi đóng hạng mục, xem trường 15 của phiếu),"
assert c.rows[c._line("| Việc kế |")].count(OPEN) == 1
c.swap("| Việc kế |", OPEN, f"`AD-06` (SAA-09 Support/Admin, sandbox; mở ở lượt {N['prev']}; sau lượt {N['run']} đã có đủ giao diện, phép thử cổng khởi động và tài liệu: còn rà của người phản biện theo từng tiêu chí rồi đóng hạng mục, xem trường 15 của phiếu),")
MODELS = "(mẫu: `$W/tmp/r63.py` và `$W/tmp/r63_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r62.py` cho lượt đo và đóng hạng mục, `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r58.py` cho lượt review)"
NEW_MODELS = f"(mẫu: `$W/tmp/r{N['run']}.py` cho lượt có giao diện và hành trình duyệt, `$W/tmp/r61.py` cho lượt đóng hạng mục, `$W/tmp/r{N['prev']}.py` và `$W/tmp/r{N['prev']}_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r58.py` cho lượt review)"
c.swap("| Việc kế |", MODELS, NEW_MODELS)
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-06` (IN_PROGRESS), không gọi mô hình. Giao diện của module hỗ trợ trong workspace với hành trình Chromium, phép thử cổng khởi động trên PostgreSQL lab và hai dòng tài liệu SAA-09 (`{CODE}`), "
          f"mô tả ở bảng lượt. {RESULTS} |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026, lần kế ở đầu lượt {N['review32_run']} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 23:07 ngày 12/12/2026")
c.items(58, 15)
KEEP = "Lý do ghi ở trường 11 của phiếu AD-06."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count(KEEP) == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: hàm phép thử cổng khởi động của AD-06, chỉ chạy trên PostgreSQL lab nên bỏ qua ở bộ mặc định; "
       f"tệp `tests/browser_support_desk.py` không thuộc bộ mặc định, chạy riêng bằng tên; có đổi tệp dưới `app/` và `migrations/`): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là hàm cổng khởi động của AD-06, cần bảng phiên bản và lược đồ thật của PostgreSQL lab. {KEEP}")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Sau thay đổi của lượt {AT} (AD-06: có đổi `app/database.py` và thêm `migrations/support_contract.py`) bộ này chưa chạy lại; nhánh PostgreSQL lab của tệp `tests/test_support_desk.py` chạy lại trên cây `{CODE}`: {LAB['lab']['passed']} đạt, {LAB['lab']['skipped']} bỏ qua ({d(LAB['lab']['seconds'])} s); bảy tệp liên quan của lượt {N['prev']} không chạy lại trong lượt này")
c.replace("| Fingerprint runtime |",
          f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt {AT} ngày {DAY['day']} sau khi chuyển cổng khởi động của support desk vào `migrations/support_contract.py` và thêm phép thử của nó (`app/database.py`, `migrations/support_contract.py`; "
          f"các tệp tĩnh của giao diện không thuộc fingerprint), {L['fingerprints']} fingerprint trong tệp khóa; bảng đầy đủ ở lưu trữ phần D |")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: đóng `AD-06` (IN_PROGRESS): rà của người phản biện theo sáu tiêu chí của giai đoạn bốn module ở mục 9, trước hết tiêu chí 3 (đã có phép thử khẳng định sự kiện audit cho từng thao tác ghi của nhân viên ở module hỗ trợ chưa; thiếu thì thêm), rồi chuyển phiếu sang lưu trữ phần E, ghi DONE và mở `AD-07`; khóa lượt kế lấy bằng mã `AD-06`. "
          f"Lượt kế mở đầu bằng lần rà 32 (lần thứ {N['next_review_no']} của review 8 mở ở lượt {N['review8_run']}). "
          f"Bắt đầu bằng: trường 10 và trường 15 của phiếu AD-06 ở mục 8, đoạn «Tiêu chí của giai đoạn bốn module» ở mục 9, `tests/test_support_desk.py`, `tests/browser_support_desk.py`, `app/support_desk.py`. Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; "
          f"sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason`; trong phép thử duyệt phải import fixture `client` của `tests/browser_c3_content_gate.py` để fixture `api` nhận cơ sở dữ liệu tệp (thiếu dòng đó, fixture cùng tên của `tests/conftest.py` chia sẻ một kết nối và máy chủ cục bộ trả lỗi ngẫu nhiên); "
          f"ở chế độ giảm chuyển động, đợi tới khi không còn animation đang chạy rồi mới đọc kiểu; chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ và ngày lấy từ giờ ghi thật. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ 27 cộng dòng migration của support desk ở mức 1), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. "
          f"Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          f"Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.swap("| AD-06 |", "xem bảng lượt; còn giao diện, phép thử cổng khởi động và tài liệu | IN_PROGRESS",
       f"xem bảng lượt; lượt {AT} ngày {DAY['day']}: giao diện trong workspace (mục điều hướng và màn `support`: báo sự cố, danh sách với hai hạn, điều kiện và lịch sử, thao tác theo vai) với hành trình Chromium ở {C['widths'][0]} px, {C['widths'][1]} px và {C['widths'][2]} px, sáng và tối, bằng bàn phím; "
       f"phép thử cổng khởi động đạt trên PostgreSQL lab; hai dòng tài liệu SAA-09 (`{CODE}`); còn rà của người phản biện và đóng hạng mục | IN_PROGRESS")
c.swap("| SAA-09 ở sandbox (AD-06):", "chưa có giao diện, chưa có thông báo khi vỡ hạn",
       f"giao diện có từ lượt {AT} (giao owner bằng mã thành viên nội bộ nhập tay vì chưa có endpoint liệt kê thành viên); chưa có thông báo khi vỡ hạn")


def brief(field, text):
    """Append one sentence to a field of the AD-06 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT}: giao diện của module có mã (`{CODE}`): mục điều hướng và màn `support` trong workspace, biểu mẫu báo sự cố, danh sách sự cố và thao tác theo vai; tài liệu: dòng SAA-09 ở `docs/PR9-TRACEABILITY.md` và một đoạn ở đầu `docs/IMPLEMENTATION_STATUS.md`.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: giao diện đạt ở {C['widths'][0]} px, {C['widths'][1]} px và {C['widths'][2]} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}; không cuộn ngang; giảm chuyển động); tài liệu ghi; phép thử cổng khởi động đạt trên PostgreSQL lab; ruff đạt; bộ mặc định trên sàn mới; fingerprint `{FP}` ghi. Còn rà của người phản biện theo từng tiêu chí trước khi đóng, nên giữ IN_PROGRESS.")
brief("11. Test requirements", f"Lượt {AT}: thêm `tests/browser_support_desk.py` (không thuộc bộ mặc định, chạy riêng bằng tên) và hàm phép thử cổng khởi động trong `tests/test_support_desk.py`, chỉ chạy khi `AMC_TEST_PG=1` nên bộ mặc định thêm {N['added_skipped']} phép thử bỏ qua; tệp trên PostgreSQL lab: {LAB['lab']['passed']} đạt ({d(LAB['lab']['seconds'])} s).")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/evidence/AD-06/support-ui/` ({V['shots']} ảnh chụp thẻ và `browser-observations.json`; danh sách hash ở `{C['manifest']}`), `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token).")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} đóng AD-06: rà của người phản biện theo sáu tiêu chí của giai đoạn ở mục 9 (kiểm trước tiêu chí 3: đã có phép thử khẳng định sự kiện audit cho từng thao tác ghi của nhân viên chưa), chuyển phiếu sang lưu trữ phần E, ghi DONE, rồi mở AD-07. Lab đã cài dòng migration này.")
after_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}
GROWN = c.fact(growth=sum(after_fields[field] - before_fields[field] for field in FIELDS))
assert GROWN["growth"] <= 1500, GROWN

# --- section 12 ------------------------------------------------------------------------------------------------------------------------------
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`;")
c.tail("| Kế tiếp |", "thêm AD-57", f"thêm AD-57; Lượt {N['run']} ({AT}): giao diện của module hỗ trợ với hành trình Chromium, phép thử cổng khởi động và hai dòng tài liệu SAA-09 (`{CODE}`)")

# --- the archive: the one full description, a short measurement row, three decisions, two lessons --------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-06 | `AD-06` giữ IN_PROGRESS. Giao diện của module hỗ trợ (`{CODE}`): mục điều hướng «Hỗ trợ và sự cố» cho nhân viên và người liên hệ của khách; màn `support` trong workspace (`app/static/support-desk.js`, `app/static/support-desk.css`): "
          f"biểu mẫu báo sự cố (tiêu đề, mô tả, loại, mức độ; nhân viên chọn thêm khách hàng); thẻ sự cố với mức, loại, trạng thái, trạng thái SLA, giờ báo và hai hạn, người báo và owner, danh sách điều kiện khôi phục kèm người xác nhận, lịch sử đánh số. "
          f"Mỗi thao tác chỉ hiện cho vai mà API chấp nhận (admin hay chủ tenant giao owner và thêm điều kiện; owner tiếp nhận, thêm điều kiện và đóng; người báo hay admin, chủ tenant xác nhận điều kiện). Gửi lại báo sự cố với cùng khóa yêu cầu không tạo sự cố thứ hai. "
          f"Sau mỗi thao tác, tiêu điểm bàn phím về nút vừa bấm hoặc về tiêu đề sự cố; mọi chữ ghi bằng `textContent`. Giao owner nhập mã thành viên nội bộ vì chưa có endpoint liệt kê thành viên (như bàn kinh doanh). "
          f"Hành trình `tests/browser_support_desk.py` (không thuộc bộ mặc định): người liên hệ của khách A báo sự cố bằng bàn phím và chỉ thấy sự cố của khách mình; chủ tenant giao owner; nhân viên được giao tiếp nhận và nêu điều kiện mà không thấy ô xác nhận; người báo xác nhận có ghi chú; owner đóng sự cố; lịch sử sáu dòng đúng thứ tự; mỗi bước là một phiên đăng nhập mới. "
          f"Đo ở {C['widths'][0]} px, {C['widths'][1]} px và {C['widths'][2]} px, sáng và tối: {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}, không lỗi, không mẫu chưa đo được, không chuyển động đang chạy, không cuộn ngang; {V['shots']} ảnh chụp thẻ. "
          f"Thời gian từ thao tác tới danh sách (ms): báo {STEP['report_to_list_ms']}, giao owner {STEP['owner_to_list_ms']}, tiếp nhận {STEP['acknowledge_to_list_ms']}, xác nhận {STEP['confirm_to_list_ms']}, đóng {STEP['resolve_to_list_ms']} (Chromium {V['browser']}). "
          f"Phép thử cổng khởi động: điều kiện «dòng support desk cài đủ» chuyển vào `migrations/support_contract.py` (hàm `support_installed`: bảng `amc_acl.support_versions` có và chỉ giữ phiên bản 1); hàm mới của `tests/test_support_desk.py` dựng {C['fence_states']} trạng thái cài dở (bỏ bảng phiên bản, đổi phiên bản, thêm phiên bản 2), "
          f"mỗi trạng thái trong một giao dịch của chủ migration bị hoàn lại, chạy đúng `prepare_database` với vai `amc_runtime` trên kết nối đó và đòi lỗi «Run the migration publisher to install the support desk»; lab cài đủ là đối chứng. "
          f"Tài liệu: dòng SAA-09 ở `docs/PR9-TRACEABILITY.md` sang `in_progress` và một đoạn ở đầu `docs/IMPLEMENTATION_STATUS.md`, ghi rõ sandbox, chạy cục bộ, chưa có CI, chưa nghiệm thu. "
          f"Lỗi thật tìm được bằng hành trình: sau «Tiếp nhận» nút biến mất và tiêu điểm không về đâu cả (đã sửa: về tiêu đề sự cố). Lỗi của phép thử, đã sửa: thiếu dòng import fixture `client` của `tests/browser_c3_content_gate.py` nên `api` nhận fixture cùng tên của `tests/conftest.py` (một kết nối SQLite chia sẻ cho mọi luồng; ở {J['server_error_runs']} lần chạy có ngoại lệ ở máy chủ cục bản, lần cuối là lần chạy thứ {J['server_error_last']}); "
          f"đọc kiểu ngay sau khi đổi nền (chuyển tiếp {d(J['tiny'])} ms của chế độ giảm chuyển động chưa xong); đợi danh sách animation rỗng thay vì đợi không còn animation đang chạy; selector đo khớp hai thẻ ở màn nhân viên. "
          f"Tệp phép thử của module nay có {C['tests']} hàm; lượt bỏ qua của bộ mặc định thêm {N['added_skipped']} vì hàm cổng khởi động chỉ chạy khi `AMC_TEST_PG=1`. Fingerprint runtime `{FP}` ghi sau khi đổi `app/database.py` và `migrations/support_contract.py`. "
          f"Chưa có: thông báo khi vỡ hạn; bảy tệp liên quan của lượt {N['prev']} không chạy lại trên lab trong lượt này; hạng mục chưa đóng. | `{CODE}` (giao diện, hành trình, cổng khởi động, phép thử, tài liệu, tệp khóa runtime), commit ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: rà của người phản biện theo sáu tiêu chí rồi đóng AD-06, mở AD-07 |")
c.decision(f"| {DAY['day']} | Giao owner của sự cố bằng ô nhập mã thành viên nội bộ | Chưa có endpoint liệt kê thành viên của tenant; bàn kinh doanh đã làm thế | Thêm endpoint liệt kê thành viên cho nhân viên (mở thêm một đường đọc danh bạ nội bộ) | Người dùng phải chép mã thành viên từ chỗ khác; mã sai trả lỗi không tìm thấy | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Điều kiện khởi động của dòng support desk thành hàm `support_installed` trong `migrations/support_contract.py`; phép thử dựng trạng thái cài dở trong một giao dịch bị hoàn lại của chủ migration rồi chạy `prepare_database` với vai `amc_runtime` trên chính kết nối đó | Cùng một điều kiện cho khởi động và cho phép thử; không đụng lab dùng chung, không cần quyền của vai runtime | Giữ điều kiện trong `app/database.py` và chỉ đo câu SQL; hay ghi đè điều kiện trong phép thử (không chứng minh được đường khởi động thật) | Phép thử cần DSN của chủ migration (`AMC_MIGRATION_DSN`, cơ sở dữ liệu `amc_test`) | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Giữ AD-06 ở IN_PROGRESS sau khi đã đủ giao diện, cổng khởi động và tài liệu; đóng ở lượt {N['next_run']} sau rà của người phản biện theo sáu tiêu chí của giai đoạn | Đóng hạng mục cần rà từng tiêu chí có bằng chứng (trước hết tiêu chí 3 về sự kiện audit), việc ấy xứng đáng có một lượt riêng | Đóng ngay trong lượt này | Một lượt nữa cho hạng mục | Vòng tự động |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['lab']['passed']} đạt ({d(LAB['lab']['seconds'])} s); "
          f"lần chạy thử đầu của hàm cổng khởi động: {LAB['fence_try']['passed']} đạt, {LAB['fence_try']['failed']} lỗi (gọi `begin()` trên kết nối đã tự mở giao dịch), lần thứ hai {LAB['fence_again']['passed']} đạt. "
          f"Hành trình Chromium: {J['attempts']} lần chạy thử, trong đó {len(J['passed'])} đạt và {len(J['failed'])} lỗi; bản cuối của phép thử chạy {J['final_runs']} lần liền trước commit (từ lần thứ {J['final_first']}) và một lần trên cây đã commit, tất cả đạt; sau khi import đúng fixture không còn ngoại lệ nào ở máy chủ cục bộ. "
          f"Ruff trên bốn thư mục đạt. Fingerprint runtime `{FP}` ghi sau khi đổi `app/database.py` và `migrations/support_contract.py` |")
c.lesson("Trong phép thử duyệt của repo này, dòng `from browser_c3_content_gate import client` không chỉ tránh cảnh báo nhập khẩu: nó làm fixture `api` nhận cơ sở dữ liệu tệp, mỗi yêu cầu một kết nối. Thiếu dòng đó, fixture `client` cùng tên của `tests/conftest.py` chia sẻ một kết nối SQLite cho mọi luồng và máy chủ cục bộ trả lỗi ngẫu nhiên ở khối đọc phiên và đọc thành viên. Trước khi sửa fixture chung, tìm xem kết nối đang được ai dùng: in ra lớp của pool và các kết nối đang được mượn.")
c.lesson("Ở chế độ giảm chuyển động, mọi chuyển tiếp chỉ dài một phần trăm miligiây nhưng vẫn tồn tại: đọc kiểu ngay sau khi đổi nền sẽ thấy nền cũ, và chuyển tiếp đã kết thúc có thể ở lại trong `document.getAnimations()` khi trang không vẽ khung hình. Đợi tới khi không còn animation đang chạy rồi mới đo; một danh sách rỗng không phải điều kiện đợi được.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
if not DRY:
    facts = {"head": H["head"], "at": AT, "day": DAY["day"], "run": N["run"], "default": D, "lab": LAB["lab"], "journey": B["journey"], "code": C, "fingerprint": FP,
             "fingerprints": L["fingerprints"], "growth": GROWN["growth"], "ui": {key: V[key] for key in ("readings", "min_ratio", "max_samples", "shots", "widths", "themes", "browser")},
             "steps": STEP, "attempts": {key: J[key] for key in ("attempts", "server_error_runs", "final_runs", "final_passed")}}
    (W / "evidence" / "AD-06" / f"closing-facts-{N['run']}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(c.write())

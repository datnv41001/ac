"""Run 69: the subscription page of AD-08 (SAA-05) with its Chromium journey, then AD-08 is closed at L3 in the lab after the six stage
criteria of ledger section 9 are checked one by one: its sheet leaves section 8 for archive part E with «Kết quả» and «Thách thức
dành cho người phản biện», and the two module docs state the level, what is not done and the decisions waiting for the owner (written
after the ledger, by r69_docs.py --close). The records are short (decision of the seventh review): the work is described once, in
the journal row; every other row gets one sentence. Every number comes from the test logs, the observations file, the lock logs or
the ledger row it replaces; the day is read from the clock.
Usage: r69.py <repo> <W> [--dry]"""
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
PREFIX, CODE, PREV = "AD-08b", "10f6481", "0fadd54"
BRIEF = "### AD-08 · SAA-05 Subscription & Billing trong sandbox"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
UI = W / "evidence" / "AD-08" / "browser-committed"
UI_PRE = W / "evidence" / "AD-08" / "browser"
SIGNAL_TEST = "test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted"
NEGATIVE_TEST = "test_only_staff_of_this_tenant_read_change_cancel_or_grant_work"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none"
c = Closing(repo, W, DRY, "r69")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
NOW = datetime.now()


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 69 → «sáu mươi chín»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


# --- facts from logs, files and Git ----------------------------------------------------------------------------------------------------------
D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0, D
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and f"tree {CODE} uncommitted=0" in c.log(f"{PREFIX}-ruff.log")
B = c.pytest_log(f"{PREFIX}-browser.log", tree=CODE)["pytest"]
assert (B["passed"], B["skipped"], B["exit"]) == (3, 0, 0) and "failed" not in B["line"], B
c.fact(journey_seconds_text=str(B["seconds"]).replace(".", ","))


def observations(folder):
    data = json.loads((folder / "browser-observations.json").read_text(encoding="utf-8"))
    assert all((row["contrast_failures"], row["unresolved"], row["running_motion"], row["reflow"]) == (0, 0, 0, True) for row in data["readings"]), data["readings"]
    return data


OBS, OBS_PRE = observations(UI), observations(UI_PRE)
ratios = [row["minimum_ratio"] for row in OBS["readings"]]
V = c.fact(browser=OBS["browser"], steps=OBS["steps"], readings=len(OBS["readings"]), min_ratio=min(ratios), min_ratio_text=f"{min(ratios):.3f}".replace(".", ","),
           max_samples=max(row["text_samples"] for row in OBS["readings"]), shots=len(list(UI.glob("*.png"))), shots_pre=len(list(UI_PRE.glob("*.png"))),
           widths=tuple(w for w, _ in OBS["viewports"]), themes=len(OBS["themes"]), stages=sorted({row["stage"] for row in OBS["readings"]}))
assert (V["readings"], V["shots"], V["shots_pre"], V["widths"], V["themes"], len(V["stages"])) == (36, 36, 36, (1440, 820, 390), 2, 6), V
assert (len(OBS_PRE["readings"]), sorted({row["stage"] for row in OBS_PRE["readings"]})) == (V["readings"], V["stages"]), "the run before the commit measured the same screens"
assert (OBS_PRE["browser"], OBS["browser"]) == (V["browser"], V["browser"])


def verdict(path):
    """`passed` or `failed` from the last pytest summary line of one journey log."""
    line = next((l for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed)", l)), "")
    return "passed" if " passed" in line and "failed" not in line else "failed"


numbered = sorted(((int(re.search(r"-(\d+)\.log$", p.name).group(1)), p) for p in (W / "logs").glob(f"{PREFIX}-browser-[0-9].log") if re.search(r"-\d+\.log$", p.name)))
attempts = {n: verdict(p) for n, p in numbered}
J = c.fact(attempts=len(numbered), passed=sorted(n for n, v in attempts.items() if v == "passed"), failed=sorted(n for n, v in attempts.items() if v == "failed"))
assert (J["attempts"], J["passed"], J["failed"]) == (4, [4], [1, 2, 3]), J
texts = {n: p.read_text(encoding="utf-8", errors="replace") for n, p in numbered}
assert "exact=True" in texts[1], "attempt 1: the journey called the label with exact=True"
assert "Locator expected to have text" in texts[2] and "#billing-notice" in texts[2], "attempt 2: the notice after the action stayed empty (the page)"
assert "Right contains one more item" in texts[3], "attempt 3: the journey listed one plan too many among those still selectable"
# The ledger of this run was read in full by a read-only reader (the wrapped copy) and checked by this session against the records commit of run 68.
WRAPPED = c.fact(wrapped_lines=(W / "tmp" / "r69-ledger-wrapped.txt").read_text(encoding="utf-8").count("\n"))["wrapped_lines"]
BEFORE = c.log(f"{PREFIX}-lock-check-before.log")
FP_LINE = re.search(r"fingerprint\s+: ([0-9a-f]{64})", BEFORE).group(1)
assert "RESULT: APPROVED" in BEFORE and re.search(r"already recorded\s+: True", BEFORE), BEFORE[:200]
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
L = c.fact(fingerprints=len(registry), fp_short=FP_LINE[:12], appends=len(list((W / "logs").glob(f"{PREFIX}-lock-append*.log"))))
assert L["appends"] == 0 and FP_LINE in registry and list(registry)[-1] == FP_LINE, L
FP_ROW = c.rows[c._line("| Fingerprint runtime |")]
assert f"fingerprint mới nhất `{L['fp_short']}`" in FP_ROW and f"{L['fingerprints']} fingerprint trong tệp khóa" in FP_ROW, (L, FP_ROW[:160])
TEST = (repo / "tests" / "test_billing.py").read_text(encoding="utf-8")
APP = (repo / "app" / "billing.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "billing" / "001_subscription.sql").read_text(encoding="utf-8")
JOURNEY = (repo / "tests" / "browser_billing.py").read_text(encoding="utf-8")
PAGE = (repo / "app" / "static" / "billing-desk.js").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, user, "(billing\.[a-z_]+)"', APP)
tested = set(re.findall(r'"(billing\.[a-z_]+)"', TEST))
breakdown = (repo / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8")
SIGNAL = re.search(r"\| SAA-05 \| Subscription & Billing \| WF-24 \| Đặc tả \| ([^.]+\.) ([^.]+\.) \|", breakdown)
signal = SIGNAL.group(1) + " " + SIGNAL.group(2)
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), events=len(events), event_names=events,
           operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", APP, re.M)),
           tables=len([name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", SQL) if not name.endswith("_versions")]),
           policies=len(re.findall(r"CREATE POLICY", SQL)), journey_stages=len(re.findall(r'\baudit\(\w+, "', JOURNEY)), signal_test=SIGNAL_TEST,
           negative_test=NEGATIVE_TEST, audit_test=AUDIT_TEST, stage=3, fields=15, code="SAA-05", next_module="MKT-14")
assert (C["tests"], C["events"], C["operations"], C["tables"], C["policies"], C["journey_stages"]) == (5, 4, 6, 4, 9, 6), C
assert len(events) == len(set(events)) and set(events) == tested == {"billing.subscribed", "billing.plan_changed", "billing.canceled", "billing.work_granted"}, (sorted(tested), events)
assert all(name in TEST for name in (SIGNAL_TEST, NEGATIVE_TEST, AUDIT_TEST)), "the three tests named in the result"
assert "UPDATE billing_plans SET grants_per_period = 999" in TEST and "client_viewer" in APP, "the catalogue guard and the client contact rule are tested"
for name in ("app/static/billing-desk.js", "app/static/billing-desk.css", "tests/browser_billing.py"):
    assert (repo / name).exists(), name
assert "r==='client_viewer'" in PAGE and "draft.key" in PAGE and "e.status!==409 && e.status!==403" in PAGE, "the page keeps its three rules"
ROLES = json.loads((repo / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
WORKFLOWS = json.loads((repo / "catalog" / "workflows.json").read_text(encoding="utf-8"))
TRACE = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
PR9_TABLE = TRACE[TRACE.index("## 49 module"):] if "## 49 module" in TRACE else ""
module_ids = sorted(set(re.findall(r"\b(?:SAA|AGY|MKT|[A-Z]{3,4})-\d\d\b", PR9_TABLE.split("\n## ")[0])))
K = c.fact(roles=len(ROLES), workflows=len(WORKFLOWS), modules=len(module_ids))
assert (K["roles"], K["workflows"], K["modules"]) == (37, 24, 49), K
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [68, 68, 0, 12, 2, 3], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở lượt (\d+); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("8", "9", "74", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
c.fact(review8_at=sched.group(1), review8_day=sched.group(2), review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), review8_run=int(sched.group(5)),
       r32_at=sched.group(6), r32_day=sched.group(7), next_r32=int(sched.group(8)))
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, review_no=8, next_review_no=9, review8_run=74, next_r32=97, prefix=PREFIX, code=CODE, prev_code=PREV,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1123, 707, 416, 43, "752e3d6", "13/12/2026"), N
# The journey is not collected by the default suite and this run adds no function to it: the floor keeps its numbers.
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (0, 0, 0), N
assert (N["run"], N["prev"], N["next_run"], N["review8_run"], N["next_r32"], N["next_review_no"]) == (69, 68, 70, 74, 97, 9), N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 68, one commit below HEAD (the code); it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {CODE: sorted(["app/static/app.js", "app/static/billing-desk.css", "app/static/billing-desk.js", "app/static/design-system.css", "app/static/index.html",
                               "app/static/interface-icons.svg", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md", "tests/browser_billing.py"])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
assert (words(N["run"]), words(values[3])) == ("sáu mươi chín", "mười hai"), (words(N["run"]), words(values[3]))
STEP = V["steps"]
assert sorted(STEP) == sorted(["subscribe_to_card_ms", "grant_to_card_ms", "change_to_card_ms", "stale_change_to_card_ms", "cancel_to_card_ms", "ended_to_card_ms"]), STEP
W0, W1, W2 = V["widths"]
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"ba hành trình Chromium `tests/browser_billing.py`, `tests/browser_commercial.py` và `tests/browser_support_desk.py` trên cây đã commit: {B['passed']} đạt ({d(B['seconds'])} s)")
FP = L["fp_short"]
c.fact(status=[403, 404, 409])

# --- the sheet grows by one sentence per field, then leaves ledger section 8 for archive part E -------------------------------------
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5, before
for k in range(h, e):
    trust_text(c.rows[k])


def grow(field, text):
    c.brief(BRIEF, field, text)


grow("6. Scope", f"Tiến độ lượt {AT}: giao diện của module có mã (`{CODE}`): mục điều hướng «Thuê bao và mức dùng» chỉ cho nhân viên, màn `billing` trong workspace, trang thuê bao với thao tác theo vai.")
grow("10. Acceptance criteria", f"Tiến độ lượt {AT}: giao diện đạt ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}; không cuộn ngang; giảm chuyển động); bộ mặc định trên sàn; sáu tiêu chí của giai đoạn đối chiếu ở «Kết quả» dưới đây; đóng ở mức L3 trong lab.")
grow("11. Test requirements", f"Tiến độ lượt {AT}: thêm `tests/browser_billing.py` (không thuộc bộ mặc định, chạy riêng bằng tên; {len(V['stages'])} màn đo: chưa có thuê bao, sau đăng ký, sau cấp việc, sau đổi gói, sau hủy, sau khi kết thúc), {J['attempts']} lần chạy thử trước commit: {len(J['passed'])} đạt, {len(J['failed'])} lỗi, trong đó một lỗi của trang (thông báo sau một thao tác không hiện vì biến ghi ngoài phạm vi của hàm) và hai lỗi của phép thử (gọi nhãn với `exact=True`, liệt kê sai các gói còn chọn được sau khi đổi gói).")
grow("14. Required evidence", f"Thêm ở lượt {AT}: `$W/evidence/AD-08/browser/` và `$W/evidence/AD-08/browser-committed/` (mỗi thư mục {V['shots']} ảnh chụp trang và `browser-observations.json`; thư mục thứ hai chạy trên cây đã commit), `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*` (không kể tệp chứa token).")
grow("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-08 đóng; lượt {N['next_run']} mở `AD-09` ({C['next_module']} PR & Influence trong sandbox) với phiếu ở mục 8 trước khi làm; phần ngoài tín hiệu nghiệm thu của SAA-05 lập hạng mục riêng khi bắt đầu.")
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
# The measure promised by the seventh review is the growth of a long field per run; the sheet leaves the ledger in this run, so its length is no longer bounded.
assert len(GROWN) == 5 and max(GROWN.values()) <= 1500, (GROWN, after)
sheet = list(c.rows[h:e])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[1] == "" and sheet[2].startswith("Phiếu mở lúc") and sheet[3] == "" and sheet[4].startswith("Ưu tiên bậc") and sheet[5] == "", sheet[:3]
assert sheet[6] == "| Trường | Nội dung |" and sheet[7] == "|---|---|" and sheet[8].startswith("| 1. Task ID |") and sheet[17].startswith("| 10. Acceptance criteria |") and sheet[22].startswith("| 15. Stop, rollback, handoff |"), [line[:40] for line in sheet[6:9] + sheet[16:18] + sheet[22:]]
assert c.rows[h - 1] == "" and c.rows[e - 1] == "" and c.rows[e].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[e][:30])
trust_text(*sheet)
del c.rows[h:e]
OPENED = git("log", "--format=%h", "-S", BRIEF, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert f"phiếu 15 trường (`{OPENED}`)" in c.rows[c._line("| Lượt trước |")], OPENED
CLOSING = (f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab; một hành trình Chromium trên máy phát triển); không phải nghiệm thu nghiệp vụ. "
           f"Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab trong lượt có giao diện (lượt thứ hai của hạng mục). Sáu tiêu chí của giai đoạn bốn module (mục 9 của sổ lúc đóng), đối chiếu cho module này: "
          f"(1) phép thử `{SIGNAL_TEST}` đi hết tín hiệu nghiệm thu «{signal}» (đăng ký, cấp việc tới hạn mức rồi bị từ chối, gửi lại không tính hai lần, đổi gói, qua cuối kỳ thì một lần cấp việc đối chiếu trước, hủy, còn quyền tới hết kỳ, kết thúc), đạt trên SQLite (bộ mặc định của lượt này) và trên PostgreSQL lab (số đo ở lượt {N['prev']}, mã của module không đổi từ đó; tệp `tests/test_billing.py`: {C['tests']} hàm phép thử); "
          f"(2) {C['tables']} bảng của module có {C['policies']} chính sách dòng trên PostgreSQL và phép thử âm `{NEGATIVE_TEST}`: người của tenant khác và người liên hệ của khách (kể cả của khách khác trong cùng tenant) không đọc, đổi gói, hủy hay cấp việc được (gửi hai lần, không ghi gì, có đối chứng), ở API và ở SQL thô (phần SQL thô đo trên lab ở lượt {N['prev']}); vai runtime không sửa được danh mục gói; "
          f"(3) phép thử `{AUDIT_TEST}`: {C['events']} thao tác ghi của nhân viên (đăng ký, đổi gói, hủy, cấp việc), mỗi thao tác đúng một sự kiện audit, và một yêu cầu gửi lại không để lại sự kiện; tắt ghi audit trong bộ nhớ thì phép thử đỏ ở cả hai nhánh (đo ở lượt {N['prev']}); "
          f"(4) giao diện trong workspace, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}): chủ tenant chọn gói bằng phím rồi đăng ký, đổi gói, hủy; nhân viên cấp việc, kể cả sau khi hủy; trang của chủ tenant mở từ trước bị từ chối trên những gì nó còn hiện và tải lại; hết kỳ thì cấp việc bị từ chối và trang hiện thuê bao đã kết thúc; người xem không có nút nào; người liên hệ của khách không có lối vào trang; "
          f"(5) ruff đạt; bộ mặc định {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi (không đổi sàn: lượt này không thêm phép thử vào bộ mặc định); fingerprint `{FP}` ghi ở lượt {N['prev']}, không đổi trong lượt này vì chỉ có tệp tĩnh của giao diện và tài liệu đổi; "
          f"(6) hai tài liệu của module (`docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`) ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án. Hạn chế còn mở: ở phần «Thách thức» ngay dưới.")
CHALLENGE = ("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên; mọi lượt của hạng mục do cùng một phiên làm việc viết và tự đối chiếu sáu tiêu chí; chưa có người phản biện độc lập. "
             "(2) Mức L3 trong lab: chưa có người dùng thật, chưa có khách thật, chưa có nghiệm thu nghiệp vụ. "
             "(3) Cổng cấp việc là một đơn vị của module, chưa nối vào đường điều phối thật: một tenant chưa có thuê bao vẫn dùng các đường khác như trước; đọc «cấp việc» của sandbox thành cổng thật là đọc quá mức. "
             "(4) Gói chỉ mang một hạn mức (số lần cấp việc mỗi kỳ) và không có giá; đổi gói có hiệu lực từ kỳ kế và hủy giữ quyền tới hết kỳ là cách đọc của vòng tự động khi chưa có nhà cung cấp thanh toán, chưa phải quyết định của chủ dự án. "
             "(5) Hạng mục đóng, nhưng module SAA-05 mới có tín hiệu nghiệm thu: nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, bảng điều khiển gói của người vận hành còn mở, cần hạng mục riêng; đọc «SAA-05 đã làm xong» là đọc quá mức. "
             "(6) Phép thử âm chứng minh bằng mã trạng thái kèm đối chứng dương; đường dương cho người dùng chỉ được cho thấy bởi một hành trình Chromium với tài khoản tổng hợp, chạy trên máy phát triển, không thuộc bộ mặc định và không có CI. "
             "(7) Hành trình duyệt đặt đồng hồ của module: mốc hết kỳ trong hành trình không phải thời gian thật đã trôi; phép thử chứng minh trang theo đúng đồng hồ mà mã đọc, chưa chứng minh một kỳ trôi qua trên máy chủ chạy thật. "
             "(8) Trang không tự đổi khi kỳ hết hạn: người dùng chỉ thấy thuê bao đã kết thúc khi tải lại trang hoặc khi một lần cấp việc bị từ chối và trang tải lại. "
             "(9) Thông báo lỗi trên trang là thông điệp tiếng Anh của máy chủ đặt sau một cụm tiếng Việt. "
             "(10) Bộ PostgreSQL đầy đủ chưa chạy lại sau các thay đổi của AD-07 và AD-08 (chạy lại khi kết thúc giai đoạn); trong lượt đóng chỉ phép thử lab của ba tệp của module hỗ trợ, của module thương mại và của module thanh toán có số đo, ở lượt trước. "
             "(11) Hành trình duyệt đo ở chế độ giảm chuyển động; chưa đo ở chế độ chuyển động đầy đủ.")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f - 1] == "" and c.arows[f - 2].startswith("**Thách thức dành cho người phản biện.**") and c.arows[f - 3] == "" and c.arows[f - 4].startswith("**Kết quả.**"), c.arows[f - 4][:40]
assert not any(line.startswith("### AD-08 ") for line in c.arows), "AD-08 already has a sheet in the archive"
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f - 1:f - 1] = BLOCK
assert c.arows[next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động")) - 1] == ""
c.fact(opened=OPENED, block=len(BLOCK))

# --- ledger sections 7, 0, 9, 11, 12 ---------------------------------------------------------------------------------------------------------
c.swap("| AD-08 |", "còn giao diện và phần đóng | IN_PROGRESS |",
       "giao diện trong workspace với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím; đóng ở mức L3 trong lab sau khi đối chiếu sáu tiêu chí của giai đoạn, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 18, 37, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
trust_text(c.rows[c._line("**M3 chốt lúc 01:00 ngày")])
c.swap("**M3 chốt lúc 01:00 ngày", "Từ lúc chốt, AD-55, AD-06 và AD-07 đã đóng ở mức L3 trong lab (AD-07 đóng ở lượt 09:45 ngày 13/12/2026); việc hiện tại là AD-08 và AD-09.",
       f"Từ lúc chốt, AD-55, AD-06, AD-07 và AD-08 đã đóng ở mức L3 trong lab (AD-07 đóng ở lượt 09:45 ngày 13/12/2026, AD-08 đóng ở lượt {AT} ngày {DAY['day']}); việc hiện tại là AD-09.")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-08 (SAA-05 Subscription & Billing trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}, trong lượt có giao diện và hành trình Chromium, sau khi đối chiếu sáu tiêu chí của giai đoạn "
          f"(chi tiết ở bảng lượt và phần E của lưu trữ; thách thức phản biện ở ngay dưới phiếu). Lượt kế lấy khóa với mã `AD-09` ({C['next_module']} PR & Influence trong sandbox), lập phiếu ở mục 8 trước khi làm. "
          f"Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = re.search(r"`AD-08` \(SAA-05 Subscription & Billing, sandbox;.*?xem trường 15 của phiếu\),", c.rows[c._line("| Việc kế |")]).group(0)
c.fact(opened_in=68)
c.swap("| Việc kế |", OPEN, f"`AD-08` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E; phần ngoài tín hiệu nghiệm thu của SAA-05 lập hạng mục riêng khi bắt đầu),")
OLD_MODELS = re.search(r"\(mẫu: `\$W/tmp/r67\.py.*?lần rà 32\)", c.rows[c._line("| Việc kế |")]).group(0)
assert OLD_MODELS.count("`$W/tmp/r67.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục,") == 1, OLD_MODELS
NEW_MODELS = OLD_MODELS.replace("`$W/tmp/r67.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục,",
                                f"`$W/tmp/r67.py` và `$W/tmp/r{N['run']}.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục,")
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", NEW_MODELS)}))
c.swap("| Việc kế |", OLD_MODELS, NEW_MODELS)
c.pipe("| Việc kế |", f"AD-08 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E).")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-08` (DONE), không gọi mô hình. Giao diện của module thanh toán trong workspace với hành trình Chromium và hai dòng tài liệu SAA-05 (`{CODE}`), "
          f"rồi đối chiếu sáu tiêu chí của giai đoạn và đóng AD-08 ở mức L3 trong lab: phiếu chuyển sang lưu trữ phần E, mô tả ở bảng lượt. {RESULTS} |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {sched.group(3)}), lần thứ {sched.group(4)} mở ở lượt {sched.group(5)}; "
          f"lần rà 32 gần nhất ở đầu lượt {sched.group(6)} ngày {sched.group(7)} (lần thứ hai), lần kế ở đầu lượt {sched.group(8)} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, review_note)
# The fingerprint row still says «in this run» about the appends of run 68.
c.swap("| Fingerprint runtime |", "Trong lượt này fingerprint được ghi trước mỗi lần chạy migrate của lab",
       f"Trong lượt {N['prev']} fingerprint được ghi trước mỗi lần chạy migrate của lab")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-08, nay ở lưu trữ phần E."
assert floor_row.count("Lý do ghi ở trường 11 của phiếu AD-08.") == 1
second = floor_row.index("Lý do ghi ở trường 11 của phiếu AD-08.", old.end()) + len("Lý do ghi ở trường 11 của phiếu AD-08.")
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (không thêm phép thử thu thập: lượt này chỉ đổi tệp tĩnh của giao diện và tài liệu; tệp `tests/browser_billing.py` không thuộc bộ mặc định, chạy riêng bằng tên; "
       f"không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): không đổi. {KEEP}")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Trong lượt {AT} (AD-08 có giao diện rồi đóng): bộ này vẫn chưa chạy lại sau các thay đổi của AD-07 và AD-08, chạy lại khi kết thúc giai đoạn bốn module; lượt này không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`, nên phép thử lab của ba tệp phép thử của module không chạy lại (số đo gần nhất ở trên)")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa với mã `AD-09` ({C['next_module']} PR & Influence trong sandbox; lượt đó không mở đầu bằng review, lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}): "
          f"lập phiếu {C['fields']} trường ở mục 8 trước khi làm rồi commit; đọc tín hiệu nghiệm thu của module ở `docs/AMC-WORK-BREAKDOWN.md` (dòng {C['next_module']}, workflow và các vai liên quan), đoạn «Tiêu chí của giai đoạn bốn module» ở mục 9, phần E và phần F của Master Instructions; "
          f"kiểm kê mã đã có của module trước khi viết (đếm bằng script); làm theo sáu tiêu chí của giai đoạn: migration có RLS, API, phép thử âm liên tenant và brand, giao diện cho đúng người nhận, tài liệu. "
          f"Bắt đầu bằng: phiếu AD-08 đã đóng ở lưu trữ phần E (mẫu một phiếu của giai đoạn này, kèm «Kết quả» và «Thách thức dành cho người phản biện»), `$W/tmp/r68_brief.py` và `$W/tmp/r68.py` (lượt mở một module: phiếu, dữ liệu, API, phép thử), `$W/tmp/r{N['run']}.py` (lượt giao diện rồi đóng hạng mục), "
          f"`app/billing.py`, `app/static/billing-desk.js` và `migrations/billing/001_subscription.sql` (mẫu một module của giai đoạn này: một dòng migration riêng, chính sách dòng, cổng khởi động, trang trong workspace). Mỗi module có thể mở, làm giao diện và đóng trong ít lượt hơn khi sáu tiêu chí đã đủ bằng chứng (AD-07 và AD-08 đóng trong lượt có giao diện). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")
c.swap(f"| SAA-05 ở sandbox (AD-08, lượt", "chưa có giao diện nên chưa rà và chưa đóng",
       f"giao diện có từ lượt {AT}; hạng mục AD-08 đóng ở mức L3 trong lab, phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng")
OLD_TEST = (f"Mặc định {old.group(4)} phép thử trên SQLite: {old.group(5)} đạt, {old.group(6)} bỏ qua, 0 lỗi, 0 xfail, {old.group(7)} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; "
            "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06 và AD-07, nay ở lưu trữ phần E, và của phiếu AD-08).")
assert c.rows[c._line("| Kiểm thử |")].count(OLD_TEST) == 1, OLD_TEST
c.swap("| Kiểm thử |", OLD_TEST,
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07 và AD-08, nay ở lưu trữ phần E).")
OPENED_TXT = "AD-08 mở ở lượt 10:02 ngày 13/12/2026 và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại hai module còn lại trong sandbox (AD-08 và AD-09);"
assert c.rows[c._line("| Giai đoạn |")].count(OPENED_TXT) == 1, OPENED_TXT
c.swap("| Giai đoạn |", OPENED_TXT,
       f"AD-08 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}; hiện tại một module còn lại trong sandbox (AD-09);")
c.tail("| Kế tiếp |", f"(`{old.group(3)}`)",
       f"(`{old.group(3)}`); Lượt {N['run']} ({AT}): giao diện của module thanh toán với hành trình Chromium và đóng AD-08 ở mức L3 trong lab (`{CODE}`)")

# --- the archive: the journal row, two decisions, one measurement row; two lessons ------------------------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-08 | Giao diện của module thanh toán (`{CODE}`): mục điều hướng «Thuê bao và mức dùng» chỉ cho nhân viên, không có trong danh mục của người liên hệ của khách; màn `billing` trong workspace (`app/static/billing-desk.js`, `app/static/billing-desk.css`): "
          f"danh mục gói, thẻ thuê bao ghi trạng thái, kỳ hiện tại, mức dùng của kỳ, gói chờ, tổng số lượt đã cấp và lịch sử các kỳ; biểu mẫu đăng ký khi chưa có thuê bao. "
          f"Mỗi thao tác chỉ hiện cho vai mà API chấp nhận: chủ tenant và admin thấy đổi gói (chỉ các gói khác gói đang dùng và gói đang chờ) và hủy (ô xác nhận nêu lúc thuê bao hết hiệu lực), nhân viên từ vai editor thấy cấp việc, người xem không có nút nào; khi thuê bao đã kết thúc không còn biểu mẫu cấp việc. "
          f"Khóa yêu cầu của một bản nháp giữ nguyên cho tới khi bản đó được cấp, nên gửi lại không tính hai lần. Khi máy chủ trả 409 hoặc 403 (trang đã lỗi thời), trang tải lại trước rồi mới đề xuất thao tác kế; lỗi khác giữ nguyên những gì đã gõ. Sau mỗi thao tác, tiêu điểm bàn phím về nút vừa bấm hoặc về tiêu đề thẻ; mọi chữ ghi bằng `textContent`. "
          f"Hành trình `tests/browser_billing.py` (không thuộc bộ mặc định, đặt đồng hồ của module): chủ tenant chọn gói bằng phím mũi tên rồi đăng ký; nhân viên cấp việc hai lần; trang thứ hai của chủ tenant, mở từ trước, bị từ chối sau khi gói đổi và một lần nữa sau khi hủy, mỗi lần tải lại; chủ tenant đổi gói rồi hủy; nhân viên vẫn cấp việc sau khi hủy; qua cuối kỳ thì cấp việc bị từ chối và trang hiện thuê bao đã kết thúc; người xem không có nút nào; người liên hệ của khách không có lối vào trang và nhận 404 ở API; phép thử ở cuối đọc lại qua API. "
          f"Đo ở {W0} px, {W1} px và {W2} px, sáng và tối, ở {len(V['stages'])} màn (chưa có thuê bao, sau đăng ký, sau cấp việc, sau đổi gói, sau hủy, sau khi kết thúc): {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}, không lỗi, không mẫu chưa đo được, không chuyển động đang chạy, không cuộn ngang; {V['shots']} ảnh chụp trang. "
          f"Thời gian từ thao tác tới thẻ (ms): đăng ký {STEP['subscribe_to_card_ms']}, cấp việc {STEP['grant_to_card_ms']}, đổi gói {STEP['change_to_card_ms']}, đổi gói ở trang cũ bị từ chối {STEP['stale_change_to_card_ms']}, hủy {STEP['cancel_to_card_ms']}, cấp việc sau khi hết kỳ bị từ chối {STEP['ended_to_card_ms']} (Chromium {V['browser']}). "
          f"{J['attempts']} lần chạy thử trước commit: {len(J['passed'])} đạt, {len(J['failed'])} lỗi; một lỗi của trang (thông báo sau một thao tác gán vào một tên ngoài phạm vi của hàm nên không hiện) và hai lỗi của phép thử (gọi nhãn với `exact=True`, liệt kê sai các gói còn chọn được sau khi đổi gói). "
          f"Rồi đối chiếu sáu tiêu chí của giai đoạn với bằng chứng; hai tài liệu của module ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án, và sửa một câu bị lặp ở đoạn AGY-03 do lượt {N['prev'] - 1} để lại; phiếu chuyển sang phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»; hạng mục ghi DONE. "
          f"Fingerprint `{FP}` không đổi (chỉ tệp tĩnh và tài liệu). Không chạy lại trong lượt này: bộ PostgreSQL đầy đủ, ba tệp phép thử trên lab (số đo của lượt trước). "
          f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng bao), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']}: không có điều kiện dừng hay chặn; hai chỗ lệch câu chữ đã biết (giờ đóng AD-36 ở mục 0 và ở mục 7; «lượt 10:02» là lúc mở hạng mục trong lượt {N['prev']}, «10:32» là nhãn của lượt đó) được giữ nguyên và báo ở phần giới hạn của lượt. "
          f"| `{CODE}` (giao diện, hành trình, tài liệu của module), commit tài liệu lúc đóng và commit sổ, lưu trữ, bài học của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: mở `AD-09` ({C['next_module']}) với phiếu ở mục 8 trước khi làm |")
c.decision(f"| {DAY['day']} | Trên trang thuê bao, khi máy chủ trả 409 (thuê bao đã đổi) hoặc 403 (kỳ đã hết hoặc hết lượt, và máy chủ đã đối chiếu các kỳ) thì trang tải lại trước; lỗi khác giữ nguyên những gì đã gõ; một bản nháp giữ khóa yêu cầu cho tới khi được cấp | Sau khi máy chủ đối chiếu hoặc thuê bao đã đổi, những gì trang hiện không còn đúng; một bản nháp gửi lại không được tính hai lần, một bản nháp đã đổi là một yêu cầu khác | "
           "Chỉ hiện thông báo và để người dùng tự tải lại | Một lần cấp việc bị từ chối vì hết lượt làm mất chữ vừa gõ (chấp nhận: lúc đó không còn gì để cấp trong kỳ) | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Biểu mẫu cấp việc không hiện khi thuê bao đã kết thúc nhưng vẫn hiện khi kỳ đã hết lượt | Thuê bao đã kết thúc thì không bao giờ cấp được nữa; hạn mức tính theo kỳ, kỳ mới có thể mở trước lần bấm kế, nên máy chủ vẫn là nơi quyết | Ẩn biểu mẫu trong cả hai trường hợp | "
           "Người dùng bấm «Cấp việc» ở kỳ đã hết lượt và nhận lời từ chối của máy chủ | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']} (không đổi sàn). "
          f"Ba hành trình Chromium trên cây đã commit: {B['passed']} đạt ({d(B['seconds'])} s). Hành trình của trang thuê bao trước commit: {J['attempts']} lần chạy thử, {len(J['passed'])} đạt và {len(J['failed'])} lỗi; {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}. "
          f"Ruff trên bốn thư mục đạt. Fingerprint runtime không đổi (`{FP}`, {L['fingerprints']} fingerprint) |")
c.lesson(f"Trong một tệp script của trang, hàm xử lý một thao tác không được ghi vào biến của hàm gọi qua closure mà chính nó không khai báo: lượt {N['run']} thông báo sau một thao tác không hiện vì lệnh gán vào một tên chưa khai báo tạo biến toàn cục (tệp không ở chế độ nghiêm ngặt), biến trong hàm gọi vẫn rỗng. Hàm xử lý trả về chữ cần báo, hàm gọi mới ghi. Hành trình duyệt bắt được lỗi này ở lần chạy thứ hai.")
c.lesson(f"Playwright `get_by_label(..., exact=True)` không tìm thấy một select nằm trong label bao bọc, vì tên truy cập gộp cả chữ của các option: so khớp trong phạm vi biểu mẫu thay vì dùng exact. Lượt {N['run']} mất một lần chạy thử vì điểm này.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
assert not any("{c." in line for line in fresh), "an expression leaked into a new line"
# The library does not count the cells of a decision or measurement row: a "|" typed inside a cell would break the table.
for line in fresh:
    if line.startswith(f"| {DAY['day']} | "):
        assert line.count(" | ") == 5, ("a decision row must have six cells", line[:90])
    if line.startswith("| Bộ mặc định, cây "):
        assert line.count(" | ") == 1, ("a measurement row must have two cells", line[:90])
    if line.startswith(f"| 2026-12-13, {started} đến "):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
    if line.startswith("| SAA-05 ở sandbox (AD-08, lượt"):
        assert line.count(" | ") == 3, ("the risk row must have four cells", line[:90])
STALE = ["còn giao diện và phần đóng", "còn giao diện với hành trình duyệt", "AD-08 đang làm", "hiện tại hai module còn lại", "chưa có giao diện nên chưa rà và chưa đóng", "xem trường 15 của phiếu),",
         "Sáu mươi tám lượt", "`AD-08` (SAA-05 Subscription & Billing, sandbox; mở ở lượt 68", "Trong lượt này fingerprint được ghi"]
left = [(phrase, n + 1) for phrase in STALE for n, line in enumerate(c.rows) if phrase in line]
assert not left, left
docs_before = {name: len((repo / "docs" / name).read_bytes()) for name in ("IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md")}
DOCS = [str(W / "tmp" / "r69_docs.py"), str(repo), str(UI / "browser-observations.json"), "--close"] + (["--dry"] if DRY else [])
docs = subprocess.run([sys.executable, "-X", "utf8", *DOCS], capture_output=True, text=True, encoding="utf-8")
assert docs.returncode == 0 and ("written close" if not DRY else "dry | close") in docs.stdout, (docs.stdout[-300:], docs.stderr[-900:])
print(docs.stdout.strip())
print(json.dumps({"N": {k: N[k] for k in ("run", "prev", "next_run", "review8_run", "collected", "passed", "skipped", "added_passed", "added_collected")}, "ui": V, "journey": B, "attempts": J,
                  "module": C, "tally": dict(tally), "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1],
                  "block": len(BLOCK), "calls": CALLS, "app": APPF["app"], "fp": FP, "opened": OPENED, "started": started}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    facts = {"head": H["head"], "backup": H["backup"], "at": AT, "day": DAY["day"], "read_at": NOW.strftime("%Y-%m-%d %H:%M:%S"), "run": N["run"], "default": D, "journey": B, "ui": V,
             "attempts": J, "module": C, "catalog": K, "fingerprint": FP, "fingerprints": L["fingerprints"], "tally": dict(tally), "items": {"total": len(items), "done": DONE},
             "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "counters_before": values, "part_e_block": len(BLOCK), "sheet_growth": GROWN,
             "collected": N["collected"], "added": [N["added_passed"], N["added_skipped"], N["added_collected"]],
             "docs_bytes": {name: [docs_before[name], len((repo / "docs" / name).read_bytes())] for name in docs_before}, "calls": CALLS, "app": APPF["app"], "started": started, "sheet_commit": OPENED, "code": CODE, "prev_code": PREV, "wrapped": WRAPPED, "review": None,
             "review8_at": sched.group(1), "next_review_run": int(sched.group(5)), "next_r32_run": int(sched.group(8))}
    (W / "evidence" / "AD-08" / f"closing-facts-{N['run']}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("docs written; closing-facts written")

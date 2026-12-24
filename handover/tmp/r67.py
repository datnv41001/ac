"""Run 67: the statement-of-work page of AD-07 (AGY-03) with its Chromium journey, then AD-07 is closed at L3 in the lab after the six
stage criteria of ledger section 9 are checked one by one: its sheet leaves section 8 for archive part E with «Kết quả» and
«Thách thức dành cho người phản biện», and the two module docs state the level, what is not done and the decisions waiting for
the owner. The records are short (decision of the seventh review): the work is described once, in the journal row; every other
row gets one sentence. Every number comes from the test logs, the observations file, the lock logs or the ledger row it
replaces; the day is read from the clock.
Usage: r67.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX, CODE, PREV = "AD-07b", "5e66d86", "77d87e0"
BRIEF = "### AD-07 · AGY-03 Commercial trong sandbox"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
UI = W / "evidence" / "AD-07" / "browser"
SIGNAL_TEST = "test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision"
NEGATIVE_TEST = "test_only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_client_signoff_leaves_none"
c = Closing(repo, W, DRY, "r67")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
NOW = datetime.now()


def git(*args):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def d1(value):
    return f"{value:.1f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 67 → «sáu mươi bảy»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def vi(iso):
    """«2026-12-13 02:51» → «02:51 ngày 13/12/2026»."""
    day, clock = iso.split(" ")
    y, m, dd = day.split("-")
    return f"{clock} ngày {dd}/{m}/{y}"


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
assert (B["passed"], B["skipped"], B["exit"]) == (2, 0, 0) and "failed" not in B["line"], B
c.fact(journey_seconds_text=str(B["seconds"]).replace(".", ","))
OBS = json.loads((UI / "browser-observations.json").read_text(encoding="utf-8"))
ratios = [row["minimum_ratio"] for row in OBS["readings"]]
assert all((row["contrast_failures"], row["unresolved"], row["running_motion"], row["reflow"]) == (0, 0, 0, True) for row in OBS["readings"]), OBS["readings"]
V = c.fact(browser=OBS["browser"], steps=OBS["steps"], readings=len(OBS["readings"]), min_ratio=min(ratios), min_ratio_text=f"{min(ratios):.3f}".replace(".", ","),
           max_samples=max(row["text_samples"] for row in OBS["readings"]), shots=len(list(UI.glob("*.png"))), widths=tuple(w for w, _ in OBS["viewports"]),
           themes=len(OBS["themes"]), stages=sorted({row["stage"] for row in OBS["readings"]}))
assert (V["readings"], V["shots"], V["widths"], V["themes"], len(V["stages"])) == (24, 24, (1440, 820, 390), 2, 4), V


def verdict(path):
    """`passed` or `failed` from the last pytest summary line of one journey log."""
    line = next((l for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed)", l)), "")
    return "passed" if " passed" in line and "failed" not in line else "failed"


numbered = sorted(((int(re.search(r"-(\d+)\.log$", p.name).group(1)), p) for p in (W / "logs").glob(f"{PREFIX}-browser-*.log") if re.search(r"-\d+\.log$", p.name)))
attempts = {n: verdict(p) for n, p in numbered}
J = c.fact(attempts=len(numbered), passed=sorted(n for n, v in attempts.items() if v == "passed"), failed=sorted(n for n, v in attempts.items() if v == "failed"))
assert (J["attempts"], J["passed"], J["failed"]) == (6, [1, 4, 5, 6], [2, 3]), J
assert all("document.documentElement.scrollWidth<=innerWidth+1" in numbered[n - 1][1].read_text(encoding="utf-8", errors="replace") for n in J["failed"]), "the two red attempts must be the reflow check"
# The ledger of this run was read in full by a read-only reader (the wrapped copy) and checked by this session against the records commit of run 66.
WRAPPED = c.fact(wrapped_lines=(W / "tmp" / "r67-ledger-wrapped.txt").read_text(encoding="utf-8").count("\n"))["wrapped_lines"]
BEFORE = c.log(f"{PREFIX}-lock-check-before.log")
FP_LINE = re.search(r"fingerprint\s+: ([0-9a-f]{64})", BEFORE).group(1)
assert "RESULT: APPROVED" in BEFORE and re.search(r"already recorded\s+: True", BEFORE), BEFORE[:200]
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
L = c.fact(fingerprints=len(registry), fp_short=FP_LINE[:12], appends=len(list((W / "logs").glob(f"{PREFIX}-lock-append*.log"))))
assert L["fingerprints"] == 189 and L["appends"] == 0 and FP_LINE in registry and list(registry)[-1] == FP_LINE and L["fp_short"] == "2dccd09d4328", L
TEST = (repo / "tests" / "test_commercial.py").read_text(encoding="utf-8")
APP = (repo / "app" / "commercial.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "commercial" / "001_sow.sql").read_text(encoding="utf-8")
JOURNEY = (repo / "tests" / "browser_commercial.py").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, membership, user, "(commercial\.[a-z_]+)"', APP)
tested = set(re.findall(r'"(commercial\.[a-z_]+)"', TEST))
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), events=len(events), event_names=events,
           operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", APP, re.M)),
           tables=len([name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", SQL) if not name.endswith("_versions")]),
           policies=len(re.findall(r"CREATE POLICY", SQL)), journey_stages=len(re.findall(r'\baudit\(\w+, card, "', JOURNEY)), signal_test=SIGNAL_TEST,
           negative_test=NEGATIVE_TEST, audit_test=AUDIT_TEST, stage=3, fields=15, code="AGY-03")
assert (C["tests"], C["events"], C["operations"], C["tables"], C["policies"], C["journey_stages"]) == (6, 2, 5, 3, 7, 4), C
assert set(events) == tested == {"commercial.sow_created", "commercial.sow_revised"} and all(name in TEST for name in (SIGNAL_TEST, NEGATIVE_TEST, AUDIT_TEST)), (sorted(tested), events)
for name in ("app/static/commercial-desk.js", "app/static/commercial-desk.css", "tests/browser_commercial.py"):
    assert (repo / name).exists(), name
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
assert values == [66, 66, 0, 12, 0, 1], values
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt {old.group(1)} ngày {old.group(2)}", review_note
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, review_no=8, next_review_no=9, review8_run=74, next_r32=97, prefix=PREFIX, code=CODE, prev_code=PREV,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1115, 703, 412, 43, "060b128", "13/12/2026"), N
# The journey is not collected by the default suite and this run adds no function to it: the floor keeps its numbers.
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (0, 0, 0), N
assert (N["run"], N["prev"], N["next_run"], N["review8_run"], N["next_r32"], N["next_review_no"]) == (67, 66, 68, 74, 97, 9), N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 66, one commit below HEAD (the code); it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {CODE: sorted(["app/static/app.js", "app/static/commercial-desk.css", "app/static/commercial-desk.js", "app/static/design-system.css", "app/static/index.html",
                               "app/static/interface-icons.svg", "app/static/screens.js", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md", "tests/browser_commercial.py"])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
assert (words(N["run"]), words(values[3])) == ("sáu mươi bảy", "mười hai"), (words(N["run"]), words(values[3]))
STEP = V["steps"]
W0, W1, W2 = V["widths"]
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"hai hành trình Chromium `tests/browser_commercial.py` và `tests/browser_support_desk.py` trên cây đã commit: {B['passed']} đạt ({d(B['seconds'])} s)")
FP = L["fp_short"]

# --- the sheet grows by one sentence per field, then leaves ledger section 8 for archive part E -------------------------------------
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5 and max(before.values()) <= 1500, before
for k in range(h, e):
    trust_text(c.rows[k])


def grow(field, text):
    c.brief(BRIEF, field, text)


grow("6. Scope", f"Tiến độ lượt {AT}: giao diện và tài liệu của module có mã (`{CODE}`): mục điều hướng và màn `commercial` trong workspace, trang hợp đồng phạm vi công việc với thao tác theo vai.")
grow("10. Acceptance criteria", f"Tiến độ lượt {AT}: giao diện đạt ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}; không cuộn ngang; giảm chuyển động); bộ mặc định trên sàn; sáu tiêu chí của giai đoạn đối chiếu ở «Kết quả» dưới đây; đóng ở mức L3 trong lab.")
grow("11. Test requirements", f"Tiến độ lượt {AT}: thêm `tests/browser_commercial.py` (không thuộc bộ mặc định, chạy riêng bằng tên; {C['journey_stages']} màn đo: nhân viên lập, chủ tenant đổi giá, người liên hệ trước và sau khi ký), {J['attempts']} lần chạy thử trước commit, trong đó {len(J['failed'])} lần lỗi vì trang cuộn ngang ở {W2} px sau khi đổi bố cục biểu mẫu.")
grow("14. Required evidence", f"Thêm ở lượt {AT}: `$W/evidence/AD-07/browser/` ({V['shots']} ảnh chụp thẻ và `browser-observations.json`), `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*` (không kể tệp chứa token).")
grow("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-07 đóng; lượt {N['next_run']} mở `AD-08` (SAA-05 Subscription & Billing trong sandbox, không PSP) với phiếu ở mục 8 trước khi làm; phần ngoài tín hiệu nghiệm thu của AGY-03 lập hạng mục riêng khi bắt đầu.")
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
CLOSING = (f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab; một hành trình Chromium trên máy phát triển); không phải nghiệm thu nghiệp vụ. "
           f"Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab trong lượt có giao diện. Sáu tiêu chí của giai đoạn bốn module (mục 9 của sổ lúc đóng), đối chiếu cho module này: "
          f"(1) phép thử `{SIGNAL_TEST}` đi hết tín hiệu nghiệm thu «Thay đổi giá hoặc phạm vi SOW. Yêu cầu signoff đúng revision» (lập bản 1, khách ký, có hiệu lực; đổi giá thành bản 2, chữ ký bản đầu hết hiệu lực; ký bản cũ bị từ chối 409; ký bản 2, có hiệu lực; đổi phạm vi thành bản 3, lại hết hiệu lực), đạt trên SQLite và trên PostgreSQL lab (tệp `tests/test_commercial.py`: {C['tests']} hàm phép thử); "
          f"(2) {C['tables']} bảng của module có {C['policies']} chính sách dòng trên PostgreSQL và phép thử âm `{NEGATIVE_TEST}` cùng phép quét dòng 3 của trường `client_id`, với bản ghi thật của tenant khác và của khách khác trong cùng tenant, gửi hai lần, không ghi gì, có đối chứng, ở API và ở SQL thô; "
          f"(3) phép thử `{AUDIT_TEST}`: {C['events']} thao tác ghi của nhân viên (lập hợp đồng, lập bản mới), mỗi thao tác đúng một sự kiện audit; thao tác ký của người liên hệ của khách không để lại sự kiện nào; tắt ghi audit trong bộ nhớ thì phép thử đỏ; "
          f"(4) giao diện trong workspace, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}): nhân viên lập hợp đồng, chủ tenant đổi giá, người liên hệ của khách không ký được bản cũ sau khi giá đổi và trang hiện bản hiện tại, ký bản hiện tại, hợp đồng có hiệu lực; người liên hệ của khách khác chỉ thấy hợp đồng của khách mình; "
          f"(5) ruff đạt; bộ mặc định {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi (không đổi sàn: phép thử mới của hạng mục nằm ở lượt trước); fingerprint `{FP}` ghi ở lượt 66, không đổi trong lượt này vì chỉ có tệp tĩnh của giao diện đổi; "
          f"(6) hai tài liệu của module (`docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`) ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án. Hạn chế còn mở: ở phần «Thách thức» ngay dưới.")
CHALLENGE = ("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên; mọi lượt của hạng mục do cùng một phiên làm việc viết và tự đối chiếu sáu tiêu chí; chưa có người phản biện độc lập. "
             "(2) Mức L3 trong lab: chưa có người dùng thật, chưa có khách thật, chưa có nghiệm thu nghiệp vụ. "
             "(3) Chữ ký là một bản ghi trong sandbox của người liên hệ của khách (nêu số bản và digest), không phải chữ ký có giá trị pháp lý; một bản chỉ một người ký; chưa có ký hai phía, chữ ký số hay văn bản hợp đồng; chủ dự án chưa quyết ai có thẩm quyền ký phía agency và một SOW cần những trường nào. "
             "(4) Hạng mục đóng, nhưng module AGY-03 mới có tín hiệu nghiệm thu: proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế còn mở, cần hạng mục riêng; đọc «AGY-03 đã làm xong» là đọc quá mức. "
             "(5) Phép thử âm chứng minh bằng mã trạng thái kèm đối chứng dương; đường dương cho người dùng chỉ được cho thấy bởi một hành trình Chromium với tài khoản tổng hợp, chạy trên máy phát triển, không thuộc bộ mặc định và không có CI. "
             "(6) Khi agency lập bản mới, người liên hệ của khách không được báo trước: họ chỉ biết khi tải lại trang hoặc khi phép ký bản cũ bị từ chối và trang tải lại. "
             "(7) Thông báo lỗi trên trang là thông điệp tiếng Anh của máy chủ đặt sau một cụm tiếng Việt. "
             "(8) Tiền tệ nào cũng nhân 100 để lưu thành đơn vị nhỏ nhất; giá tối đa 14 chữ số; chưa có thuế. "
             "(9) Bộ PostgreSQL đầy đủ chưa chạy lại sau các thay đổi của AD-07 (chạy lại khi kết thúc giai đoạn); trong lượt đóng chỉ hai tệp phép thử của module hỗ trợ và của module thương mại chạy trên lab, ở lượt trước. "
             "(10) Hành trình duyệt đo ở chế độ giảm chuyển động; chưa đo ở chế độ chuyển động đầy đủ.")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f - 1] == "" and c.arows[f - 2].startswith("**Thách thức dành cho người phản biện.**") and c.arows[f - 3] == "" and c.arows[f - 4].startswith("**Kết quả.**"), c.arows[f - 4][:40]
assert not any(line.startswith("### AD-07 ") for line in c.arows), "AD-07 already has a sheet in the archive"
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f - 1:f - 1] = BLOCK
assert c.arows[next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động")) - 1] == ""
c.fact(percent=[100], digits=[14], status=[409], opened=OPENED)

# --- ledger sections 7, 9, 0, 11, 12 ---------------------------------------------------------------------------------------------------------
c.swap("| AD-07 |", "còn giao diện và phần đóng | IN_PROGRESS |",
       f"giao diện trong workspace với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím; đóng ở mức L3 trong lab sau khi đối chiếu sáu tiêu chí của giai đoạn, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 17, 38, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
trust_text(c.rows[c._line("**M3 chốt lúc 01:00 ngày")])
c.swap("**M3 chốt lúc 01:00 ngày", "Từ lúc chốt, AD-55 và AD-06 đã đóng ở mức L3 trong lab (AD-06 đóng ở lượt 08:27 ngày 13/12/2026); việc hiện tại là AD-07 đến AD-09.",
       f"Từ lúc chốt, AD-55, AD-06 và AD-07 đã đóng ở mức L3 trong lab (AD-07 đóng ở lượt {AT} ngày {DAY['day']}); việc hiện tại là AD-08 và AD-09.")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-07 (AGY-03 Commercial trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}, trong lượt có giao diện và hành trình Chromium, sau khi đối chiếu sáu tiêu chí của giai đoạn "
          f"(chi tiết ở bảng lượt và phần E của lưu trữ; thách thức phản biện ở ngay dưới phiếu). Lượt kế lấy khóa với mã `AD-08` (SAA-05 Subscription & Billing trong sandbox, không PSP), lập phiếu ở mục 8 trước khi làm. "
          f"Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = re.search(r"`AD-07` \(AGY-03 Commercial, sandbox;.*?xem trường 15 của phiếu\),", c.rows[c._line("| Việc kế |")]).group(0)
c.fact(opened_in=66)
c.swap("| Việc kế |", OPEN, f"`AD-07` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E; phần ngoài tín hiệu nghiệm thu của AGY-03 lập hạng mục riêng khi bắt đầu),")
OLD_MODELS = re.search(r"\(mẫu: `\$W/tmp/r64\.py.*?lần rà 32\)", c.rows[c._line("| Việc kế |")]).group(0)
assert OLD_MODELS.count("`$W/tmp/r64.py` cho lượt có giao diện và hành trình duyệt,") == 1, OLD_MODELS
NEW_MODELS = OLD_MODELS.replace("`$W/tmp/r64.py` cho lượt có giao diện và hành trình duyệt,",
                                f"`$W/tmp/r{N['run']}.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục, `$W/tmp/r64.py` cho lượt chỉ có giao diện,")
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", NEW_MODELS)}))
c.swap("| Việc kế |", OLD_MODELS, NEW_MODELS)
c.swap("| Việc kế |", "; review 8 lần thứ 8 ở đầu lượt này.", f"; review 8 lần thứ 8 ở đầu lượt {N['prev']}.")
# The second 32-run review was written at the head of the run before the previous one; its row says «this run», which no longer names it.
c.swap("| Việc kế |", "lần rà 32 lần thứ hai ở đầu lượt này:", f"lần rà 32 lần thứ hai ở đầu lượt {N['run'] - 2}:")
c.pipe("| Việc kế |", f"AD-07 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E).")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-07` (DONE), không gọi mô hình. Giao diện của module thương mại trong workspace với hành trình Chromium và hai dòng tài liệu AGY-03 (`{CODE}`), "
          f"rồi đối chiếu sáu tiêu chí của giai đoạn và đóng AD-07 ở mức L3 trong lab: phiếu chuyển sang lưu trữ phần E, mô tả ở bảng lượt. {RESULTS} |")
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở lượt (\d+); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(1), sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == (old.group(1), "8", "9", "74", "97"), (sched and sched.groups())
c.fact(review8_at=sched.group(1), review8_day=sched.group(2), review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), review8_run=int(sched.group(5)),
       r32_at=sched.group(6), r32_day=sched.group(7), next_r32=int(sched.group(8)))
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {sched.group(3)}), lần thứ {sched.group(4)} mở ở lượt {sched.group(5)}; "
          f"lần rà 32 gần nhất ở đầu lượt {sched.group(6)} ngày {sched.group(7)} (lần thứ hai), lần kế ở đầu lượt {sched.group(8)} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, review_note)
KEEP = "Lý do ghi ở trường 11 của phiếu AD-07, nay ở lưu trữ phần E."
second = floor_row.index("Lý do ghi ở trường 11 của phiếu AD-07.", old.end()) + len("Lý do ghi ở trường 11 của phiếu AD-07.")
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count("Lý do ghi ở trường 11 của phiếu AD-07.") == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (không thêm phép thử thu thập: lượt này chỉ đổi tệp tĩnh của giao diện; tệp `tests/browser_commercial.py` không thuộc bộ mặc định, chạy riêng bằng tên; "
       f"không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): không đổi. {KEEP}")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Trong lượt {AT} (AD-07 có giao diện rồi đóng): bộ này vẫn chưa chạy lại sau các thay đổi của AD-07, chạy lại khi kết thúc giai đoạn bốn module; lượt này không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`, nên phép thử lab của hai tệp phép thử của module không chạy lại (số đo gần nhất ở trên)")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa với mã `AD-08` (SAA-05 Subscription & Billing trong sandbox, không PSP; lượt đó không mở đầu bằng review, lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}): "
          f"lập phiếu {C['fields']} trường ở mục 8 trước khi làm rồi commit; đọc tín hiệu nghiệm thu của module ở `docs/AMC-WORK-BREAKDOWN.md` (dòng SAA-05, WF-24, các vai liên quan), đoạn «Tiêu chí của giai đoạn bốn module» ở mục 9, phần E và phần F của Master Instructions; "
          f"kiểm kê mã đã có của module trước khi viết (đếm bằng script); làm theo sáu tiêu chí của giai đoạn: migration có RLS, API, phép thử âm liên tenant và khách, sự kiện audit, giao diện cho đúng người nhận, tài liệu. "
          f"Bắt đầu bằng: phiếu AD-07 đã đóng ở lưu trữ phần E (mẫu một phiếu của giai đoạn này, kèm «Kết quả» và «Thách thức dành cho người phản biện»), `$W/tmp/r66_brief.py` và `$W/tmp/r66.py` (lượt mở một module: phiếu, dữ liệu, API, phép thử), `$W/tmp/r{N['run']}.py` (lượt giao diện rồi đóng hạng mục), "
          f"`app/commercial.py`, `app/static/commercial-desk.js` và `migrations/commercial/001_sow.sql` (mẫu một module của giai đoạn này: một dòng migration riêng, chính sách dòng, cổng khởi động, trang trong workspace). Mỗi module có thể mở, làm giao diện và đóng trong ít lượt hơn khi sáu tiêu chí đã đủ bằng chứng (AD-07 đóng trong lượt có giao diện). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")
c.swap(f"| AGY-03 ở sandbox (AD-07, lượt", "chưa có giao diện nên chưa rà và chưa đóng",
       f"giao diện có từ lượt {AT}; hạng mục AD-07 đóng ở mức L3 trong lab, phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng")
OLD_TEST = (f"Mặc định {old.group(4)} phép thử trên SQLite: {old.group(5)} đạt, {old.group(6)} bỏ qua, 0 lỗi, 0 xfail, {old.group(7)} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; "
            "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06 và AD-07; hai phiếu đầu nay ở lưu trữ phần E).")
assert c.rows[c._line("| Kiểm thử |")].count(OLD_TEST) == 1, OLD_TEST
c.swap("| Kiểm thử |", OLD_TEST,
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06 và AD-07, nay ở lưu trữ phần E).")
OPENED_TXT = "AD-07 mở ở lượt 08:41 ngày 13/12/2026 và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại ba module còn lại trong sandbox (AD-07 đến AD-09);"
assert c.rows[c._line("| Giai đoạn |")].count(OPENED_TXT) == 1, OPENED_TXT
c.swap("| Giai đoạn |", OPENED_TXT,
       f"AD-07 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}; hiện tại hai module còn lại trong sandbox (AD-08 và AD-09);")
c.tail("| Kế tiếp |", "(`060b128`)",
       f"(`060b128`); Lượt {N['run']} ({AT}): giao diện của module thương mại với hành trình Chromium và đóng AD-07 ở mức L3 trong lab (`{CODE}`)")

# --- the archive: the journal row, two decisions, one measurement row; two lessons --------------------------------------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-07 | Giao diện của module thương mại (`{CODE}`): mục điều hướng «Hợp đồng phạm vi công việc» cho nhân viên và người liên hệ của khách; màn `commercial` trong workspace (`app/static/commercial-desk.js`, `app/static/commercial-desk.css`): "
          f"biểu mẫu lập hợp đồng (khách hàng, tiêu đề, phạm vi, giá, tiền tệ; gửi lại với cùng khóa yêu cầu không lập hợp đồng thứ hai); thẻ hợp đồng ghi bản hiện tại, có hiệu lực hay chưa, giá, phạm vi, lý do của bản, mã bản (digest), người ký và giờ ký, lịch sử các bản. "
          f"Mỗi thao tác chỉ hiện cho vai mà API chấp nhận: nhân viên từ vai editor thấy biểu mẫu lập bản mới (điền sẵn giá, tiền tệ, phạm vi của bản hiện tại, thêm lý do) dựa trên số bản đã đọc; người liên hệ của khách thấy ô xác nhận nêu rõ số bản và giá cùng nút ký, và không thấy biểu mẫu lập hợp đồng. "
          f"Khi máy chủ trả 409 (hợp đồng đã đổi), trang tải lại danh sách rồi mới đề xuất thao tác kế; lỗi khác giữ nguyên những gì đã gõ. Sau mỗi thao tác, tiêu điểm bàn phím về nút vừa bấm hoặc về tiêu đề hợp đồng; mọi chữ ghi bằng `textContent`. "
          f"Hành trình `tests/browser_commercial.py` (không thuộc bộ mặc định): nhân viên lập hợp đồng bằng bàn phím; người liên hệ của khách A mở trang và chỉ thấy hợp đồng của khách mình; chủ tenant đổi giá (bản 2); người liên hệ bấm ký bản 1 ở trang còn đang hiện bản cũ: bị từ chối, trang hiện bản 2 chưa ký; người liên hệ ký bản 2, hợp đồng có hiệu lực; người liên hệ của khách B chỉ thấy hợp đồng của khách B; phép thử ở cuối đọc lại qua API. "
          f"Đo ở {W0} px, {W1} px và {W2} px, sáng và tối, ở {C['journey_stages']} màn (nhân viên lập, chủ tenant đổi giá, người liên hệ trước và sau khi ký): {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}, không lỗi, không mẫu chưa đo được, không chuyển động đang chạy, không cuộn ngang; {V['shots']} ảnh chụp thẻ. "
          f"Thời gian từ thao tác tới danh sách (ms): lập {STEP['write_to_list_ms']}, lập bản mới {STEP['revise_to_list_ms']}, ký bản cũ bị từ chối {STEP['stale_sign_to_list_ms']}, ký {STEP['sign_to_list_ms']} (Chromium {V['browser']}). "
          f"{J['attempts']} lần chạy thử trước commit: {len(J['passed'])} đạt, {len(J['failed'])} lỗi vì sau khi đổi bố cục biểu mẫu sang lưới, trang cuộn ngang ở {W2} px (cột của đoạn trang lấy độ rộng tối thiểu theo biểu mẫu); sửa bằng cách cho cột co về 0 và cho các cột của biểu mẫu không vượt chiều rộng sẵn có. "
          f"Phát hiện khi đọc ảnh chụp: màn ký của người liên hệ chưa được đo (các lần đo chỉ chụp màn nhân viên và màn sau khi ký); thêm một màn đo. "
          f"Rồi đối chiếu sáu tiêu chí của giai đoạn với bằng chứng; hai tài liệu của module ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án; phiếu chuyển sang phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»; hạng mục ghi DONE. "
          f"Fingerprint `{FP}` không đổi (chỉ tệp tĩnh). Không chạy lại trong lượt này: bộ PostgreSQL đầy đủ, hai tệp phép thử trên lab (số đo của lượt trước). "
          f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng bao), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']}: không có điều kiện dừng hay chặn; hai chỗ lệch câu chữ được xử lý ở lượt này: phiếu ghi phần đóng ở «lượt kế nữa» trong khi checkpoint ghi đóng trong lượt này (làm theo checkpoint, ghi quyết định ở phần B), và chữ «lượt này» trong checkpoint cũ chỉ lượt đã viết nó (viết lại thành «lượt đó»). "
          f"| `{CODE}` (giao diện, hành trình, tài liệu của module), commit tài liệu lúc đóng và commit sổ, lưu trữ, bài học của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: mở `AD-08` (SAA-05) với phiếu ở mục 8 trước khi làm |")
c.decision(f"| {DAY['day']} | Đóng AD-07 (AGY-03 trong sandbox) ở mức L3 trong lab trong chính lượt có giao diện, không dành riêng một lượt để đóng | Sáu tiêu chí của giai đoạn đều có bằng chứng khi trang và hành trình của nó đạt (tiêu chí về sự kiện audit đã có phép thử từ lượt trước); mọi lượt đều do cùng một phiên làm việc làm nên một lượt đóng riêng không thêm tính độc lập | "
           "Một lượt đóng riêng như AD-06 (hạng mục đó còn thiếu phép thử audit ở cuối lượt giao diện) | Khoảng cách giữa lúc viết và lúc tự đối chiếu ngắn hơn; phần đối chiếu là của chính phiên làm việc | Vòng tự động (không đổi lộ trình đã duyệt) |")
c.decision(f"| {DAY['day']} | Trên trang hợp đồng, khi máy chủ trả 409 (hợp đồng đã đổi từ lúc đọc) trang tải lại danh sách trước khi đề xuất thao tác kế; các lỗi khác giữ nguyên những gì đã gõ | Không ai ký hoặc sửa một bản mà họ không còn nhìn thấy; lỗi kiểm tra dữ liệu không được xoá những gì người dùng vừa gõ | Chỉ hiện thông báo và để người dùng tự tải lại | "
           "Sau một phép ký bị từ chối, những gì đã gõ ở biểu mẫu lập bản mới bị mất (chấp nhận) | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']} (không đổi sàn). "
          f"Hai hành trình Chromium trên cây đã commit: {B['passed']} đạt ({d(B['seconds'])} s). Hành trình của trang hợp đồng trước commit: {J['attempts']} lần chạy thử, {len(J['passed'])} đạt và {len(J['failed'])} lỗi; {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {V['min_ratio_text']}. "
          f"Ruff trên bốn thư mục đạt. Fingerprint runtime không đổi (`{FP}`, {L['fingerprints']} fingerprint) |")
c.lesson(f"Trong trang kiểu lưới của workspace này, cột ngầm định của đoạn trang (một lưới không khai cột) lấy độ rộng tối thiểu theo mục rộng nhất, nên một biểu mẫu lưới mới có thể làm cả đoạn trang rộng hơn màn hình (lượt {N['run']}: {W2} px). Khai cột của đoạn trang là minmax với mức tối thiểu 0 và dùng hàm min với 100 phần trăm trong độ rộng tối thiểu của các cột biểu mẫu. Phép thử duyệt ở độ rộng hẹp bắt được lỗi này ngay.")
c.lesson(f"Phép thử duyệt phải đo mọi màn mà người dùng thao tác, không chỉ màn của một vai: lượt {N['run']} ba lần đo đầu chỉ chụp màn nhân viên và màn sau khi ký, nên biểu mẫu ký của người liên hệ của khách chưa được đo; phát hiện khi đọc ảnh chụp, thêm một màn đo trước khi commit.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
# The library does not count the cells of a decision or measurement row: a "|" typed inside a cell would break the table.
for line in fresh:
    if line.startswith(f"| {DAY['day']} | "):
        assert line.count(" | ") == 5, ("a decision row must have six cells", line[:90])
    if line.startswith("| Bộ mặc định, cây "):
        assert line.count(" | ") == 1, ("a measurement row must have two cells", line[:90])
    if line.startswith(f"| 2026-12-13, {started} đến "):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
STALE = ["còn giao diện và phần đóng", "còn giao diện với hành trình duyệt", "AD-07 đang làm", "hiện tại ba module còn lại", "chưa có giao diện nên chưa rà", "xem trường 15 của phiếu),", "Sáu mươi sáu lượt",
         "`AD-07` (AGY-03 Commercial, sandbox; mở ở lượt 66"]
left = [(phrase, n + 1) for phrase in STALE for n, line in enumerate(c.rows) if phrase in line]
assert not left, left

# --- the two module docs (outside the closing library): the level reached, what is not done, the decisions waiting ---------------------------
STATUS = repo / "docs" / "IMPLEMENTATION_STATUS.md"
TRACE_PATH = repo / "docs" / "PR9-TRACEABILITY.md"
HEAD_OLD = f"**Thương mại (AGY-03) · sandbox, vòng tự động nội bộ ngày {DAY['day']}.**"
HEAD_NEW = f"**Thương mại (AGY-03) · sandbox, vòng tự động nội bộ ngày {DAY['day']}; mục `AD-07` đóng ở mức L3 trong lab.**"
EVID_OLD = ("phép thử API đạt trên SQLite và trên PostgreSQL lab, hành trình duyệt đạt trên máy phát triển; chưa chạy trên CI, chưa nghiệm thu, chưa rà sáu tiêu chí của giai đoạn nên hạng mục AD-07 còn mở, mức tối đa L3 trong lab. "
            "Phần chưa làm: rà sáu tiêu chí rồi đóng hạng mục; proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn (ngoài tín hiệu nghiệm thu của module).")
EVID_NEW = (f"Bằng chứng ở mức L3 trong lab (tích hợp đã xác minh trong lab, chưa nghiệm thu nghiệp vụ): phép thử đi hết tín hiệu nghiệm thu «Thay đổi giá hoặc phạm vi SOW. Yêu cầu signoff đúng revision» và phép thử âm liên tenant, liên khách đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; "
            f"một sự kiện audit cho mỗi thao tác ghi của nhân viên, không có cho thao tác ký của người liên hệ của khách (có phép thử, đỏ khi tắt ghi audit); hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím: nhân viên lập hợp đồng và lập bản mới, người liên hệ của khách không ký được bản cũ sau khi agency đổi giá, ký bản hiện tại, hợp đồng có hiệu lực. "
            "Chưa chạy trên CI. Phần chưa làm, cần hạng mục riêng: proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế, chữ ký số, thông báo khi có bản mới. "
            "Chờ chủ dự án: ai là người có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế và tiền tệ.")
TRACE_OLD = "chưa rà sáu tiêu chí của giai đoạn và chưa đóng hạng mục; "
TRACE_NEW = f"mục `AD-07` đóng ngày {DAY['day']} ở mức L3 trong lab; "


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8")


def status_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith(HEAD_OLD)]
    assert len(hits) == 1 and rows[hits[0]].count(EVID_OLD) == 1, hits
    rows[hits[0]] = rows[hits[0]].replace(HEAD_OLD, HEAD_NEW).replace(EVID_OLD, EVID_NEW)


def trace_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith("| AGY-03 | Commercial | in_progress |")]
    assert len(hits) == 1 and rows[hits[0]].count(TRACE_OLD) == 1, hits
    rows[hits[0]] = rows[hits[0]].replace(TRACE_OLD, TRACE_NEW)


status_plan, trace_plan = plan(STATUS, status_change), plan(TRACE_PATH, trace_change)
status_after = status_plan[1].decode("utf-8").replace("\r\n", "\n").split("\n")
trace_after = trace_plan[1].decode("utf-8").replace("\r\n", "\n").split("\n")
(W / "tmp" / "r67_docs_preview.txt").write_text("\n".join([
    f"IMPLEMENTATION_STATUS.md: {len(STATUS.read_bytes())} -> {len(status_plan[1])} bytes; PR9-TRACEABILITY.md: {len(TRACE_PATH.read_bytes())} -> {len(trace_plan[1])} bytes", "",
    "=== IMPLEMENTATION_STATUS.md, new line ==="] + [line[k:k + 900] for line in status_after if line.startswith("**Thương mại (AGY-03) ·") for k in range(0, len(line), 900)]
    + ["", "=== PR9-TRACEABILITY.md, new line ==="] + [line[k:k + 900] for line in trace_after if line.startswith("| AGY-03 | Commercial |") for k in range(0, len(line), 900)]) + "\n", encoding="utf-8")
print(json.dumps({"N": {k: N[k] for k in ("run", "prev", "next_run", "review8_run", "collected", "passed", "skipped", "added_passed", "added_collected")}, "ui": V, "journey": B, "attempts": J,
                  "module": C, "mutation": None, "tally": dict(tally), "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1],
                  "block": len(BLOCK), "calls": CALLS, "app": APPF["app"], "fp": FP, "started": started}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    for path, data in (status_plan, trace_plan):
        path.write_bytes(data)
    facts = {"head": H["head"], "backup": H["backup"], "at": AT, "day": DAY["day"], "read_at": NOW.strftime("%Y-%m-%d %H:%M:%S"), "run": N["run"], "default": D, "journey": B, "ui": V,
             "attempts": J, "module": C, "catalog": K, "fingerprint": FP, "fingerprints": L["fingerprints"], "tally": dict(tally), "items": {"total": len(items), "done": DONE},
             "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "counters_before": values, "part_e_block": len(BLOCK), "sheet_growth": GROWN,
             "docs_bytes": {"status": [len(STATUS.read_bytes()), len(status_plan[1])], "trace": [len(TRACE_PATH.read_bytes()), len(trace_plan[1])]}, "calls": CALLS, "app": APPF["app"], "started": started}
    (W / "evidence" / "AD-07" / f"closing-facts-{N['run']}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("docs written; closing-facts written")

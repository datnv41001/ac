"""Run 65: the second 32-run review at the head of the run (archive part A, a short conclusion in ledger section 9, one
decision in part B, the 32-run counter reset), then AD-06 (SAA-09 in the sandbox) is closed at L3 in the lab: its sheet
leaves ledger section 8 for archive part E with «Kết quả» and «Thách thức dành cho người phản biện», the two module docs
state the level, what is not done and the decisions waiting for the owner. Every number comes from the test logs, the lock
logs, the review facts file, the catalog, the ledger row it replaces or the clock.
Usage: r65.py <repo> <W> [--dry]"""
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
PREFIX, CODE, PREV = "AD-06c", "33915f9", "fba91e6"
BRIEF = "### AD-06 · SAA-09 Support/Admin trong sandbox"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_client_write_leaves_none"
c = Closing(repo, W, DRY, "r65")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])
NOW = datetime.now()


def git(*args):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def d1(value):
    return f"{value:.1f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 65 → «sáu mươi lăm»)."""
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
LAB = c.fact(lab=log(f"{PREFIX}-lab.log"), first=log(f"{PREFIX}-lab-try1.log"))
assert (LAB["lab"]["passed"], LAB["lab"]["failed"], LAB["lab"]["skipped"], LAB["first"]["passed"], LAB["first"]["failed"]) == (8, 0, 0, 8, 0), LAB
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0, D
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
MUT = c.log(f"{PREFIX}-mutation.log")
mut = re.search(r"^tree ([0-9a-f]{7}) uncommitted=(\d+)", MUT, re.M)
mut_summary = re.search(r"^(\d+) failed, (\d+) skipped, (\d+) deselected", MUT, re.M)
mut_missing = re.search(r"Right contains (\d+) more items", MUT)
assert "MUTATION: app.support_desk.audit replaced by a no-op in memory" in MUT and mut and mut_summary and mut_missing, MUT[:300]
assert f"FAILED tests/test_support_desk.py::{AUDIT_TEST}[sqlite]" in MUT
M = c.fact(mutation={"tree": mut.group(1), "uncommitted": int(mut.group(2)), "failed": int(mut_summary.group(1)), "skipped": int(mut_summary.group(2)),
                     "deselected": int(mut_summary.group(3)), "missing": int(mut_missing.group(1))})
assert (M["mutation"]["failed"], M["mutation"]["skipped"]) == (1, 1), M
F = c.fact(**json.loads((W / "evidence" / "AD-06" / "review32-2-facts.json").read_text(encoding="utf-8")))
assert (F["run_rows_window"], F["items"]["AD-05"], F["items"]["M3"], F["items"]["AD-06"], F["items"]["AD-55"]) == (31, 27, 1, 2, 1), F["items"]
assert sum(F["commit_kinds"].values()) == F["commits_since"] and len(F["code_commits"]) == F["commit_kinds"]["product code"], F["commit_kinds"]
assert F["floor_then"]["cost_calls"] == F["floor_now"]["cost_calls"], "the model-call row of the ledger changed inside the window"
NEG = F["items"]["AD-05"] + F["items"]["M3"]
TEST = (repo / "tests" / "test_support_desk.py").read_text(encoding="utf-8")
SUP = (repo / "app" / "support_desk.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "support_desk" / "001_incidents.sql").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, membership, user, "(support\.[a-z_]+)"', SUP)
tested = set(re.findall(r'"(support\.[a-z_]+)"', TEST))
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), api_tests=len(re.findall(r"^def test_\w+\(api, agency\)", TEST, re.M)), events=len(events),
           event_names=events, operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", SUP, re.M)), tables=len(re.findall(r"CREATE TABLE", SQL)),
           policies=len(re.findall(r"CREATE POLICY", SQL)), table_names=re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?([\w.]+)", SQL), migration="001_incidents.sql", audit_test=AUDIT_TEST, stage=3, fields=15, proposals=["G-7", "G-8", "G-9"], codes=["SAA-09", "AGY-03", "WF-03", "XD-02"])
assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"]) == (5, 3, 6, 8, 4, 7), C
assert sorted(name.rsplit(".", 1)[-1] for name in C["table_names"]) == ["support_incident_events", "support_incidents", "support_recovery_conditions", "support_versions"], C["table_names"]
assert len(set(C["event_names"])) == C["events"] and set(C["event_names"]) == tested, (sorted(tested), C["event_names"])
ROLES = json.loads((repo / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
WORKFLOWS = json.loads((repo / "catalog" / "workflows.json").read_text(encoding="utf-8"))
TRACE = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
PR9_TABLE = TRACE[TRACE.index("## 49 module"):] if "## 49 module" in TRACE else ""
module_ids = sorted(set(re.findall(r"\b(?:SAA|AGY|MKT|[A-Z]{3,4})-\d\d\b", PR9_TABLE.split("\n## ")[0])))
K = c.fact(roles=len(ROLES), workflows=len(WORKFLOWS), roles_spec=sum(r.get("status") == "specification_only" for r in ROLES),
           workflows_spec=sum(w.get("status") == "specification_only" for w in WORKFLOWS), modules=len(module_ids))
assert (K["roles"], K["workflows"], K["roles_spec"], K["workflows_spec"], K["modules"]) == (37, 24, 37, 24, 49), K
U = c.fact(**json.loads((W / "evidence" / "AD-06" / "closing-facts-64.json").read_text(encoding="utf-8"))["ui"])
assert (U["readings"], U["widths"]) == (18, [1440, 820, 390]), U
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
FP = c.fact(fingerprints=len(registry), fp=list(registry)[-1], fp_short=list(registry)[-1][:12])
FP_ROW = re.search(r"fingerprint mới nhất `([0-9a-f]{12})`", c.rows[c._line("| Fingerprint runtime |")]).group(1)
assert FP["fp_short"] == FP_ROW and FP["fingerprints"] == 188, (FP, FP_ROW)
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [64, 64, 0, 12, 6, 31], values
review_no = int(re.search(r"Sau review quản trị lần thứ (\d+)", c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")]).group(1))
assert values[4] + 2 == review_no + 1 == 8, (values, review_no)
OPENED = git("log", "--format=%h", "-S", BRIEF, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, open_run=values[0] - 1, review_no=review_no, next_review_no=review_no + 1, review8_run=values[0] + 2,
    next_r32=values[0] + 33, prefix=PREFIX, code=CODE, prev_code=PREV, opened=OPENED,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
    negative_runs=NEG, hours_1=F["hours"], first_vi=vi(F["first"]), last_vi=vi(F["last"]), ratio=f"{U['min_ratio']:.3f}".replace(".", ","),
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1103, 697, 406, 43, "08f04f6", "13/12/2026"), N
# One new test function on the two-branch fixture: one variant passes on SQLite, its PostgreSQL variant is skipped by the default suite.
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (1, 1, 2), N
assert (N["run"], N["prev"], N["next_run"], N["open_run"], N["next_r32"]) == (65, 64, 66, 63, 97), N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 64, one commit below HEAD (the test); it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {CODE: ["tests/test_support_desk.py"]})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
# The review counts the 31 rows of the window plus this run.
assert (words(N["run"]), words(values[3]), words(F["run_rows_window"] + 1)) == ("sáu mươi lăm", "mười hai", "ba mươi hai"), (words(N["run"]), words(values[3]), words(F["run_rows_window"] + 1))
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"tệp `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['lab']['passed']} đạt, {LAB['lab']['skipped']} bỏ qua ({d(LAB['lab']['seconds'])} s); "
           f"cùng tệp với ghi audit tắt trong bộ nhớ: {M['mutation']['failed']} lỗi, {M['mutation']['skipped']} bỏ qua (phép thử phát hiện sự kiện bị thiếu)")
T = F["floor_then"]
TN = F["floor_now"]
ITEMS_TXT = "; ".join(f"{code}: {count} dòng" for code, count in F["items"].items())
CODES = ", ".join(f"`{h}`" for h in F["code_commits"])
W0, W1, W2 = U["widths"]

# --- the second 32-run review: archive part A, a conclusion in ledger section 9, one decision in part B --------------------------------
REVIEW = [
    f"**Review quản trị sau ba mươi hai lượt có tiến triển (rà 32, lần thứ hai) · viết lúc {AT} ngày {DAY['day']} ở đầu lượt {N['run']} · do chính phiên làm việc tự viết, tự kiểm; một mô hình, một phiên; chưa có người dùng thật, chưa có khách thật, chưa có dữ liệu kinh doanh thật nên mọi mức bằng chứng tối đa là L3 trong lab.**",
    "",
    f"Phạm vi và số liệu: {F['run_rows_window']} dòng lượt ở bảng lượt của phần A sau lần rà 32 lần thứ nhất, từ lượt đóng lúc {N['last_vi']} đến lượt mở lúc {N['first_vi']}; "
    f"tổng {d1(F['hours'])} giờ giữ khóa, trung bình {F['minutes_mean']} phút một dòng, dài nhất {F['minutes_longest']}, ngắn nhất {F['minutes_shortest']}, {F['over_60']} dòng quá một giờ. "
    f"Hạng mục của các dòng đó: {ITEMS_TXT} (dòng `M3` là lượt chốt milestone). {F['commits_since']} commit tính từ commit ghi sổ của lần rà 32 lần thứ nhất đến commit ghi sổ của lượt {N['prev']}: "
    f"{F['commit_kinds']['tests only']} chỉ thêm hoặc sửa phép thử, {F['commit_kinds']['records and docs']} ghi sổ và tài liệu, {F['commit_kinds']['product code']} chạm mã sản phẩm ({CODES}). "
    f"Số lấy bằng script `$W/tmp/r65_review_facts.py`, kết quả ở `$W/evidence/AD-06/review32-2-facts.json`.",
    "",
    f"1. **Giá trị đã tạo.** (a) M3 chốt ở L3 trong lab: các dòng còn thiếu của ma trận âm có phép thử, trừ hai phần đã có hạng mục riêng (AD-56, AD-52). "
    f"(b) Bộ mặc định từ {T['collected']} phép thử thu thập ({T['passed']} đạt, {T['skipped']} bỏ qua) lên {TN['collected']} ({TN['passed']} đạt, {TN['skipped']} bỏ qua) tại sàn của lượt {N['prev']}. "
    f"(c) Phần người dùng chạm được đầu tiên của giai đoạn {C['stage']}: module hỗ trợ sự cố (SAA-09) trong sandbox, có dữ liệu, API, trang trong workspace và hành trình duyệt; đóng ở lượt này. "
    f"(d) Cổng khởi động và khóa runtime vận hành ổn định qua {F['commit_kinds']['product code']} lần đổi mã sản phẩm.",
    "",
    f"2. **Tầm nhìn và khoảng cách tới mục tiêu.** Điều lệ {K['modules']} module, {K['roles']} vai trò, {K['workflows']} workflow. Đã chạy thật tới nơi trong lab: một workflow (WF-03) trên model trình diễn, ở mức L3. "
    f"Đo trong catalog lúc rà: {K['roles_spec']} trên {K['roles']} vai trò và {K['workflows_spec']} trên {K['workflows']} workflow vẫn ghi `specification_only`. "
    f"Trong {F['run_rows_window']} lượt này năng lực AI không tiến thêm bước nào: quyết định chọn model (XD-02) vẫn chờ chủ dự án và container mô hình không chạy. "
    f"Khoảng cách lớn nhất vẫn là năng lực AI thật của các vai, không phải số phép thử.",
    "",
    "3. **Nhu cầu thị trường, vấn đề thật của con người, khả năng cạnh tranh.** Chưa có bằng chứng mới: chưa phỏng vấn người dùng, chưa so với sản phẩm cùng loại. "
    "Đề xuất G-8 (một lượt nghiên cứu AD-20 xen giữa các nhóm việc) chờ chủ dự án từ lần rà trước; AD-20 chưa có phiếu.",
    "",
    f"4. **Chi phí.** Dòng «Chi phí AI» của sổ không đổi từ lần rà trước đến sàn của lượt {N['prev']}: không lượt gọi mô hình nào trong {F['run_rows_window']} lượt, nên không có chi phí mô hình mới. "
    f"Chi phí thật của giai đoạn là thời gian giữ khóa: {d1(F['hours'])} giờ.",
    "",
    f"5. **Giả định chưa kiểm.** (a) Mức SLA sandbox của module hỗ trợ là giả định kỹ thuật, chưa là cam kết theo gói. (b) Ở tenant chỉ có một nhân viên, người báo sự cố (nhân viên) hoặc admin xác nhận điều kiện khôi phục: chưa đo với người dùng thật. "
    f"(c) Tính tổng quát đa ngành chưa đo (fixture nghiêng một ngành, AD-31). (d) Mức L3 là tích hợp trong lab, không phải nghiệm thu. (e) Các giả định của lần rà trước về model mạnh hơn, về nhu cầu, về trạng thái mặc định của máy chủ mô hình, về thứ tự nâng cấp lược đồ và về độ mịn đồng hồ vẫn chưa kiểm.",
    "",
    f"6. **Có đang quá phức tạp, có đang đào sâu một trường hợp.** Có, về mặt phân bổ: {NEG} trong {F['run_rows_window']} lượt đi vào phép thử âm của ma trận M3; {F['commit_kinds']['tests only']} trong {F['commits_since']} commit chỉ thêm hoặc sửa phép thử, {F['commit_kinds']['product code']} commit chạm mã sản phẩm. "
    f"Việc đó đã kết thúc bằng M3; từ lượt {N['run'] - 3} công việc quay về sản phẩm (AD-55, AD-06). Cần giữ: mỗi phép thử âm có đối chứng dương và kiểm đột biến. "
    f"Cần bớt: {F['commit_kinds']['records and docs']} commit ghi sổ trong {F['commits_since']} — ghi chép một lần mỗi lượt, như review lần thứ {N['review_no']} đã quyết.",
    "",
    f"7. **Thứ tự lộ trình có cần đổi.** Không đổi lộ trình đã duyệt: đóng AD-06 ở mức L3 trong lab, rồi ba module còn lại trong sandbox (AD-07 đến AD-09), rồi AD-56, rồi các giai đoạn sau. "
    "Lý do: việc này không phụ thuộc quyết định chọn model và tạo ra thứ người dùng chạm được.",
    "",
    f"8. **Có cần chuyển trọng tâm.** Không. Một điều kiện, không phải chuyển hướng: nếu quyết định XD-02 được duyệt và container mô hình chạy lại được thì năng lực AI nên chiếm lại trọng tâm, vì đó là giá trị lớn nhất còn bỏ trống; cho tới lúc đó giữ nguyên lộ trình {C['stage']}.",
    "",
    f"9. **Đối chiếu với lần rà 32 lần thứ nhất.** Cam kết «lộ trình giữ thứ tự» giữ được: M3 đã chốt, giai đoạn bốn module trong sandbox đã mở và module đầu tiên đã đóng. Đề xuất G-8 vẫn chờ chủ dự án. "
    f"Hai điều rút ra: (1) một giai đoạn phép thử âm chiếm {NEG} lượt — từ nay mỗi hạng mục của giai đoạn {C['stage']} làm trong ít lượt hơn, phần ngoài tín hiệu nghiệm thu của một module lập hạng mục riêng ngay (như AD-57); "
    f"(2) năng lực AI đứng yên trong toàn bộ giai đoạn: nếu XD-02 còn chờ lâu thì các việc còn lại không thu hẹp được khoảng cách lớn nhất.",
    "",
    f"10. **Việc làm khác từ lượt này.** (1) Đóng AD-06 kèm «Kết quả» và «Thách thức dành cho người phản biện» ở lưu trữ phần E. (2) Mỗi module còn lại trong sandbox (AD-07 đến AD-09) làm gọn: một lượt mở với phiếu và phần dữ liệu, API; một lượt giao diện và đóng. "
    "(3) Không mở việc mới ngoài lộ trình; G-7, G-8 và G-9 chờ chủ dự án.",
]
assert len(REVIEW) == 23 and REVIEW[1::2] == [""] * 11 and [int(line.split(".")[0]) for line in REVIEW[4::2]] == list(range(1, 11)), [line[:12] for line in REVIEW]
c.review(REVIEW)
c.after("**Rà 32 (ghi ở lượt 10:24", ["",
         f"**Rà 32 (lần thứ hai; ghi ở lượt {AT} ngày {DAY['day']}; chi tiết ở lưu trữ phần A).** Lộ trình giữ thứ tự đã có: ba module còn lại trong sandbox (AD-07 đến AD-09), rồi AD-56, rồi các giai đoạn sau. "
         f"Khoảng cách tới mục tiêu, theo thứ tự trọng yếu: năng lực AI vẫn chờ quyết định XD-02 (không lượt gọi mô hình nào trong {F['run_rows_window']} lượt vừa qua); người dùng thật chưa có; nhu cầu thị trường vẫn chưa có bằng chứng nào, đề xuất G-8 chờ chủ dự án. "
         f"Nhận xét về nhịp độ: {NEG} trong {F['run_rows_window']} lượt đi vào phép thử âm của M3; từ lượt {N['run'] - 3} công việc đã quay về sản phẩm và giữ nhịp đó: mỗi module trong sandbox ít lượt, phần ngoài tín hiệu nghiệm thu lập hạng mục riêng ngay."])
c.decision(f"| {DAY['day']} | Lộ trình giữ thứ tự sau lần rà 32 lần thứ hai: đóng AD-06 ở mức L3 trong lab, rồi AD-07 đến AD-09, rồi AD-56 | {NEG} trong {F['run_rows_window']} lượt vừa qua đi vào phép thử âm của M3 và đã kết thúc; việc còn lại của lộ trình không phụ thuộc quyết định chọn model và tạo ra thứ người dùng chạm được | "
           f"Kéo nghiên cứu người dùng (AD-20) lên trước khi chờ XD-02 (đề xuất G-8, chờ chủ dự án); dừng lại chờ XD-02 | Năng lực AI tiếp tục đứng yên trong lúc chờ; ghi chép vẫn nặng ({F['commit_kinds']['records and docs']} trong {F['commits_since']} commit) | Vòng tự động (không đổi ưu tiên đã duyệt) |")

# --- AD-06 leaves ledger section 8 and goes to archive part E ------------------------------------------------------------------------------
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
sheet = list(c.rows[h:e])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[1] == "" and sheet[2].startswith("Phiếu mở lúc") and sheet[3] == "" and sheet[4].startswith("Ưu tiên bậc") and sheet[5] == "", sheet[:3]
assert sheet[6] == "| Trường | Nội dung |" and sheet[7] == "|---|---|" and sheet[8].startswith("| 1. Task ID |") and sheet[17].startswith("| 10. Acceptance criteria |") and sheet[22].startswith("| 15. Stop, rollback, handoff |"), [line[:40] for line in sheet[6:9] + sheet[16:18] + sheet[22:]]
assert c.rows[h - 1] == "" and c.rows[e - 1] == "" and c.rows[e].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[e][:30])
trust_text(*sheet)


def grow(index, text):
    """Append one sentence to one field of the sheet (a list of rows)."""
    body = sheet[index].rstrip()
    assert body.endswith(" |"), body[-40:]
    sheet[index] = body[:-1].rstrip() + " " + text + " |"


grow(17, f"Tiến độ lượt {AT}: phép thử audit đạt trên SQLite và PostgreSQL lab, đỏ khi tắt ghi audit trong bộ nhớ; sáu tiêu chí của giai đoạn đối chiếu ở «Kết quả» dưới đây; đóng ở mức L3 trong lab.")
grow(21, f"Thêm ở lượt {AT}: `review32-2-facts.json` (số liệu lần rà 32 lần thứ hai), `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, các công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*` (không kể tệp chứa token).")
grow(22, f"Bàn giao từ lượt {AT}: AD-06 đóng; lượt {N['next_run']} mở `AD-07` với phiếu ở mục 8 trước khi làm; hai quyết định chờ chủ dự án vẫn mở (mức SLA cam kết; ai xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên). Lab đã cài dòng migration này.")
del c.rows[h:e]
CLOSING = (f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab; một hành trình Chromium trên máy phát triển); không phải nghiệm thu nghiệp vụ. "
           f"Phiếu mở ở commit `{N['opened']}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab, sau lần rà 32 lần thứ hai ở đầu lượt. Sáu tiêu chí của giai đoạn bốn module (mục 9 của sổ lúc đóng), đối chiếu cho module này: "
          f"(1) phép thử `test_an_incident_gets_an_owner_sla_and_confirmed_recovery_before_it_is_resolved` đi hết tín hiệu nghiệm thu «báo sự cố → owner → thời hạn SLA → điều kiện khôi phục được xác nhận → đóng», đạt trên SQLite và trên PostgreSQL lab (tệp `tests/test_support_desk.py`: {C['tests']} hàm phép thử, {LAB['lab']['passed']} biến thể đạt trên lab); "
          f"(2) {C['tables'] - 1} bảng của module có {C['policies']} chính sách dòng trên PostgreSQL và phép thử âm `test_only_this_tenant_and_this_client_see_or_change_an_incident` với bản ghi thật của tenant khác và của khách khác trong cùng tenant, gửi hai lần, không ghi gì, có đối chứng, ở API và ở SQL thô; "
          f"(3) phép thử `{AUDIT_TEST}` (commit `{CODE}`): {C['events']} thao tác ghi của nhân viên (báo, giao owner, tiếp nhận, nêu điều kiện, xác nhận điều kiện, đóng), mỗi thao tác lại đúng một sự kiện audit mang mã sự cố và người thao tác; báo sự cố và xác nhận điều kiện của người liên hệ của khách không để lại sự kiện nào; tắt ghi audit trong bộ nhớ thì phép thử đỏ ({M['mutation']['failed']} biến thể lỗi, {M['mutation']['skipped']} bỏ qua); "
          f"(4) giao diện trong workspace, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím, đo ở lượt {old.group(1)} ngày {old.group(2)} ({U['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {N['ratio']}); "
          f"(5) ruff đạt; bộ mặc định {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi (sàn cũ {N['old_passed']} đạt, {N['old_skipped']} bỏ qua); fingerprint `{FP['fp_short']}` ghi ở lượt {old.group(1)}, không đổi trong lượt đóng vì không có tệp nào dưới `app/` hay `migrations/` đổi; "
          f"(6) hai tài liệu của module (`docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`) ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án. Hạn chế còn mở: ở phần «Thách thức» ngay dưới.")
CHALLENGE = ("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên; chưa có reviewer độc lập; «rà của người phản biện» ở lượt này là chính phiên làm việc tự đối chiếu sáu tiêu chí. "
             "(2) Mức L3 trong lab: chưa có người dùng thật, chưa có khách thật, chưa có nghiệm thu nghiệp vụ. "
             "(3) Hạng mục đóng, nhưng module SAA-09 mới có tín hiệu nghiệm thu: help center, ticket, thông báo quá hạn, feature flag, cấu hình model và giá nội bộ còn ở AD-57; đọc «SAA-09 đã làm xong» là đọc quá mức. "
             "(4) Mức SLA của sandbox là giả định kỹ thuật theo giờ đồng hồ, chưa là cam kết theo gói: khách có thể đọc nó thành cam kết; chủ dự án quyết. "
             "(5) Phép thử âm chứng minh bằng mã trạng thái kèm đối chứng dương; đường dương cho người dùng chỉ được cho thấy bởi một hành trình Chromium với tài khoản tổng hợp, chạy trên máy phát triển, không thuộc bộ mặc định và không có CI. "
             "(6) Người liên hệ của khách không gọi được brand khi báo sự cố (chính sách đọc của bảng `brands` chỉ cho nhân viên); giao owner nhập mã thành viên nội bộ vì chưa có endpoint liệt kê thành viên. "
             "(7) Chưa có thông báo khi vỡ hạn: trạng thái SLA tính lúc đọc. "
             "(8) Ở tenant chỉ có một nhân viên, người báo sự cố hoặc admin xác nhận điều kiện khôi phục: cách đọc này chưa đo với người dùng thật. "
             "(9) Bộ PostgreSQL đầy đủ chưa chạy lại sau các thay đổi của AD-06 (chạy lại khi kết thúc giai đoạn); trong lượt đóng chỉ tệp phép thử của module chạy lại trên lab. "
             "(10) Hành trình Chromium không chạy lại trong lượt đóng vì tệp tĩnh không đổi từ lượt 03:39 ngày 13/12/2026.")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f - 1] == "" and c.arows[f - 2].startswith("**Thách thức dành cho người phản biện.**") and c.arows[f - 3] == "" and c.arows[f - 4].startswith("**Kết quả.**"), c.arows[f - 4][:40]
assert not any(line.startswith("### AD-06 ") for line in c.arows), "AD-06 already has a sheet in the archive"
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f - 1:f - 1] = BLOCK
assert c.arows[next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động")) - 1] == ""

# --- ledger sections 7, 9, 0, 11, 12 ---------------------------------------------------------------------------------------------------------
c.swap("| AD-06 |", f"hai dòng tài liệu SAA-09 (`{old.group(3)}`); còn rà của người phản biện và đóng hạng mục | IN_PROGRESS |",
       f"hai dòng tài liệu SAA-09 (`{old.group(3)}`); lượt {AT} ngày {DAY['day']}: phép thử audit, mỗi thao tác ghi của nhân viên một sự kiện (`{CODE}`); đóng ở mức L3 trong lab sau khi đối chiếu sáu tiêu chí của giai đoạn, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 16, 39, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
trust_text(c.rows[c._line("**M3 chốt lúc 01:00 ngày")])
c.swap("**M3 chốt lúc 01:00 ngày", "Từ lúc chốt, việc hiện tại là AD-55, rồi AD-06.",
       f"Từ lúc chốt, AD-55 và AD-06 đã đóng ở mức L3 trong lab (AD-06 đóng ở lượt {AT} ngày {DAY['day']}); việc hiện tại là AD-07 đến AD-09.")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-06 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}, sau lần rà 32 lần thứ hai ở đầu lượt (chi tiết ở lưu trữ phần A; phiếu và thách thức phản biện ở phần E). "
          f"Lượt kế mở bằng review 8 lần thứ {N['next_review_no']} rồi lấy khóa với mã `AD-07` (AGY-03 Commercial trong sandbox), lập phiếu ở mục 8 trước khi làm. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = f"`AD-06` (SAA-09 Support/Admin, sandbox; mở ở lượt {N['open_run']}; sau lượt {N['prev']} đã có đủ giao diện, phép thử cổng khởi động và tài liệu: còn rà của người phản biện theo từng tiêu chí rồi đóng hạng mục, xem trường 15 của phiếu), rồi `AD-07`, `AD-08`, `AD-09`"
c.swap("| Việc kế |", OPEN, f"`AD-07` (AGY-03 Commercial, sandbox; mở ở lượt {N['next_run']} sau review 8 lần thứ {N['next_review_no']}, lập phiếu trước khi làm), `AD-08`, `AD-09`")
MODELS = f"(mẫu: `$W/tmp/r{N['prev']}.py` cho lượt có giao diện và hành trình duyệt, `$W/tmp/r61.py` cho lượt đóng hạng mục, `$W/tmp/r{N['open_run']}.py` và `$W/tmp/r{N['open_run']}_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r58.py` cho lượt review)"
NEW_MODELS = (f"(mẫu: `$W/tmp/r{N['prev']}.py` cho lượt có giao diện và hành trình duyệt, `$W/tmp/r61.py` và `$W/tmp/r{N['run']}.py` cho lượt đóng hạng mục, `$W/tmp/r{N['open_run']}.py` và `$W/tmp/r{N['open_run']}_brief.py` cho lượt mở một module mới có mã, "
              f"`$W/tmp/r58.py` cho lượt review 8, `$W/tmp/r{N['run']}.py` cho lần rà 32)")
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", MODELS)}))
c.swap("| Việc kế |", MODELS, NEW_MODELS)
c.swap("| Việc kế |", f"Review quản trị lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}, lần rà 32 kế tiếp ở lượt {N['run']}.",
       f"Review quản trị lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}, lần rà 32 kế tiếp ở đầu lượt {N['next_r32']}.")
c.pipe("| Việc kế |", f"AD-06 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E); lần rà 32 lần thứ hai ở đầu lượt này: lộ trình giữ thứ tự.")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-06` (DONE), không gọi mô hình. Lần rà 32 lần thứ hai ở đầu lượt (lộ trình giữ thứ tự; chi tiết ở lưu trữ phần A), rồi phép thử audit của module hỗ trợ (`{CODE}`) và đóng AD-06 ở mức L3 trong lab: "
          f"sáu tiêu chí của giai đoạn đối chiếu, phiếu chuyển sang lưu trữ phần E. {RESULTS} |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; lần rà 32 gần nhất ở đầu lượt {AT} ngày {DAY['day']} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, 0, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 23:07 ngày 12/12/2026")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-06."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count(KEEP) == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: hàm phép thử audit của AD-06 dùng fixture có hai nhánh cơ sở dữ liệu, nhánh PostgreSQL lab bỏ qua ở bộ mặc định; "
       f"tệp `tests/browser_support_desk.py` không thuộc bộ mặc định, chạy riêng bằng tên; không đổi tệp dưới `app/` và `migrations/`): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là nhánh PostgreSQL lab của phép thử audit, chạy riêng trên lab (dòng «Bộ đầy đủ có PostgreSQL»). Lý do ghi ở trường 11 của phiếu AD-06, nay ở lưu trữ phần E.")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Trong lượt {AT} (AD-06 đóng): bộ này vẫn chưa chạy lại sau các thay đổi của AD-06, chạy lại khi kết thúc giai đoạn bốn module; nhánh PostgreSQL lab của tệp `tests/test_support_desk.py` chạy lại trên cây `{CODE}`: {LAB['lab']['passed']} đạt, {LAB['lab']['skipped']} bỏ qua ({d(LAB['lab']['seconds'])} s)")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} mở bằng review 8 lần thứ {N['next_review_no']} (tám lượt có tiến triển kể từ review lần thứ {N['review_no']}; khối mười câu ở lưu trữ phần A; mẫu `$W/tmp/r58.py`; ghi gọn như quyết định của review lần thứ {N['review_no']}: một câu mô tả mỗi lượt ở bảng lượt, mỗi dòng khác một câu), "
          f"rồi lấy khóa với mã `AD-07` (AGY-03 Commercial trong sandbox): lập phiếu {C['fields']} trường ở mục 8 trước khi làm rồi commit; đọc tín hiệu nghiệm thu của module ở `docs/AMC-WORK-BREAKDOWN.md`, đoạn «Module ở giai đoạn {C['stage']}» ở mục 9, phần E và phần F của Master Instructions; kiểm kê mã đã có của module trước khi viết (đếm bằng script); làm theo sáu tiêu chí của giai đoạn ở mục 9. "
          f"Bắt đầu bằng: phiếu AD-06 đã đóng ở lưu trữ phần E (mẫu một phiếu của giai đoạn này, kèm «Kết quả» và «Thách thức dành cho người phản biện»), `$W/tmp/r{N['open_run']}_brief.py` và `$W/tmp/r{N['open_run']}.py` (lượt mở một module), `$W/tmp/r{N['prev']}.py` (lượt giao diện và hành trình), "
          f"`app/support_desk.py` và `migrations/support_desk/001_incidents.sql` (mẫu một module của giai đoạn: một dòng migration riêng, chính sách dòng, cổng khởi động). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")
c.swap("| SAA-09 ở sandbox (AD-06):", "Vòng tự động (AD-06); chủ dự án quyết mức SLA cam kết",
       "Chủ dự án quyết mức SLA cam kết; phần còn lại của module (help center, ticket, thông báo khi vỡ hạn, feature flag) thuộc AD-57; hạng mục AD-06 đóng ở mức L3 trong lab")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, nay ở lưu trữ phần E; lý do lần tăng gần nhất ở trường 11 của phiếu AD-06).",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05 và AD-06, nay ở lưu trữ phần E).")
c.swap("| Giai đoạn |", "AD-55 đóng ở lượt 01:59 ngày 13/12/2026; hiện tại bốn module trong sandbox (AD-06 đến AD-09);",
       f"AD-55 đóng ở lượt 01:59 ngày 13/12/2026; AD-06 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}; hiện tại ba module còn lại trong sandbox (AD-07 đến AD-09);")
c.swap("| Kế tiếp |", "Rà 32 ở lượt 10:24: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.",
       f"Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026 và lần thứ hai ở lượt {AT} ngày {DAY['day']}: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.")
c.swap("| Kế tiếp |", "AD-55 đóng ở lượt 01:59 ngày 13/12/2026; AD-05 đã đóng ở mức L3 trong lab",
       f"AD-55 đóng ở lượt 01:59 ngày 13/12/2026; AD-06 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}; AD-05 đã đóng ở mức L3 trong lab")
c.tail("| Kế tiếp |", f"(`{old.group(3)}`)",
       f"(`{old.group(3)}`); Lượt {N['run']} ({AT}): rà 32 lần thứ hai (lộ trình giữ thứ tự), phép thử audit của module hỗ trợ (`{CODE}`) và đóng AD-06 ở mức L3 trong lab")

# --- the archive: the journal row, two decisions, one measurement row; two lessons --------------------------------------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-06 | Rà 32 lần thứ hai ở đầu lượt: lộ trình giữ thứ tự (AD-07 đến AD-09, rồi AD-56); nhận xét chính: {NEG} trong {F['run_rows_window']} lượt đi vào phép thử âm của M3, năng lực AI đứng yên vì chờ XD-02; khối mười câu ở phần A. "
          f"Đóng `AD-06` ở mức L3 trong lab. Tiêu chí 3 của giai đoạn vốn chưa có phép thử: thêm `{AUDIT_TEST}` vào `tests/test_support_desk.py` (`{CODE}`): hai sự cố, một do người liên hệ của khách báo, một do nhân viên báo; đọc bảng `audit_events` (SQL thô qua DSN của chủ migration trên PostgreSQL, ORM trên SQLite); "
          f"{C['events']} thao tác ghi của nhân viên, mỗi thao tác lại đúng một sự kiện mang mã sự cố và người thao tác; báo sự cố và xác nhận điều kiện của người liên hệ của khách không để lại sự kiện nào. "
          f"Tắt ghi audit trong bộ nhớ (không đổi tệp trên đĩa; chạy trên cây `{M['mutation']['tree']}` với {M['mutation']['uncommitted']} tệp chưa commit): phép thử đỏ ở phép so đầu tiên (danh sách rỗng nơi phải có {M['mutation']['missing']} sự kiện), {M['mutation']['failed']} biến thể lỗi và {M['mutation']['skipped']} bỏ qua. "
          f"Đối chiếu sáu tiêu chí của giai đoạn với bằng chứng; hai tài liệu của module ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án; phiếu chuyển sang phần E kèm «Kết quả» và «Thách thức dành cho người phản biện». "
          f"Không chạy lại trong lượt này: hành trình Chromium (tệp tĩnh không đổi), bảy tệp liên quan của lượt {N['open_run']}, bộ PostgreSQL đầy đủ. | `{CODE}` (phép thử audit); phần ghi sổ của lượt này gồm commit tài liệu của module và commit sổ, lưu trữ, bài học | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: review 8 lần thứ {N['next_review_no']} ở đầu lượt, rồi mở `AD-07` với phiếu ở mục 8 |")
c.decision(f"| {DAY['day']} | Đóng AD-06 (SAA-09 trong sandbox) ở mức L3 trong lab sau khi thêm phép thử audit; phần ngoài tín hiệu nghiệm thu của module để ở AD-57 | Sáu tiêu chí của giai đoạn có bằng chứng: phép thử nghiệm thu và phép thử âm đạt trên SQLite và PostgreSQL lab, mỗi thao tác ghi của nhân viên có một sự kiện audit (phép thử mới, đỏ khi tắt ghi audit), giao diện kiểm ở ba độ rộng, ruff đạt, bộ mặc định trên sàn mới, fingerprint đã ghi, tài liệu ghi mức L | "
           f"Để IN_PROGRESS cho tới khi xong cả module SAA-09 (help center, ticket, thông báo: không thuộc tín hiệu nghiệm thu, cần phạm vi thương mại và vận hành); đóng mà không có phép thử audit (thiếu bằng chứng của tiêu chí 3) | Chưa nghiệm thu nghiệp vụ; mức SLA là giả định kỹ thuật; khách có thể đọc sandbox thành cam kết | Vòng tự động; chủ dự án quyết mức SLA cam kết và có thể mở lại |")
c.decision(f"| {DAY['day']} | Phép thử audit đọc bảng `audit_events` trực tiếp (SQL thô qua DSN của chủ migration trên PostgreSQL, ORM trên SQLite) thay vì kết luận từ những gì API của module trả về | Chứng minh sự kiện được ghi vào bảng, không phụ thuộc những gì API của module trả lại cho người xem; phép thử so toàn bộ danh sách sự kiện của một sự cố | Kết luận từ danh sách lịch sử mà API của module trả về (là lịch sử sự cố cho người xem, không phải bảng sự kiện audit) | Phép thử cần DSN của chủ migration (`AMC_MIGRATION_DSN`, cơ sở dữ liệu `amc_test`); thay đổi lược đồ bảng audit làm phép thử đỏ | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['lab']['passed']} đạt, {LAB['lab']['skipped']} bỏ qua ({d(LAB['lab']['seconds'])} s; lần chạy đầu ngay sau khi thêm phép thử: {LAB['first']['passed']} đạt, {d(LAB['first']['seconds'])} s). "
          f"Cùng phép thử với `app.support_desk.audit` tắt trong bộ nhớ: {M['mutation']['failed']} lỗi, {M['mutation']['skipped']} bỏ qua. Ruff trên bốn thư mục đạt. Fingerprint runtime không đổi (`{FP['fp_short']}`, {FP['fingerprints']} fingerprint) |")
c.fact(window_with_this_run=[F["commits_since"] + 1, F["commit_kinds"]["tests only"] + 1])
c.lesson(f"Cửa sổ của một lần rà lấy tới commit ghi sổ của lượt trước, không phải HEAD: HEAD đã gồm commit mã của chính lượt đang rà (lượt {N['run']}: {F['commits_since'] + 1} commit thay vì {F['commits_since']}, {F['commit_kinds']['tests only'] + 1} thay vì {F['commit_kinds']['tests only']} commit chỉ có phép thử). Điều này lộ ra khi so số của script với dòng lượt, trước khi viết.")
c.lesson("Trước khi viết kịch bản đóng một hạng mục, in từ tệp thật mọi dòng sẽ sửa: mỏ neo ghi trong tóm tắt sau khi nén ngữ cảnh có thể cũ (lượt 65: dòng «Giai đoạn» của sổ không còn chữ mà tóm tắt trích). Dòng in ra bằng script; mỏ neo gõ tay làm kịch bản dừng ở phép so đầu tiên.")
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
STALE = re.compile(r"đang làm|IN_PROGRESS|còn rà|chưa đóng|trường 15 của phiếu|phiếu AD-06")
spots = [f"L{n} c{m.start()}: …{line[max(0, m.start() - 90):m.end() + 60]}…" for n, line in enumerate(c.rows, start=1) if "AD-06" in line for m in STALE.finditer(line)]
(W / "tmp" / "r65_stale.txt").write_text(f"{len(spots)} spots\n" + "\n".join(spots) + "\n", encoding="utf-8")

# --- the two module docs (outside the closing library): the level reached, what is not done, the decisions waiting --------------------------------
STATUS = repo / "docs" / "IMPLEMENTATION_STATUS.md"
TRACE_PATH = repo / "docs" / "PR9-TRACEABILITY.md"
HEAD_OLD = f"**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày {DAY['day']}.**"
HEAD_NEW = f"**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày {DAY['day']}; mục `AD-06` đóng ở mức L3 trong lab.**"
EVID_OLD = "Đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; chưa chạy trên CI, chưa nghiệm thu, mức tối đa L3 trong lab. Help center, ticket, thông báo quá hạn và mức SLA cam kết còn mở."
EVID_NEW = (f"Bằng chứng ở mức L3 trong lab (tích hợp đã xác minh trong lab, chưa nghiệm thu nghiệp vụ): phép thử đi hết tín hiệu nghiệm thu «báo sự cố → owner → thời hạn → điều kiện khôi phục được xác nhận → đóng» và phép thử âm liên tenant, liên khách đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; "
            f"một sự kiện audit cho mỗi thao tác ghi của nhân viên, không có cho thao tác của người liên hệ của khách (có phép thử); giao diện kiểm ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím. Chưa chạy trên CI. "
            "Phần chưa làm, ghi ở hạng mục riêng: help center, ticket, thông báo quá hạn, feature flag, cấu hình model, giá nội bộ. Chờ chủ dự án: mức SLA cam kết theo gói; ai được xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên.")
TRACE_OLD = "Sự cố, owner, SLA và điều kiện khôi phục mới có trong sandbox, chưa nghiệm thu; help center, ticket, thông báo quá hạn và mức SLA cam kết còn mở"
TRACE_NEW = (f"Sự cố, owner, SLA và điều kiện khôi phục có trong sandbox ở mức L3 trong lab: mục `AD-06` đóng ngày {DAY['day']} (phép thử đi hết tín hiệu nghiệm thu, phép thử âm liên tenant và liên khách, một sự kiện audit cho mỗi thao tác ghi của nhân viên, giao diện kiểm ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím); chưa nghiệm thu; "
             "help center, ticket, thông báo quá hạn, feature flag, cấu hình model và giá nội bộ còn mở ở hạng mục riêng; chờ chủ dự án: mức SLA cam kết theo gói và người được xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên")


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8")


def status_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith("**Hỗ trợ và sự cố (SAA-09) ·")]
    assert len(hits) == 1 and rows[hits[0]].count(HEAD_OLD) == 1 and rows[hits[0]].count(EVID_OLD) == 1, hits
    rows[hits[0]] = rows[hits[0]].replace(HEAD_OLD, HEAD_NEW).replace(EVID_OLD, EVID_NEW)


def trace_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith("| SAA-09 | Support/Admin | in_progress |")]
    assert len(hits) == 1 and rows[hits[0]].count(TRACE_OLD) == 1, hits
    rows[hits[0]] = rows[hits[0]].replace(TRACE_OLD, TRACE_NEW)


status_plan, trace_plan = plan(STATUS, status_change), plan(TRACE_PATH, trace_change)
status_after = status_plan[1].decode("utf-8").replace("\r\n", "\n").split("\n")
trace_after = trace_plan[1].decode("utf-8").replace("\r\n", "\n").split("\n")
(W / "tmp" / "r65_docs_preview.txt").write_text("\n".join([
    f"IMPLEMENTATION_STATUS.md: {len(STATUS.read_bytes())} -> {len(status_plan[1])} bytes; PR9-TRACEABILITY.md: {len(TRACE_PATH.read_bytes())} -> {len(trace_plan[1])} bytes", "",
    "=== IMPLEMENTATION_STATUS.md, new line ==="] + [status_after[n] for n, line in enumerate(status_after) if line.startswith("**Hỗ trợ và sự cố (SAA-09) ·")] + ["", "=== PR9-TRACEABILITY.md, new line ==="]
    + [line[k:k + 900] for line in trace_after if line.startswith("| SAA-09 | Support/Admin |") for k in range(0, len(line), 900)]) + "\n", encoding="utf-8")
print(json.dumps({"N": {k: N[k] for k in ("run", "prev", "next_run", "open_run", "review_no", "next_review_no", "review8_run", "next_r32", "collected", "passed", "skipped", "added_passed", "added_skipped", "added_collected", "opened")},
                  "review": {k: F[k] for k in ("run_rows_window", "hours", "minutes_mean", "minutes_longest", "minutes_shortest", "over_60", "items", "commits_since", "commit_kinds")},
                  "module": C, "catalog": K, "mutation": M, "tally": dict(tally), "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, 0], "block": len(BLOCK),
                  "review_lines": len(REVIEW), "stale_spots": len(spots), "calls": CALLS, "app": APPF["app"], "fp": FP, "started": started}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    for path, data in (status_plan, trace_plan):
        path.write_bytes(data)
    facts = {"head": H["head"], "backup": H["backup"], "at": AT, "day": DAY["day"], "read_at": NOW.strftime("%Y-%m-%d %H:%M:%S"), "run": N["run"], "default": D, "lab": LAB, "mutation": M, "module": C, "catalog": K, "ui": U,
             "review": {k: F[k] for k in ("run_rows_window", "hours", "minutes_mean", "minutes_longest", "minutes_shortest", "over_60", "items", "commits_since", "commit_kinds", "code_commits", "first", "last")},
             "floor": {"then": T, "now": TN, "old": [old.group(n) for n in range(1, 9)]}, "fingerprint": FP, "tally": dict(tally), "items": {"total": len(items), "done": DONE},
             "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, 0], "counters_before": values, "part_e_block": len(BLOCK), "review_lines": len(REVIEW),
             "docs_bytes": {"status": [len(STATUS.read_bytes()), len(status_plan[1])], "trace": [len(TRACE_PATH.read_bytes()), len(trace_plan[1])]}, "calls": CALLS, "app": APPF["app"], "started": started}
    (W / "evidence" / "AD-06" / f"closing-facts-{N['run']}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("docs written; closing-facts written")

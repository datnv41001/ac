"""Run 92: open AD-60 (the part of MKT-14 beyond its acceptance signal in the sandbox: research and shortlist of KOL/outlets,
drafts with a rule-based scope check, rights/contract/fee records, event logistics and measurement, hanging on a handed-over
brief) with its 15-field sheet in ledger section 8 BEFORE any code, 5 design decisions in archive part B and 3 verified
sources in archive part C. No file under app/, migrations/ or tests/ is touched, so the default suite is not re-run (floor
remains 1189/737/452/43 on 9f537d1).
Usage: r92.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE = "AD-60a", "b7aa6ab", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r92")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=check).stdout.strip()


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


def rows_of(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def no_stray_script(*texts):
    """No character of an East Asian script (a slip of the hand while writing) in any text of the run."""
    for text in texts:
        bad = [ch for ch in text if "\u3000" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff" or "\uac00" <= ch <= "\ud7af" or "\u3130" <= ch <= "\u318f"]
        assert not bad, (bad[:5], text[:60])


# --- facts: Git, lock, model, automation, charter, codebase inventory ----------------------------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
c.commits(PREV, {})
assert git("status", "--porcelain") == "", "tree must be clean before writing the records of the run that opens an item"
HEADFULL = c.fact(head_full=git("rev-parse", "HEAD"))["head_full"]
assert len(HEADFULL) == 40 and HEADFULL.startswith(PREV)
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if DRY else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-57e-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP

spec = rows_of(repo / "docs" / "PRODUCT_SPEC_V1.md")
wb = rows_of(repo / "docs" / "AMC-WORK-BREAKDOWN.md")
mi = rows_of(repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md")
status = rows_of(repo / "docs" / "IMPLEMENTATION_STATUS.md")
trace = rows_of(repo / "docs" / "PR9-TRACEABILITY.md")
FCT = c.fact(
    spec_lines=[121, 168], wb_lines=[25, 72, 128], mi_lines=[75, 101, 122], status_lines=[9, 100], trace_line=59,
    schema=27, widths=[1440, 820, 390], hours=2, http=[200, 201, 403, 404, 409, 422, 42501, 55000], fields=15, small=list(range(10)), caps=[700, 500],
    module_parts=7, sandbox_parts=5,
    names=["AD-60", "AD-09", "AD-57", "AD-59", "AD-61", "AD-35", "AD-49", "AD-50", "MKT-14", "SAA-05", "WF-15", "XD-02", "G-10", "AD-38"],
    tools=["r92.py", "r92_inventory.py", "001_briefs.sql", "002_execution.sql", "PR16-ONBOARDING.md", "r88.py", "r89.py"],
    labels=[PREFIX, "AD-60b"], floor_code="9f537d1", pg_full="3f627c5", lab_runs=[85, 91],
)
SPEC, WB, MI, ST, TR = FCT["spec_lines"], FCT["wb_lines"], FCT["mi_lines"], FCT["status_lines"], FCT["trace_line"]
assert spec[SPEC[0] - 1].startswith("| MKT-14 |") and spec[SPEC[1] - 1].startswith("| WF-15 ") and wb[WB[0] - 1].startswith("| WF-15 ") and wb[WB[1] - 1].startswith("| MKT-14 |")
assert "ai-pr-influencer-event-coordinator" in wb[WB[2] - 1] and "PR và truyền thông" in mi[MI[0] - 1] and "Marketing có trách nhiệm" in mi[MI[1] - 1] and "| PR, đối tác, sự kiện, offline" in mi[MI[2] - 1]
assert "MKT-14" in status[ST[0] - 1] and "MKT-14" in status[ST[1] - 1] and trace[TR - 1].startswith("| MKT-14 |")
assert len([part for part in spec[SPEC[0] - 1].split("|")[3].split(",") if part.strip()]) == FCT["module_parts"]

inf_py = (repo / "app" / "influence.py").read_text(encoding="utf-8")
inf_sql = rows_of(repo / "migrations" / "influence" / "001_briefs.sql")
inf_tests = (repo / "tests" / "test_influence.py").read_text(encoding="utf-8")
inf_browser = (repo / "tests" / "browser_influence.py").read_text(encoding="utf-8")
OLD = c.fact(old_routes=len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", inf_py, re.M)),
             old_tables=sum(1 for l in inf_sql if l.startswith("CREATE TABLE public.")),
             old_policies=sum(1 for l in inf_sql if l.startswith("CREATE POLICY ")), old_triggers=sum(1 for l in inf_sql if l.startswith("CREATE TRIGGER ")),
             old_tests=len(re.findall(r"^def test_\w+\(", inf_tests, re.M)), old_browser=len(re.findall(r"^def test_\w+\(", inf_browser, re.M)))
assert (OLD["old_routes"], OLD["old_tables"], OLD["old_policies"], OLD["old_triggers"], OLD["old_tests"], OLD["old_browser"]) == (7, 4, 10, 4, 4, 1), OLD
ROUTE_RE = r'@[a-z_]*router\.(get|post|put|patch|delete)\("[^"]*(media|outlet|kol|outreach|press|logistic|checklist|measurement|prospect|shortlist)'
TABLE_RE = r'CREATE TABLE [a-z_."]*(media_list|outlet|kol_|outreach|press_release|logistic|checklist|prospect|shortlist)'
routes_new = [x for x in git("grep", "-c", "-E", ROUTE_RE, "--", "app", check=False).splitlines() if x]
tables_new = [x for x in git("grep", "-i", "-E", TABLE_RE, "--", "migrations", check=False).splitlines() if x]
kol_sql = git("grep", "-i", "-n", "-E", r"\bKOL\b", "--", "migrations", check=False).splitlines()
role_files = [x for x in git("grep", "-l", "ai-pr-influencer-event-coordinator", "--", "catalog", "app", "migrations", "tests", check=False).splitlines() if x]
INV = c.fact(new_routes=len(routes_new), new_tables=len(tables_new), kol_sql_lines=len(kol_sql), role_files=len(role_files))
assert (INV["new_routes"], INV["new_tables"], INV["kol_sql_lines"], INV["role_files"]) == (0, 0, 1, 1) and kol_sql[0].startswith("migrations/influence/001_briefs.sql:2:-- "), (routes_new, tables_new, kol_sql, role_files)
assert role_files == ["catalog/agent_roles.json"], role_files
WRAPPED = (W / "tmp" / "r92-ledger-wrap.txt").read_text(encoding="utf-8").split("\n")
if WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
LINES_READ = c.fact(lines_read=len(WRAPPED), lines_nonempty=sum(1 for row in WRAPPED if row.strip()))["lines_read"]
NONEMPTY = sum(1 for row in WRAPPED if row.strip())
san = c.rows[c._line("| Sàn test |")]
SM = re.search(r"trên cây `([0-9a-f]{7})`.*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", san)
assert SM and SM.group(1) == FCT["floor_code"], san[:220]
FLOOR = c.fact(floor=[int(SM.group(n)) for n in (2, 3, 4, 5)])["floor"]
assert FLOOR == [1189, 737, 452, 43], FLOOR
lesson_nums = [int(row.split(".")[0]) for row in rows_of(repo / "docs" / "AMC-AUTO-DEV-LESSONS.md") if re.match(r"^\d+\. ", row)]
assert lesson_nums[-1] == 140, lesson_nums[-3:]
LESSON_REFS = c.fact(lesson_refs=[lesson_nums[-7], lesson_nums[-1]])["lesson_refs"]

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [91, 90, 1, 17, 1, 25], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("11", "12", "98", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
           next_review_run=int(sched.group(5)), next_r32=int(sched.group(8)), since8=values[4], counters=values)
assert (N["review_no"], N["next_review_no"], N["next_review_run"], N["next_r32"]) == (11, 12, 98, 97), N
items_before = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tb = Counter(r.rstrip().split("|")[-2].strip() for r in items_before)
blocked = [r.split("|")[1].strip() for r in items_before if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items_before), tb["DONE"], tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"], blocked) == (62, 23, 36, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items_before), tb, blocked)
c.items(len(items_before), tb["DONE"])
c.fact(tally_before=dict(tb))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
tally_delta = len(tally_lines) - folded_before
assert tally_delta >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before, values[3])
c.fact(tally_delta=tally_delta, tally_after_lines=len(tally_lines))
EN, ST_ = APPF["app"]["enabled"], APPF["app"]["status"]
assert (EN, ST_) == (1, "active"), APPF
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + tally_delta, values[4] + 1, values[5] + 1]
c.fact(new_counters=NEW_COUNTERS)

# --- 15-field sheet of AD-60 in ledger section 8, before any code ------------------------------------------------------------------------
assert not any(line.startswith(f"### {CODE} · ") for line in c.rows), "AD-60 already has a sheet"
assert any(line.startswith("### AD-35 ") for line in c.rows), "AD-35 sheet must remain in section 8"
SHEET = [
    f"### {CODE} · MKT-14 ngoài tín hiệu nghiệm thu trong sandbox: nghiên cứu và danh sách chọn KOL/phương tiện, bản thảo với kiểm «giữ đúng phạm vi», hồ sơ thỏa thuận, hậu cần sự kiện và đo lường",
    "",
    f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `{CODE}`.",
    "",
    "Ưu tiên bậc 3, phần ngoài tín hiệu nghiệm thu của MKT-14; thứ tự của review 8 lần thứ 11 (sau `AD-57`: AD-60, rồi AD-59). Phụ thuộc: brief truyền thông đã có (`AD-09`: `app/influence.py`, `migrations/influence/001_briefs.sql`), khách, thương hiệu, thành viên với vai nội bộ và vai khách, sự kiện audit, chính sách dòng (`member_role`, `client_scope`). "
    "Rủi ro: sản phẩm bị đọc là đã gửi thư, đã ký hợp đồng hay đã chi trả trong khi nó chỉ ghi lại việc nhân viên làm bên ngoài; số do người nhập bị đọc là số đã đối soát; kiểm phạm vi bằng quy tắc bị đọc là kiểm bằng mô hình; bảng mới trên PostgreSQL lab khác SQLite (độ rộng, chính sách, trigger); giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | {CODE}. Mỗi lượt của hạng mục lấy khóa với mã `{CODE}`; nhãn `{PREFIX}`, `AD-60b` chỉ dùng trong tên log và bằng chứng. Lượt {RUN} (`{PREFIX}`) mở hạng mục bằng phiếu này, sáu quyết định thiết kế ở lưu trữ phần B và ba nguồn ở phần C; chưa viết mã. |",
    f"| 2. Background | Module MKT-14 (PR & Influence) ở `docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]} liệt kê {FCT['module_parts']} phần: media list, PR brief, press release draft, KOL research, outreach draft, rights/contract records, events; workflow WF-15 (dòng {SPEC[1]} của đặc tả, dòng {WB[0]} của danh mục công việc, `catalog/workflows.json`) có điểm khởi phát «communications brief», các bước «research → shortlist → outreach draft → brief/contract checklist → logistics → measurement», ghi chú «Phát ngôn từ một mẫu giữ đúng phạm vi» và điều kiện «KOL/giá/thỏa thuận cần người phê duyệt»; vai `ai-pr-influencer-event-coordinator` (dòng {WB[2]}) «Chốt quyền hình ảnh và phát ngôn → brand duyệt brief KOL/sự kiện», trong `catalog/agent_roles.json` còn `specification_only`, không có công cụ và không có bộ điều hợp (chỉ tệp khai vai nhắc đến nó). "
    f"Tín hiệu nghiệm thu của module («Duyệt quyền hình ảnh, claim và phát ngôn KOL trước khi bàn giao») đã làm ở `AD-09` (đóng ở mức L3 trong lab ngày 13/12/2026; phiếu ở lưu trữ phần E): brief truyền thông với mục ba loại, bản đánh số, lần duyệt của người liên hệ theo số bản và digest, lượt bàn giao. "
    f"Kiểm kê bằng lệnh trên cây `{PREV}` (`r92_inventory.py`): `AD-09` có {OLD['old_routes']} thao tác, {OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_triggers']} trigger, {OLD['old_tests']} hàm phép thử API và {OLD['old_browser']} hành trình Chromium; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng về nghiên cứu, danh sách chọn, thư liên hệ, thông cáo, hồ sơ thỏa thuận, hậu cần hay đo lường; dưới `migrations/` chữ KOL chỉ có trong chú thích của `001_briefs.sql`. "
    "Đã có để dùng lại: khách, thương hiệu, thành viên, sự kiện audit, chính sách dòng, mẫu bản đánh số và lần duyệt theo digest của `AD-09`, mẫu bàn giao có người nhận quyết định (`app/c3_strategy_handoff.py`), cách nói về số đo có nguồn và đối soát (`app/measurement_integrity.py`). |",
    "| 3. Business objective | Sau khi thương hiệu duyệt brief, điều phối viên PR/KOL/sự kiện của agency chạy phần còn lại của WF-15 trong một chỗ truy vết được cho từng brief: đã nghiên cứu ai và vì sao, ai vào danh sách chọn và được thương hiệu duyệt, văn bản nào chuẩn bị gửi và có giữ đúng phạm vi phát ngôn đã duyệt không, đã thỏa thuận gì (quyền hình ảnh, hợp đồng, mức phí), việc hậu cần nào phải xong trước sự kiện, và kết quả nào đã đăng kèm nguồn của số. "
    "Người liên hệ của khách đọc và duyệt danh sách chọn cùng các dòng thỏa thuận, không sửa được; chủ doanh nghiệp thấy chi phí và kết quả theo từng brief, phân biệt số do người khai với số đã đối soát. Sản phẩm không gửi thư, không liên hệ KOL, không ký, không chi trả, không tạo tương tác. "
    "Hạng mục này không thêm năng lực AI: vai điều phối vẫn là đặc tả, bản thảo do người viết; nó dựng dữ liệu có cấu trúc (brief đã duyệt, ứng viên, bản thảo, số đo) để một vai AI có bộ điều hợp và ngân sách sau này mới có thể viết bản thảo từ đó. Ở sandbox chưa có người dùng thật: đây là bằng chứng tích hợp, chưa phải giá trị đã đo. |",
    f"| 4. Canonical references | `docs/PRODUCT_SPEC_V1.md`: dòng {SPEC[0]} (MKT-14), dòng {SPEC[1]} (WF-15); `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]} (WF-15), {WB[1]} (MKT-14), {WB[2]} (vai AI PR/Influencer/Event Coordinator); `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI[0]} (PR và truyền thông, affiliate và influencer, sự kiện và offline), dòng {MI[1]} («Marketing có trách nhiệm»: không tương tác giả, không tuyên bố khi chưa có nguồn, quản lý consent, bản quyền và phê duyệt nội dung có rủi ro), dòng {MI[2]} (PR, đối tác, sự kiện, offline gắn MKT-14 và WF-15); `catalog/workflows.json` (WF-15); `catalog/agent_roles.json` (`ai-pr-influencer-event-coordinator`); `docs/IMPLEMENTATION_STATUS.md` dòng {ST[0]} và {ST[1]}; `docs/PR9-TRACEABILITY.md` dòng {TR}; mục 3, mục 4 và mục 5 của sổ; mục 10 của sổ (giới hạn của hạng mục); phiếu `AD-09` ở lưu trữ phần E; `app/influence.py`, `migrations/influence/001_briefs.sql`, `tests/test_influence.py`; `app/c3_strategy_handoff.py` (mẫu bàn giao có người nhận quyết định), `app/measurement_integrity.py` (số có nguồn, có đối soát), `app/delivery.py` (đường giao cho khách), `app/campaign_operations.py` (từ vựng lệnh đóng); `docs/PR16-ONBOARDING.md` (cấu trúc tài liệu module). |",
    f"| 5. Current baseline commit | `main` tại `{HEADFULL}` (đầu lượt {LOCK} ngày {DAY}); sàn bộ mặc định đo trên cây `{FCT['floor_code']}` ({FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest), bộ đầy đủ có PostgreSQL đo lần cuối trên cây `{FCT['pg_full']}`. |",
    "| 6. Scope | Phần một (làm trước), nghiên cứu và danh sách chọn (`influence_prospects`, `influence_prospect_decisions`, thuộc một brief đã bàn giao): ứng viên ba loại (`kol`, `koc`, `media`) với tên hiển thị, nền tảng hoặc tòa soạn, chuyên mục, vùng, ngôn ngữ, dải khán giả, dải phí, ghi chú nguồn và lý do phù hợp; nhân viên từ `editor` thêm và sửa theo `expected_version`; trạng thái `researched` → `shortlisted` (và trở lại `researched`); người liên hệ của khách của brief duyệt hoặc từ chối một ứng viên đang `shortlisted` theo `expected_version` và digest của nội dung hiện tại, lần từ chối kèm lý do, cả hai chỉ ghi thêm; sửa nội dung ứng viên làm các lần duyệt và từ chối trước hết hiệu lực (tính lúc đọc); nhân viên ghi `contacted`, `agreed`, `declined` chỉ trên ứng viên đang được khách duyệt ở nội dung hiện tại, và `declined` chỉ sau khi đã `contacted`. "
    "Phần hai, bản thảo và kiểm «giữ đúng phạm vi» (`influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`): bản thảo ba loại (`outreach`, `press_release`, `statement`) có bản đánh số và digest như mục của brief; một thao tác kiểm bằng quy tắc: mọi đoạn trích trong dấu « » và mọi số liệu của bản thảo phải có nguyên văn trong một bản đang được duyệt của mục brief; kết quả chỉ thêm, gắn với số bản và digest của bản thảo; đánh dấu «đã kiểm» chỉ nhận khi có kết quả `within_scope` của đúng digest đó. "
    "Phần ba, hồ sơ quyền, hợp đồng, giá và thù lao (`influence_agreements`, chỉ thêm, theo ứng viên): tham chiếu biểu mẫu đồng ý quyền hình ảnh và digest của nó, trạng thái hợp đồng `drafted` → `sent_outside` → `signed`, mức phí khai theo tiền tệ và đơn vị; mỗi dòng do người liên hệ của khách duyệt theo số bản và digest trước khi được ghi `signed`. "
    "Phần bốn, hậu cần sự kiện (`influence_event_tasks`, theo brief): việc có tiêu đề, hạn mang múi giờ, người phụ trách, trạng thái `todo` → `done`; khách đọc được, không sửa được. "
    "Phần năm, đo lường (`influence_outcomes`, theo ứng viên hoặc bản thảo): lượt đăng với địa chỉ dạng văn bản, ngày đăng, số khai (lượt tiếp cận, lượt xem, tương tác, bài đăng lại) kèm nguồn và ngày; trạng thái `declared` cho tới khi có digest của biên lai thì thành `reconciled`; tổng hợp tính lúc đọc, không lưu. "
    "Nối «bàn giao»: các bảng của năm phần chỉ ghi được trên brief đã bàn giao; các bản đang được duyệt của brief là nguồn phát ngôn cố định cho phép kiểm ở phần hai. "
    "Mỗi phần có phép thử SQLite/PostgreSQL lab, kiểm kê mã định danh, đột biến nhánh `except`, giao diện ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím, trên trang `#/influence`, và tài liệu theo `docs/PR16-ONBOARDING.md`. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | Gửi thư liên hệ, thông cáo hay tin nhắn nào ra ngoài; liên hệ KOL, báo chí, đối tác thật; ký hợp đồng điện tử, thu chi, thù lao thật và chính sách giá (quyết định thương mại của chủ dự án); tải trang web, cào dữ liệu nền tảng hay gọi API ngoài để lấy số khán giả hay số đo; tạo tương tác, lượt xem, bài đăng hay đánh giá giả; bản thảo và phép kiểm phạm vi bằng mô hình (vai `ai-pr-influencer-event-coordinator` vẫn là đặc tả; cần ngân sách mô hình, chờ XD-02); kiểm pháp lý về quyền hình ảnh theo thị trường; nối brief với đơn hàng, đợt giao bản giao (`app/delivery.py`) hay lệnh chiến dịch (`app/campaign_operations.py`): chờ chủ dự án quyết có cần không. Không đổi số lược đồ 27; không đụng nguồn đóng băng ở mục 6; không đổi nhãn `specification_only`. |",
    "| 8. Functional requirements | Tiền tố tuyến phần thực thi: `/api/tenants/<tenant_id>/influence/briefs/<brief_id>/…` (router riêng trong tệp mới). Mọi bản ghi phần thực thi thuộc đúng một brief của tenant; brief phải ở trạng thái `handed_over`, không thì trả 409 và không ghi gì. Người của tenant khác và người liên hệ của khách khác nhận 404 như một mã không tồn tại, gửi hai lần không ghi gì. "
    "Ứng viên: nhân viên từ `editor` thêm và sửa theo `expected_version` (lệch trả 409); nội dung không đổi trả 422; `request_key` chống gửi trùng cho mỗi lần thêm; người liên hệ của khách của brief duyệt hoặc từ chối ứng viên `shortlisted` bằng `expected_version` và digest của nội dung hiện tại (lần từ chối phải có lý do); nhân viên ghi `contacted`, `agreed`, `declined` chỉ trên ứng viên đang được khách duyệt ở nội dung hiện tại, và `declined` chỉ sau khi đã `contacted`; sửa nội dung ứng viên làm các lần duyệt và từ chối trước hết hiệu lực (tính lúc đọc). "
    "Bản thảo: nhân viên lập bản thảo với bản 1, thêm bản kế tiếp theo digest đã đọc; phép kiểm phạm vi nhận số bản và digest của bản thảo, trả danh sách đoạn trích và số liệu không tìm thấy trong các bản đang được duyệt của brief; kết quả chỉ thêm; một bản nhiều nhất một kết quả `within_scope` dùng để đánh dấu «đã kiểm». "
    "Hồ sơ thỏa thuận: nhân viên ghi dòng hồ sơ; khách duyệt theo số bản và digest; `signed` chỉ nhận khi có lần duyệt của khách cho đúng dòng đó. Hậu cần: nhân viên thêm việc, đổi người phụ trách, hoàn thành; việc quá hạn tính lúc đọc. Đo lường: nhân viên ghi kết quả kèm nguồn và ngày; thiếu nguồn hoặc ngày trả 422; `reconciled` chỉ nhận khi có digest biên lai. "
    "Mỗi thao tác ghi của nhân viên để lại đúng một sự kiện audit; lần duyệt của khách để lại 0. Giờ theo đồng hồ của máy chủ, hạn mang múi giờ rõ. |",
    "| 9. Technical constraints | Dùng tiếp dòng migration riêng của module (`migrations/influence/002_execution.sql` nâng `amc_acl.influence_versions` lên `[1, 2]`; các phần sau thêm migration tiến, không sửa `001_briefs.sql`), cập nhật `migrations/apply.py` và cổng khởi động (`migrations/influence_contract.py`); số lược đồ 27 giữ nguyên. Mã đặt ở tệp mới (`app/influence_execution.py`, `app/influence_execution_models.py`), đăng ký trong `app/main.py`; không sửa `app/influence.py` trừ chỗ cần cho việc nối bàn giao. "
    "Trước khi viết mã: mở ghi chú phản hồi về bảng mới và về đồng hồ/rollback; đo bề rộng `varchar` bằng script; ghim mọi tuyến `POST` có trường `_id` vào `tests/test_body_identifier_inventory.py` và chạy riêng; ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`; mọi trigger chuyển trạng thái viết `IF wanted = 'nobody' OR (...)`; không đặt `FOR UPDATE` hàng cha trên đường thêm hàng con; đọc view trả về TRƯỚC `db.commit()` ở mọi nhánh kể cả replay; chính sách dòng không gọi OLD hay NEW (dùng trigger). Nhánh PostgreSQL lab của tệp phép thử mới chạy riêng; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn. |",
    "| 10. Acceptance criteria | Phần một: chuỗi đóng trên SQLite và PostgreSQL lab (brief đã bàn giao → thêm ứng viên → danh sách chọn → khách duyệt một, từ chối một → `contacted`, `agreed`); brief còn nháp, sai thứ tự trả 409, không ghi gì; âm: chéo tenant, chéo khách, SQL thô, audit, đột biến từng nhánh `except`; giao diện ba bề rộng, sáng và tối, bằng bàn phím. "
    "Phần hai đến năm: bản thảo có số ngoài phát ngôn đã duyệt → kiểm trả `outside_scope`, không đánh dấu được «đã kiểm»; dòng thỏa thuận `signed` chỉ nhận sau lần duyệt của khách; việc quá hạn hiện đúng ở lần đọc; có digest biên lai thì `reconciled`. "
    "Chung: ruff đạt, bộ mặc định không dưới sàn; hành trình đầy đủ ở lưu trữ phần B. Đóng khi đủ, tối đa L3 trong lab. |",
    "| 11. Test requirements | `tests/test_influence_execution.py` (tên chốt ở lượt viết mã): fixture `api` hai nhánh (SQLite + PostgreSQL lab; nhánh lab bỏ qua khi thiếu `AMC_TEST_PG`); chạy kèm `tests/test_influence.py`; kiểm kê mã định danh chạy riêng; bề rộng varchar và đột biến từng nhánh `except` đo trên lab. Giao diện `tests/browser_influence_execution.py` (import `client` từ `tests/browser_c3_content_gate.py`, ngoài bộ mặc định). Dữ liệu thử gồm ít nhất ba ngành. |",
    "| 12. Security requirements | Cô lập tenant và khách ở cả API và RLS (ENABLE + FORCE ROW LEVEL SECURITY): bản ghi phần thực thi đọc được khi đọc được brief của nó; người của tenant khác và người liên hệ của khách khác nhận 404; nhân viên từ vai `editor` ghi, người liên hệ của khách chỉ ghi lần duyệt của mình; bản của bản thảo, kết quả kiểm và dòng hồ sơ thỏa thuận chỉ nhận thêm, chuyển trạng thái do trigger giữ (42501 khi vi phạm ở PostgreSQL); vai `amc_runtime` không có quyền `DELETE` trên bảng nào của hạng mục; mọi thân yêu cầu bật `extra='forbid'` và `str_strip_whitespace=True`; không trường nào nhận bí mật, dữ liệu cá nhân thật hay địa chỉ liên hệ thật (chỉ dữ liệu tổng hợp); không tải địa chỉ web, không gọi API ngoài; số đo luôn kèm nguồn; không trường nào lưu kết quả tính sẵn; lỗi bảo mật nghiêm trọng phát hiện được ưu tiên sửa ngay. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ khi áp dụng; lưu trữ phần A, B, C, D; khi đóng hạng mục: tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo mẫu 5 mục của `docs/PR16-ONBOARDING.md` (ghi rõ mức L3 trong lab, phần chưa làm và câu hỏi chờ chủ dự án; viết cho cả AD-09 và AD-60), cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, giữ nguyên các bộ đếm nghiệm thu. |",
    f"| 14. Required evidence | `$W/evidence/{CODE}/`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/tmp/r92_inventory.py`, `$W/tmp/r92.py`, `$W/tmp/r92_check.py`, `$W/tmp/r92_seed.py`, `$W/tmp/r92_spotcheck.py`; số đo, đột biến và ảnh chụp các lượt sau ghi thêm ở cuối trường này. |",
    f"| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ giữ khóa: commit phần xanh, ghi phần dở ở trường này, giữ IN_PROGRESS; hoàn nguyên bằng `git checkout`. Chờ chủ dự án (không chặn phần sandbox): bản thảo và phép kiểm phạm vi bằng mô hình (ngân sách mô hình, XD-02); gửi thư liên hệ và thông cáo qua kênh thật; hợp đồng điện tử, chi trả, thù lao thật và chính sách giá; biểu mẫu đồng ý quyền hình ảnh theo thị trường; brief có gắn với đơn hàng, đợt giao bản giao hay lệnh chiến dịch không; ai duyệt ở tenant không có người liên hệ của khách. "
    f"Bàn giao từ lượt mở {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một (nghiên cứu và danh sách chọn `influence_prospects` trên brief đã bàn giao: phép thử cháy trước, migration `002_execution.sql` với `influence_versions` mức 2, API, kiểm kê, bề rộng cột, đột biến) theo sáu quyết định ở lưu trữ phần B. |",
]
assert len(SHEET) == 23 and SHEET[6] == "| Trường | Nội dung |" and SHEET[22].startswith("| 15. Stop, rollback, handoff |")
assert [line[2:line.index(".")].strip() for line in SHEET[8:]] == [str(n) for n in range(1, 16)]


def field_body(number):
    """The body cells of a sheet row `| <label> | <body> |`, without label and closing pipe."""
    line = next(l for l in SHEET if l.startswith(f"| {number}. "))
    return " | ".join(line.rstrip()[2:-1].split(" | ")[1:])


# A new sheet counts as wholly added in this run: fields 10 and 11 must fit the review caps by themselves.
FIELD_WIDTHS = [len(field_body(n)) for n in (10, 11)]
assert FIELD_WIDTHS[0] <= FCT["caps"][0] and FIELD_WIDTHS[1] <= FCT["caps"][1], FIELD_WIDTHS
c.fact(field10=FIELD_WIDTHS[0], field11=FIELD_WIDTHS[1])
no_stray_script(*SHEET)
c.add_brief(SHEET + [""])
h = c._line(f"### {CODE} · ")
assert c.rows[h - 1] == "" and c.rows[h + 23] == "" and c.rows[h + 24].startswith("## 9. Milestone hiện tại và tiêu chí")

# --- archive: 6 design decisions (part B), 3 verified sources (part C), journal (part A) -------------------------------------------------
DECISIONS = [
    f"| {DAY} | Chia `AD-60` (phần ngoài tín hiệu nghiệm thu của MKT-14) thành năm phần sandbox theo đúng các bước của WF-15 — nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường — và giữ gửi thư thật, liên hệ KOL/báo chí thật, hợp đồng điện tử, chi trả, chính sách giá, biểu mẫu pháp lý theo thị trường và bản thảo bằng mô hình ở diện chờ chủ dự án | Khớp {FCT['module_parts']} phần của MKT-14 (`docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]}) và sáu bước của WF-15 (`catalog/workflows.json`) mà không vượt quyền: gửi ra ngoài và chi trả bị cấm, mẫu phát ngôn bằng mô hình gắn ngân sách XD-02; mỗi phần gọn trong một lượt như cách chia của `AD-57` và `AD-58` | Gom cả năm phần vào một đợt (quá lớn cho một lượt giữ khóa dưới hai giờ); dựng bản thảo giả bằng mẫu có sẵn rồi gọi là năng lực AI (làm hình thức); tự dựng gửi thư và thanh toán thử (vi phạm giới hạn quyền) | Đọc «AD-60 xong» không có nghĩa đã gửi thư, đã ký hợp đồng hay đã chi trả; vai `ai-pr-influencer-event-coordinator` vẫn không chạy | Vòng tự động (quyết định kỹ thuật trong sandbox; phần bị chặn giữ cho chủ dự án) |",
    f"| {DAY} | Lượt «bàn giao» của brief (`AD-09`) mở pha thực thi: các bản ghi của năm phần chỉ ghi được trên brief đã bàn giao (không thì 409 và không ghi gì), và các bản đang được duyệt của mục brief là nguồn phát ngôn cố định cho phép kiểm phạm vi; bản thân lượt bàn giao không đổi; mở rộng bằng migration tiến `migrations/influence/002_execution.sql` (`amc_acl.influence_versions` mức 2), không sửa `001_briefs.sql` | Sau bàn giao brief không đổi nữa (đã có trigger của `AD-09`), nên các bản đã duyệt là một nguồn cố định: nối bàn giao vào một đường thật trong sản phẩm (WF-15 khởi phát bởi «communications brief») thay vì một lượt chuyển trạng thái đứng riêng; mô hình bàn giao có nguồn đã duyệt giống `app/c3_strategy_handoff.py` | Nối sang đường giao bản giao (`app/delivery.py`) hay lệnh chiến dịch (`app/campaign_operations.py`) ngay (cần gắn brief với đơn hàng: quyết định sản phẩm chưa có); cho ghi bản ghi thực thi cả khi brief còn nháp (mất nghĩa của chữ duyệt trước khi làm) | Brief chưa có đơn hàng nên chưa vào đợt giao của khách; việc nối đó chờ chủ dự án | Vòng tự động |",
    f"| {DAY} | Điều kiện «KOL/giá/thỏa thuận cần người phê duyệt» của WF-15 thực hiện bằng đúng mẫu của `AD-09`: người liên hệ của khách của brief duyệt hoặc từ chối ứng viên trong danh sách chọn và duyệt dòng thỏa thuận theo `expected_version` và digest; nhân viên chỉ ghi kết quả xảy ra bên ngoài (`contacted`, `agreed`, `declined`, `sent_outside`, `signed` kèm tham chiếu); sản phẩm không gửi gì và không chi gì | Cùng một ranh giới người làm và người duyệt đã chốt cho brief (`AD-09`, lưu trữ phần B); dữ liệu tổng hợp trong lab không được đứng tên người hay tổ chức thật; ghi lại thay vì thay thế hành động ngoài giữ hạng mục trong phạm vi được cấp quyền | Cho nhân viên nội bộ tự duyệt (mất ranh giới); dựng kết nối gửi email và ký điện tử thử (ngoài phạm vi, rủi ro pháp lý và chi tiêu) | Tenant không có người liên hệ của khách thì chưa có ai duyệt (câu hỏi cũ của `AD-09` vẫn mở); «đã ký» trong sản phẩm chỉ là một tham chiếu do nhân viên nhập | Vòng tự động; chủ dự án quyết ai duyệt ở tenant in-house |",
    f"| {DAY} | Kiểm «giữ đúng phạm vi» của bản thảo là một quy tắc tất định, không phải mô hình: mọi đoạn trích trong dấu « » và mọi số liệu của bản thảo phải có nguyên văn trong một bản đang được duyệt của mục brief; kết quả chỉ thêm, gắn với số bản và digest của bản thảo, và đánh dấu «đã kiểm» chỉ nhận với kết quả `within_scope` của đúng digest đó | Ghi chú của WF-15 («Phát ngôn từ một mẫu giữ đúng phạm vi») và «Marketing có trách nhiệm» (không tuyên bố khi chưa có nguồn) đạt được mà không cần ngân sách mô hình (XD-02 còn chờ); một quy tắc đọc được, phép thử được, không cho kết quả thay đổi giữa hai lần chạy | Dùng mô hình chấm điểm phạm vi (chưa có model chạy, không tái lập được, không có ngân sách); chỉ dựa vào con người đọc (không có dấu vết nào chứng minh bản nào đã kiểm) | Quy tắc bắt trùng nguyên văn nên không bắt diễn đạt lại nghĩa ngoài phạm vi; dùng mô hình sau này là quyết định của chủ dự án; khi đó quy tắc này vẫn là tầng kiểm cuối | Vòng tự động |",
    f"| {DAY} | Số đo của `AD-60` là số do người khai: mỗi kết quả phải có nguồn và ngày, trạng thái `declared` cho tới khi có digest của biên lai thì thành `reconciled`; tổng hợp tính lúc đọc và không lưu; không tải trang web, không gọi API ngoài, không tạo tương tác | Cách nói «thiếu nguồn» và «đối soát» đã có ở `app/measurement_integrity.py`; đối chiếu số trong lab với biên lai tổng hợp thì trung thực hơn một số đẹp không nguồn; «Marketing có trách nhiệm» cấm tương tác giả và số đo bịa | Tự lấy số từ nền tảng bằng API (ngoài phạm vi quyền, cần khóa API thật); lưu tổng cộng trong bảng (lệch khi sửa dòng gốc); cho nhập số không nguồn (số bịa trôi nổi) | Số do người khai có thể sai cho tới khi đối soát; trong lab không có biên lai thật, phép thử chỉ chứng minh quy tắc | Vòng tự động |",
    f"| {DAY} | Mỗi phần của `AD-60` đóng bằng một hành trình nghiệm thu cố định, chép vào trường 10 của phiếu ở lượt làm phần đó. Phần một: brief đã bàn giao → nhân viên thêm ba ứng viên (KOL, KOC, phương tiện) → hai ứng viên vào danh sách chọn → người liên hệ của khách duyệt một theo `expected_version` và digest, từ chối một kèm lý do → nhân viên ghi `contacted` rồi `agreed` cho ứng viên được duyệt; `declined` khi chưa `contacted` trả 409; `contacted` trên ứng viên bị khách từ chối trả 409, không ghi gì; thêm ứng viên trên brief còn nháp trả 409; âm: chéo tenant, chéo khách (gửi hai lần, có đối chứng), SQL thô gồm `wanted = 'nobody'`, audit nhân viên một / khách không, đột biến từng nhánh `except`, toàn dấu cách 422, cổng khởi động `influence_versions` mức 2; giao diện ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím. Phần hai: bản thảo thư liên hệ trích một câu phát ngôn đã duyệt và một số liệu không có trong claim đã duyệt → kiểm trả `outside_scope` nêu đúng số liệu đó, đánh dấu «đã kiểm» bị từ chối → bản kế tiếp bỏ số liệu → kiểm trả `within_scope` cho đúng digest → đánh dấu được nhận; đánh dấu với digest của bản cũ trả 409. Phần ba: ghi dòng thỏa thuận có mức phí → khách duyệt theo số bản và digest → `signed` được nhận; `signed` khi chưa có lần duyệt trả 409, không ghi gì. Phần bốn: thêm ba việc có hạn và người phụ trách, hoàn thành hai việc, việc còn lại quá hạn hiện đúng ở lần đọc; khách sửa nhận 404. Phần năm: hai kết quả có nguồn và ngày, bản tóm tắt tính lúc đọc đúng tổng; thiếu nguồn trả 422; có digest biên lai thì `reconciled` | Hành trình của năm phần dài hơn giới hạn {FCT['caps'][0]} ký tự mỗi lượt của review 10 cho trường 10; giữ nguyên văn ở đây để lượt làm từng phần chép vào trường 10 mà không thiết kế lại | Viết tắt hành trình ở trường 10 rồi bỏ chi tiết (lượt sau phải thiết kế lại sau khi ngữ cảnh cũ đã rút gọn); viết vượt giới hạn review | Trường 10 của phiếu chưa có đủ tiêu chí từng phần cho tới lượt làm phần đó; mọi số trong hành trình là dữ liệu tổng hợp của lab | Vòng tự động |",
]
for row in reversed(DECISIONS):
    assert row.count(" | ") == 5 and "{" not in row and "trách nghiệm" not in row, row[:60]
    no_stray_script(row)
    c.decision(row)

SOURCES = [
    f"| {DAY} | Bảy phần của MKT-14, các bước và điều kiện của WF-15, vai AI điều phối PR/sự kiện | `docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]}, {SPEC[1]}; `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]}, {WB[1]}, {WB[2]}; `catalog/workflows.json` (WF-15); `catalog/agent_roles.json` (`ai-pr-influencer-event-coordinator`); `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI[0]}, {MI[1]}, {MI[2]} | Văn bản điều lệ trong repo, đọc nguyên văn ở lượt này | MKT-14 có {FCT['module_parts']} phần; WF-15 khởi phát bởi brief truyền thông và đi sáu bước với điều kiện «KOL/giá/thỏa thuận cần người phê duyệt»; vai điều phối là `specification_only`, không công cụ, không bộ điều hợp | Phạm vi trường 6 và trường 7 của phiếu AD-60; ranh giới không thêm năng lực AI |",
    f"| {DAY} | Nền tảng brief truyền thông đã đóng (`AD-09`) và kiểm kê mã nguồn hiện có | Phiếu `AD-09` ở lưu trữ phần E; `app/influence.py`, `migrations/influence/001_briefs.sql`, `tests/test_influence.py`, `tests/browser_influence.py`; `docs/IMPLEMENTATION_STATUS.md` dòng {ST[0]}, {ST[1]}; `docs/PR9-TRACEABILITY.md` dòng {TR}; đo bằng `$W/tmp/r92_inventory.py` trên `{PREV}` | Mã và phiếu đã đóng ở mức L3 trong lab + lệnh `git grep` ở lượt này | `AD-09` có {OLD['old_routes']} thao tác, {OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_triggers']} trigger, {OLD['old_tests']} hàm phép thử API và {OLD['old_browser']} hành trình Chromium; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng cho các phần còn lại | Mở rộng tiếp dòng `migrations/influence/` bằng migration tiến mức 2; dữ liệu thực thi chỉ trên brief đã bàn giao |",
    f"| {DAY} | Các mô-đun láng giềng cho ba quyết định kỹ thuật | `app/c3_strategy_handoff.py` (bàn giao có người nhận quyết định), `app/measurement_integrity.py` (số có nguồn, có đối soát), `app/delivery.py` (đường giao cho khách), `app/campaign_operations.py` (từ vựng lệnh đóng); `docs/AMC-AUTO-DEV-LESSONS.md` bài {LESSON_REFS[0]} đến {LESSON_REFS[1]} | Mã trong repo đọc ở lượt này + bằng chứng tự đo trong lab của các lượt {FCT['lab_runs'][0]} đến {FCT['lab_runs'][1]} | Có sẵn mẫu nguồn đã duyệt cố định cho pha sau, cách nói về số đo và đường giao; trên PostgreSQL lab cần `wanted = 'nobody'` trong trigger, không `FOR UPDATE` hàng cha khi chèn hàng con, đo bề rộng `varchar`, ghim route POST có `_id`, ghi fingerprint trước migrate | Đưa thẳng vào trường 9 và trường 12 của phiếu AD-60 trước khi viết mã |",
]
for row in reversed(SOURCES):
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.source(row)
no_stray_script(*SOURCES)

c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {CODE} | Mở hạng mục `{CODE}` (phần ngoài tín hiệu nghiệm thu của MKT-14 trong sandbox) bằng phiếu 15 trường ở mục 8 trước khi viết mã, sáu quyết định thiết kế ở lưu trữ phần B và ba nguồn ở phần C. "
    f"Kiểm kê bằng lệnh trên cây `{PREV}` (`$W/tmp/r92_inventory.py`): `AD-09` đã có {OLD['old_routes']} thao tác, {OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_triggers']} trigger, {OLD['old_tests']} hàm phép thử API và {OLD['old_browser']} hành trình Chromium; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng cho nghiên cứu, danh sách chọn, thư liên hệ, thông cáo, hồ sơ thỏa thuận, hậu cần hay đo lường; vai `ai-pr-influencer-event-coordinator` chỉ được khai trong `catalog/agent_roles.json`, chưa có bộ điều hợp. "
    "Chốt phạm vi năm phần sandbox theo các bước của WF-15: nghiên cứu và danh sách chọn (`influence_prospects`, `influence_prospect_decisions`); bản thảo với kiểm «giữ đúng phạm vi» bằng quy tắc tất định (`influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`); hồ sơ quyền, hợp đồng, giá và thù lao (`influence_agreements`); hậu cần sự kiện (`influence_event_tasks`); đo lường (`influence_outcomes`, số khai có nguồn, `declared` rồi `reconciled`). Lượt bàn giao của brief mở pha thực thi; khách duyệt ứng viên và dòng thỏa thuận theo `expected_version` và digest; mở rộng bằng migration tiến `002_execution.sql` trên dòng `migrations/influence/`. "
    "Gửi thư thật, liên hệ KOL/báo chí thật, hợp đồng điện tử, chi trả, chính sách giá, biểu mẫu pháp lý theo thị trường, bản thảo bằng mô hình và việc nối brief với đơn hàng hay lệnh chiến dịch giữ ở diện chờ chủ dự án. Hạng mục không thêm năng lực AI. "
    f"Không viết mã, không đổi tệp dưới `app/`, `migrations/` hay `tests/` nên không chạy lại bộ thử mặc định (sàn giữ nguyên {FLOOR[0]} thu thập / {FLOOR[1]} đạt / {FLOOR[2]} bỏ qua / {FLOOR[3]} subtest trên cây `{FCT['floor_code']}`). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST_}` ở đầu lượt ({GAP} phút sau lượt trước nhả khóa). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). | commit sổ và lưu trữ của lượt này (không đổi mã) | không chạy bộ thử (không đổi mã); kiểm kê `$W/tmp/r92_inventory.py`, `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: lấy khóa bằng mã `{CODE}` và viết mã phần một (nghiên cứu và danh sách chọn) theo phiếu ở mục 8 và sáu quyết định ở phần B |")

# --- the ledger: sections 7, 12, 0 -------------------------------------------------------------------------------------------------------
i = c._line(f"| {CODE} |")
row60 = c.rows[i]
assert row60.endswith("| OPEN |"), row60[-60:]
trust_text(row60)
stem = row60[:-len("| OPEN |")].rstrip()
c.rows[i] = stem + f". Mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã; năm phần: nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường; lượt bàn giao của brief mở pha thực thi; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |"
items_after = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 35, 1, 3), (len(items_after), tally)
c.items(len(items_after), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
c.pipe("| Chờ chủ dự án |",
       f"Thêm từ lượt {AT} ngày {DAY} (`AD-60`, phần ngoài tín hiệu nghiệm thu của MKT-14): bản thảo và phép kiểm phạm vi bằng mô hình (ngân sách mô hình, XD-02); gửi thư liên hệ và thông cáo qua kênh thật; hợp đồng điện tử, chi trả, thù lao thật và chính sách giá; biểu mẫu đồng ý quyền hình ảnh theo thị trường; brief có gắn với đơn hàng, đợt giao bản giao hay lệnh chiến dịch không")

c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
ORDINAL = {"hai": "ba", "ba": "bốn"}
assert CHECKED and OPENED_AT and COUNTS and (OPENED_AT.group(2), OPENED_AT.group(5)) == (str(values[0]), str(values[0] - 1)), (CHECKED and CHECKED.groups(), OPENED_AT and OPENED_AT.groups())
assert (COUNTS.group(1).lower(), COUNTS.group(2)) == (words(values[0]), words(values[1])), (COUNTS.groups(), words(values[0]), words(values[1]))
COUNTS_OLD = f"{COUNTS.group(1)} lượt định kỳ có khóa tính đến lượt này; trong đó {COUNTS.group(2)} lượt có tiến triển"
for old, new in (
        (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (OPENED_AT.group(0), OPENED_AT.group(0).replace(f"ở đầu lượt {values[0]} (", f"ở đầu lượt {RUN} (").replace(f"lượt này mở lúc {OPENED_AT.group(3)}, {OPENED_AT.group(4)} phút sau khi lượt {OPENED_AT.group(5)} nhả khóa lúc {OPENED_AT.group(6)}", f"lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}").replace(f"lượt thứ {OPENED_AT.group(7)} liên tiếp", f"lượt thứ {ORDINAL[OPENED_AT.group(7)]} liên tiếp")),
        (COUNTS_OLD, f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
NOLOCK = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt không có khóa;", lich)
assert NOLOCK and NOLOCK.group(1) == words(values[3]), (NOLOCK and NOLOCK.groups(), words(values[3]))
c.swap("| Lịch |", f"{NOLOCK.group(1)} lượt không có khóa;", f"{words(NEW_COUNTERS[3])} lượt không có khóa;")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{CODE}` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã (phần ngoài tín hiệu nghiệm thu của MKT-14 trong sandbox: năm phần theo các bước của WF-15 — nghiên cứu và danh sách chọn, bản thảo với kiểm «giữ đúng phạm vi» bằng quy tắc, hồ sơ quyền/hợp đồng/giá và thù lao, hậu cần sự kiện, đo lường; lượt bàn giao của brief mở pha thực thi; gửi thư thật, chi trả, hợp đồng điện tử và bản thảo bằng mô hình chờ chủ dự án), sáu quyết định thiết kế ở lưu trữ phần B và ba nguồn ở phần C. "
    f"Kiểm kê trên cây `{PREV}`: `AD-09` có {OLD['old_routes']} thao tác, {OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_triggers']} trigger, {OLD['old_tests']} hàm phép thử API, {OLD['old_browser']} hành trình Chromium; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng cho phần mới. Không viết mã, không chạy lại bộ thử (sàn giữ nguyên {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest trên `{FCT['floor_code']}`). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST_}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{CODE}` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}: phiếu 15 trường ở mục 8 lập trước khi viết mã (năm phần: nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường; lượt bàn giao của brief mở pha thực thi; chưa viết mã). "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một (nghiên cứu và danh sách chọn `influence_prospects`) theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPENOLD = re.search(r"`AD-59` và `AD-60` \(phần ngoài tín hiệu nghiệm thu của hai module\) còn mở; `AD-57` đóng ở mức L3 trong lab ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4};", vk)
assert OPENOLD and vk.count("`AD-60` đang làm") == 0, "opening clause missing"
c.swap(VK, OPENOLD.group(0), OPENOLD.group(0).replace("`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở;", "`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) còn mở; `AD-60` đang làm;"))
TAILOLD = re.search(r"Việc kế: mở `AD-60` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD and vk.count("Việc kế: mở `AD-60` bằng phiếu") == 1, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"`AD-60` (MKT-14 ngoài tín hiệu nghiệm thu trong sandbox: nghiên cứu và danh sách chọn KOL/phương tiện, bản thảo với kiểm «giữ đúng phạm vi», hồ sơ thỏa thuận, hậu cần sự kiện, đo lường) đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {DAY}, sáu quyết định ở lưu trữ phần B. Việc kế: viết mã phần một của `AD-60` (nghiên cứu và danh sách chọn: phép thử cháy trước, migration v2, API), rồi các phần hai đến năm, trang, tài liệu và đóng ở mức L3 trong lab, rồi AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
knext = c.rows[c._line("| Kế tiếp |")]
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
LASTSEG = tailtxt[:-2].rsplit("; ", 1)[1]
assert LASTSEG.startswith(f"Lượt {values[0]} ("), LASTSEG
c.tail("| Kế tiếp |", LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): mở AD-60 bằng phiếu 15 trường ở mục 8 trước khi viết mã (sáu quyết định ở phần B, ba nguồn ở phần C, không viết mã)")

k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` (đang IN_PROGRESS; phiếu 15 trường ở mục 8, sáu quyết định ở lưu trữ phần B) và viết mã phần một của `{CODE}` (nghiên cứu và danh sách chọn `influence_prospects` với các lần duyệt và từ chối của khách `influence_prospect_decisions`, trên brief đã bàn giao). Thứ tự: ",
    "(1) TRƯỚC khi viết mã: mở ghi chú phản hồi về bảng mới (`feedback/amc-new-table-sqlite-vs-postgres.md`) và về đồng hồ/rollback (`feedback/amc-ordering-clock-and-rollback-expiry.md`); ",
    "(2) viết phép thử cháy trước `tests/test_influence_execution.py` (chuỗi nghiệm thu phần một, chéo tenant và chéo khách gửi 2 lần có đối chứng, SQL thô RLS gồm trigger `wanted = 'nobody'`, audit 1/0, chèn đối thủ từng nhánh `except`, chuỗi trống 422, cổng khởi động `influence_versions` mức 2); ",
    "(3) triển khai `migrations/influence/002_execution.sql` (nâng `amc_acl.influence_versions` lên `[1, 2]`), cập nhật `migrations/apply.py`, `migrations/influence_contract.py` và `tests/test_influence.py` (cổng khởi động v2), viết `app/influence_execution_models.py` (`GUARDS` SQLite), `app/influence_execution.py`, đăng ký trong `app/main.py`, ghim mọi route POST có trường `_id` ở `tests/test_body_identifier_inventory.py`; ",
    "(4) đo bề rộng `varchar` bằng script, chạy kiểm kê riêng, chạy SQLite, ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`, chạy PostgreSQL lab (`test_influence_execution.py` + `test_influence.py`), đột biến từng nhánh `except` trên lab, ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch. ",
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa {FCT['caps'][0]} ký tự ở trường 10 và {FCT['caps'][1]} ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Sau `{CODE}`: AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: phiếu `{CODE}` ở mục 8, `app/influence.py`, `migrations/influence/001_briefs.sql` và `migrations/influence_contract.py`, `$W/tmp/r88.py` và `r89.py` (mẫu lượt viết mã của một hạng mục đã mở). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
    ))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST_}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST

print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": CODE, "prev": PREV, "head_full": HEADFULL, "lock": LOCKFULL,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "review": N,
             "old_influence": OLD, "inventory": INV, "decisions": len(DECISIONS), "sources": len(SOURCES),
             "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
             "lines_read": LINES_READ, "lines_nonempty": NONEMPTY, "floor_code": FCT["floor_code"], "floor": FLOOR, "tally_delta": tally_delta,
             "field_widths": FIELD_WIDTHS, "caps": FCT["caps"]}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-92.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")

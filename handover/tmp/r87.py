"""Run 87: open AD-57 (the part of SAA-09 beyond its acceptance signal in sandbox: help center, support tickets with
escalation to AD-06 incidents, and tenant feature flags; keeping live model switching, live external connectors, real
internal pricing, outbound alerts and cross-tenant super-admin console owner-gated) with its 15-field sheet in ledger
section 8 BEFORE any code, 5 design decisions in archive part B, and 3 verified sources in archive part C.
No file under app/, migrations/ or tests/ is touched, so the default suite is not re-run (floor remains 1171/729/442/43
on 424b4f4).
Usage: r87.py <repo> <W> [--dry]"""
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

PREFIX, PREV, CODE = "AD-57a", "b54fc51", "AD-57"
EVIDENCE = W / "evidence" / "AD-57"
c = Closing(repo, W, DRY, "r87")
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


# --- facts: Git, lock, model, automation, charter, codebase inventory --------------------------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
c.commits(PREV, {})
assert git("status", "--porcelain") == "", "tree must be clean before writing run-87 records"
HEADFULL = c.fact(head_full=git("rev-parse", "HEAD"))["head_full"]
assert len(HEADFULL) == 40 and HEADFULL.startswith(PREV)
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if DRY else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58g-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP

spec = rows_of(repo / "docs" / "PRODUCT_SPEC_V1.md")
wb = rows_of(repo / "docs" / "AMC-WORK-BREAKDOWN.md")
mi = rows_of(repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md")
status = rows_of(repo / "docs" / "IMPLEMENTATION_STATUS.md")
trace = rows_of(repo / "docs" / "PR9-TRACEABILITY.md")
FCT = c.fact(
    spec_lines=[37, 89, 253], wb_lines=[20, 32, 50], mi_line=124, status_line=5, trace_line=37,
    schema=27, widths=[1440, 820, 390], hours=2, limits=[160, 8000, 4000, 80, 40, 400],
    http=[200, 201, 403, 404, 409, 422, 42501, 55000], fields=15, small=list(range(10)), caps=[700, 500],
    names=["AD-57", "AD-06", "AD-58", "AD-60", "AD-59", "AD-61", "AD-35", "AD-49", "AD-50", "SAA-09", "G-10", "XD-02"],
    tools=["r87.py", "r87_inventory.py", "001_incidents.sql", "002_help_tickets.sql", "003_feature_flags.sql", "PR16-ONBOARDING.md"],
    labels=[PREFIX, "AD-57b"], floor_code="424b4f4", pg_full="3f627c5",
)
SPEC, WB, MI, ST_LINE, TR_LINE = FCT["spec_lines"], FCT["wb_lines"], FCT["mi_line"], FCT["status_line"], FCT["trace_line"]
assert "Platform Super Admin" in spec[SPEC[0] - 1] and "| SAA-09 | Support/Admin |" in spec[SPEC[1] - 1] and "/operator/incidents" in spec[SPEC[2] - 1]
assert wb[WB[0] - 1].startswith("| WF-10 ") and wb[WB[1] - 1].startswith("| WF-22 ") and wb[WB[2] - 1].startswith("| SAA-09 | Support/Admin |")
assert "Vận hành phòng marketing và agency" in mi[MI - 1] and "Hỗ trợ và sự cố (SAA-09)" in status[ST_LINE - 1] and trace[TR_LINE - 1].startswith("| SAA-09 | Support/Admin | in_progress |")

sd_py = (repo / "app" / "support_desk.py").read_text(encoding="utf-8")
sd_sql = rows_of(repo / "migrations" / "support_desk" / "001_incidents.sql")
OLD = c.fact(old_routes=len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", sd_py, re.M)),
             old_tables=sum(1 for l in sd_sql if l.startswith("CREATE TABLE public.")),
             old_policies=sum(1 for l in sd_sql if l.startswith("CREATE POLICY ")))
assert (OLD["old_routes"], OLD["old_tables"], OLD["old_policies"]) == (8, 3, 7), OLD
routes_new = git("grep", "-c", "-E", r'@[a-z_]*router\.(get|post|put|patch|delete)\("[^"]*(help|article|ticket|feature[-_]flag)', "--", "app", check=False)
tables_new = git("grep", "-i", "-E", r'CREATE TABLE [a-z_."]*(help|article|ticket|feature_flag)', "--", "migrations", check=False)
INV = c.fact(new_routes=len([x for x in routes_new.splitlines() if x]), new_tables=len([x for x in tables_new.splitlines() if x]))
assert (INV["new_routes"], INV["new_tables"]) == (0, 0), (routes_new, tables_new)
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r87-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
san = c.rows[c._line("| Sàn test |")]
SM = re.search(r"trên cây sạch `([0-9a-f]{7})`.*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", san)
assert SM and SM.group(1) == FCT["floor_code"], san[:220]
FLOOR = c.fact(floor=[int(SM.group(n)) for n in (2, 3, 4, 5)])["floor"]
assert FLOOR == [1171, 729, 442, 43], FLOOR
lesson_nums = [int(row.split(".")[0]) for row in rows_of(repo / "docs" / "AMC-AUTO-DEV-LESSONS.md") if re.match(r"^\d+\. ", row)]
assert lesson_nums[-1] == 137, lesson_nums[-3:]
c.fact(lesson_refs=[lesson_nums[-4], lesson_nums[-2], lesson_nums[-1]])

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [86, 85, 1, 12, 4, 20], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)),
           next_review_run=int(sched.group(5)), next_r32=int(sched.group(8)), since8=values[4], counters=values)
items_before = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tb = Counter(r.rstrip().split("|")[-2].strip() for r in items_before)
blocked = [r.split("|")[1].strip() for r in items_before if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items_before), tb["DONE"], tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"], blocked) == (62, 22, 37, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items_before), tb, blocked)
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=list(range(74, RUN + 1)))["paused_runs"]
COUNT_WORD = {13: "mười ba", 14: "mười bốn", 15: "mười lăm"}
RUNLIST = ", ".join(str(x) for x in PAUSED[:-1]) + f" và {PAUSED[-1]}"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]

# --- 15-field sheet of AD-57 in ledger section 8, before any code ------------------------------------------------------------------------
assert not any(line.startswith(f"### {CODE} · ") for line in c.rows), "AD-57 already has a sheet"
assert any(line.startswith("### AD-35 ") for line in c.rows), "AD-35 sheet must remain in section 8"
SHEET = [
    f"### {CODE} · SAA-09 ngoài tín hiệu nghiệm thu trong sandbox: trung tâm trợ giúp, phiếu hỗ trợ (ticket) nối sự cố AD-06 và cờ tính năng theo tenant",
    "",
    f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `{CODE}`.",
    "",
    "Ưu tiên bậc 3, phần ngoài tín hiệu nghiệm thu của SAA-09; thứ tự của review 8 lần thứ 10 (sau AD-58: AD-57, rồi AD-60, rồi AD-59). Phụ thuộc: module hỗ trợ đã đóng (AD-06: `app/support_desk.py`, `migrations/support_desk/001_incidents.sql`), thành viên nội bộ/khách, khách, sự kiện audit, chính sách dòng (`member_role`, `client_scope`). "
    "Rủi ro: lộ bài nháp hay ghi chú nội bộ (`staff_only`) sang người liên hệ khách; thiếu nhánh `wanted = 'nobody'` trong trigger; giữ `FOR UPDATE` hàng cha làm treo đua ghi trên PostgreSQL lab; tự quyết cấu hình model/connector/giá nội bộ thuộc chủ dự án.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | {CODE}. Mỗi lượt của hạng mục lấy khóa với mã `{CODE}`; nhãn `{PREFIX}`, `AD-57b` chỉ dùng trong tên log và bằng chứng. Lượt {RUN} (`{PREFIX}`) mở hạng mục bằng phiếu này, năm quyết định thiết kế ở lưu trữ phần B và ba nguồn ở phần C; chưa viết mã. |",
    f"| 2. Background | Module SAA-09 ở `docs/PRODUCT_SPEC_V1.md` dòng {SPEC[1]} liệt kê 9 phần: help center, ticket, SLA, incident, audit, feature flag, cấu hình model, connector, giá nội bộ. AD-06 (đóng ở mức L3 trong lab ngày 13/12/2026; phiếu ở lưu trữ phần E) đã làm sự cố (`incident`), SLA sandbox và audit cho thao tác ghi của nhân viên ({OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_routes']} thao tác, trang `#/support`). "
    f"Kiểm kê bằng lệnh trên cây `{PREV}` (`r87_inventory.py`): {INV['new_routes']} route và {INV['new_tables']} bảng về help center, ticket hay feature flag dưới `app/` và `migrations/`. Năm phần còn lại chia thành phần làm được an toàn trong sandbox (help center, ticket nối sự cố AD-06, feature flag theo tenant) và phần thuộc quyết định/chi tiêu chủ dự án (cấu hình model thật, connector/bí mật ngoài, giá nội bộ, bảng điều khiển Platform Super Admin xuyên tenant). |",
    "| 3. Business objective | Khách và nhân viên tự tra hướng dẫn trong trung tâm trợ giúp của tenant thay vì mở sự cố khẩn cho câu hỏi thường ngày; yêu cầu hỗ trợ hàng ngày đi qua phiếu hỗ trợ (`ticket`) có trao đổi đánh số và ghi chú nội bộ ẩn với khách, và chỉ nâng cấp thành sự cố P1–P3 của AD-06 trong một bước khi thực sự có sự cố; quản trị viên tenant (`admin`/`owner`) bật/tắt cờ tính năng trong sandbox kèm lý do bắt buộc và lịch sử chỉ nhận thêm. Ở sandbox chưa có người dùng thật: đây là bằng chứng tích hợp, chưa phải giá trị đã đo. |",
    f"| 4. Canonical references | `docs/PRODUCT_SPEC_V1.md`: dòng {SPEC[0]} (Platform Super Admin), dòng {SPEC[1]} (9 phần của SAA-09), dòng {SPEC[2]} (`/operator/...`); `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]} (WF-10), {WB[1]} (WF-22), {WB[2]} (SAA-09); `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI} (vận hành phòng marketing/agency) và phần E; `docs/IMPLEMENTATION_STATUS.md` dòng {ST_LINE}; `docs/PR9-TRACEABILITY.md` dòng {TR_LINE}; `docs/PR16-ONBOARDING.md` (cấu trúc tài liệu module); phiếu AD-06 ở lưu trữ phần E; `app/support_desk.py`, `migrations/support_desk/001_incidents.sql`, `tests/test_support_desk.py`. |",
    f"| 5. Current baseline commit | `main` tại `{HEADFULL}` (đầu lượt {LOCK} ngày {DAY}); sàn bộ mặc định đo trên cây `{FCT['floor_code']}` (1171 thu thập, 729 đạt, 442 bỏ qua, 43 subtest), bộ đầy đủ có PostgreSQL đo lần cuối trên cây `{FCT['pg_full']}`. |",
    "| 6. Scope | Phần một (làm trước). (1) Trung tâm trợ giúp (`support_articles`): bài hướng dẫn theo tenant (`slug`, danh mục, tiêu đề, nội dung, `audience` = `staff_only` hoặc `client_visible`, `state` = `draft` / `published` / `archived`, `published_at`, `version`); nhân viên từ `editor` lập/sửa/xuất bản/lưu trữ; `viewer` đọc mọi bài; `client_viewer` chỉ đọc bài `published` có `audience = 'client_visible'` và `published_at IS NOT NULL` (nháp lưu trữ chưa từng xuất bản ẩn hoàn toàn). "
    "(2) Phiếu hỗ trợ (`support_tickets`, `support_ticket_replies`): nhân viên hoặc `client_viewer` (thuộc đúng khách của mình) mở phiếu với `request_key` idempotent; nhân viên `editor`+ phân công người phụ trách (nhân viên nội bộ cùng tenant); trao đổi chỉ nhận thêm đánh số `seq` tăng dần, ghi chú `visibility = 'staff_only'` ẩn hoàn toàn với khách ở cả API và RLS; trạng thái `open` → `in_progress` → `resolved` → `closed` (mở lại `resolved` → `in_progress` trước khi đóng; `closed` cố định); một thao tác nâng cấp `POST /tickets/<id>/escalate` lập sự cố AD-06 với `request_key = 'ticket:' + ticket_id` (lặp lại trả cùng sự cố). "
    "Phần hai (sau phần một): cờ tính năng theo tenant (`support_feature_flags`, `support_feature_flag_events`) trong sandbox — chỉ `admin`/`owner` lập/bật/tắt kèm `reason` bắt buộc và khóa lạc quan `expected_version`; `viewer`/`editor` chỉ đọc; `client_viewer` nhận 404; lịch sử chỉ nhận thêm. Mỗi phần có phép thử SQLite/PostgreSQL lab, kiểm kê mã định danh, đột biến nhánh `except`, giao diện 1440/820/390 px sáng/tối bằng bàn phím và tài liệu theo `docs/PR16-ONBOARDING.md`. |",
    "| 7. Non-scope | Cấu hình model thật / đổi trọng số / khóa API nhà cung cấp (chờ XD-02); kết nối connector ngoài / bí mật OAuth / ghi ra hệ thống ngoài; bảng giá nội bộ và biên lợi nhuận thương mại; bảng điều khiển Platform Super Admin xuyên tenant (`/operator/*`); gửi email hay cảnh báo quá hạn ra ngoài; tệp đính kèm nhị phân; tìm kiếm toàn văn ngoài lọc danh mục/từ khóa cơ bản. Không gọi mô hình; không đổi số lược đồ 27; không đụng nguồn đóng băng ở mục 6. |",
    "| 8. Functional requirements | Tiền tố tuyến phần một: `/api/tenants/<tenant_id>/support`. Bài trợ giúp: `slug` duy nhất trong tenant (dài tối đa 80, ký tự thường/số/gạch ngang), tiêu đề tối đa 160, nội dung tối đa 8000, danh mục tối đa 40; sửa bài theo `expected_version` (lệch trả 409). Phiếu hỗ trợ: tiêu đề tối đa 160, mô tả tối đa 4000, mức ưu tiên (`low`, `normal`, `high`), khóa `request_key` idempotent (cùng khóa khác thân trả 409); phản hồi đánh số `seq` từ 1; khách chỉ gửi phản hồi `visibility = 'public'`, không gửi `staff_only` (403/422) và không đọc `staff_only`; nâng cấp sang sự cố AD-06 chỉ dành cho nhân viên `editor`+ trên phiếu chưa đóng, ghi `escalated_incident_id`. Mọi thao tác ghi nhân viên để lại đúng 1 sự kiện audit; thao tác của khách để lại 0. Người của tenant khác và khách khác nhận 404, không ghi gì. Phần hai chốt chi tiết tuyến cờ tính năng trước khi viết mã phần hai. |",
    "| 9. Technical constraints | Dùng tiếp dòng migration độc lập `migrations/support_desk/` (`002_help_tickets.sql` nâng `amc_acl.support_versions` lên `[1, 2]`, rồi phần hai `003_feature_flags.sql` lên `[1, 2, 3]`), cập nhật `migrations/apply.py` và `migrations/support_contract.py`; không sửa tệp đã cài `001_incidents.sql` và giữ nguyên 3 bảng của AD-06; lược đồ lõi giữ nguyên 27. Mã đặt ở tệp mới (`app/support_ops.py`, `app/support_ops_models.py`), tái dùng logic tạo sự cố của `app/support_desk.py`. Trước khi viết mã: mở ghi chú phản hồi về bảng mới; đo bề rộng `varchar` bằng script; ghim mọi tuyến `POST` có trường `_id` vào `tests/test_body_identifier_inventory.py` và chạy riêng; ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`; mọi trigger chuyển trạng thái viết `IF wanted = 'nobody' OR (...)`; không đặt `FOR UPDATE` hàng cha trên đường thêm hàng con hay đường ghi của khách; đọc view trả về TRƯỚC `db.commit()` ở mọi nhánh kể cả replay. |",
    "| 10. Acceptance criteria | Phần một: chuỗi nghiệm thu đạt trên SQLite và PostgreSQL lab: nhân viên lập bài trợ giúp `client_visible` nháp (khách không thấy) → xuất bản (khách thấy) → lưu trữ một bài nháp chưa xuất bản (khách không thấy) → khách mở phiếu hỗ trợ → nhân viên ghi chú nội bộ `staff_only` (khách không thấy ở API và SQL thô RLS) → nhân viên trả lời công khai (khách thấy) → nhân viên giải quyết → khách mở lại rồi nhân viên giải quyết và đóng → nâng cấp một phiếu khác thành sự cố AD-06 (idempotent). Phép thử âm: chéo tenant, chéo khách (gửi 2 lần, không ghi gì, có đối chứng), SQL thô RLS/trigger (gồm chuyển trạng thái cấm `wanted = 'nobody'`), audit nhân viên 1 / khách 0, chèn đối thủ từng nhánh `except` + đột biến, dữ liệu toàn dấu cách 422, cổng khởi động `support_versions` mức 2. Giao diện phần một đạt ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím (mở ảnh 390 px từng vai trước commit). Phần hai (cờ tính năng) bổ sung tiêu chí cụ thể khi bắt đầu phần hai. Ruff đạt, bộ mặc định không dưới sàn, tài liệu theo `docs/PR16-ONBOARDING.md`, cập nhật dòng SAA-09. Đóng ở mức tối đa L3 trong lab. |",
    "| 11. Test requirements | `tests/test_support_ops.py` (tên tệp chốt ở lượt viết mã): mỗi hàm dùng fixture `api` có 2 biến thể (SQLite + PostgreSQL lab); đo riêng trên lab với `AMC_TEST_PG=1`; chạy kèm `tests/test_support_desk.py` để kiểm không hồi quy AD-06. Kiểm kê mã định danh chạy riêng; đo bề rộng varchar bằng script; chèn đối thủ + đột biến trên lab cho từng nhánh `except`. Giao diện có `tests/browser_support_ops.py` (import `client` từ `tests/browser_c3_content_gate.py`, không thuộc bộ mặc định, AD-38). Giữ giới hạn review 10: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; con số chi tiết để ở lưu trữ phần D. |",
    "| 12. Security requirements | Cô lập tenant và khách ở cả API và RLS (ENABLE + FORCE ROW LEVEL SECURITY); bài nháp/nội bộ và phản hồi `staff_only` bị lọc ở chính sách đọc RLS của PostgreSQL (không chỉ ở tầng ứng dụng); vai `amc_runtime` không có quyền `DELETE` trên bảng nào và không có `UPDATE` trên bảng phản hồi hay lịch sử cờ; mọi thân yêu cầu bật `extra='forbid'` và `str_strip_whitespace=True`; không lưu bí mật, khóa API hay token trong bất kỳ bảng nào của AD-57; lỗi bảo mật nghiêm trọng phát hiện được ưu tiên sửa ngay. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ khi áp dụng; lưu trữ phần A, B, C, D; khi đóng hạng mục: tài liệu module `docs/SUPPORT-OPERATIONS.md` theo mẫu 5 mục của `docs/PR16-ONBOARDING.md` (ghi rõ mức L3 trong lab, phần chưa làm và câu hỏi chờ chủ dự án), cập nhật dòng SAA-09 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, giữ nguyên các bộ đếm nghiệm thu. |",
    f"| 14. Required evidence | `$W/evidence/{CODE}/`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/tmp/r87_inventory.py`, `$W/tmp/r87.py`, `$W/tmp/r87_check.py`, `$W/tmp/r87_seed.py`, `$W/tmp/r87_spotcheck.py`; số đo, đột biến và ảnh chụp các lượt sau ghi thêm ở cuối trường này. |",
    f"| 15. Stop, rollback, handoff | Dừng khi sắp quá 2 giờ giữ khóa: commit phần xanh, ghi phần dở ở trường này, giữ IN_PROGRESS; hoàn nguyên bằng `git checkout`. Chờ chủ dự án (không chặn phần sandbox): cấu hình model và chọn nhà cung cấp ngoài (XD-02); chính sách kết nối connector ngoài và lưu bí mật OAuth; bảng giá nội bộ và biên lợi nhuận thương mại; phạm vi bảng điều khiển Platform Super Admin xuyên tenant (`/operator/*`) và kênh gửi cảnh báo quá hạn. Bàn giao từ lượt mở {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một (trung tâm trợ giúp + phiếu hỗ trợ nối sự cố AD-06) theo 5 quyết định ở lưu trữ phần B: mở ghi chú phản hồi về bảng mới trước khi viết mã, phép thử cháy trước, migration `002_help_tickets.sql` (nâng `support_versions` lên mức 2, ghi fingerprint trước `auto_lab.py migrate`), API, kiểm kê, bề rộng cột và đột biến. |",
]
assert len(SHEET) == 23 and SHEET[6] == "| Trường | Nội dung |" and SHEET[22].startswith("| 15. Stop, rollback, handoff |")
assert [line[2:line.index(".")].strip() for line in SHEET[8:]] == [str(n) for n in range(1, 16)]
c.add_brief(SHEET + [""])
h = c._line(f"### {CODE} · ")
assert c.rows[h - 1] == "" and c.rows[h + 23] == "" and c.rows[h + 24].startswith("## 9. Milestone hiện tại và tiêu chí")

# --- archive: 5 design decisions (part B), 3 verified sources (part C), journal (part A) -------------------------------------------------
DECISIONS = [
    f"| {DAY} | Chia AD-57 (phần ngoài tín hiệu nghiệm thu của SAA-09) thành hai phần sandbox — Phần một: trung tâm trợ giúp (`support_articles`) và phiếu hỗ trợ (`support_tickets`, `support_ticket_replies`) nối sự cố AD-06; Phần hai: cờ tính năng theo tenant (`support_feature_flags`) — và giữ cấu hình model thật, connector ngoài, giá nội bộ, cảnh báo gửi ra ngoài và bảng điều khiển Platform Super Admin xuyên tenant ở diện chờ chủ dự án | Khớp đúng 9 phần của SAA-09 (`docs/PRODUCT_SPEC_V1.md` dòng {SPEC[1]}) mà không vượt quyền tự cấp (cấu hình model thật gắn XD-02, connector thật cần OAuth/ghi ngoài bị cấm, giá nội bộ là quyết định thương mại); chia hai phần giữ mỗi lượt gọn dưới hai giờ như AD-58 | Gom cả 6 phần vào một đợt duy nhất (quá lớn, trộn phần tự chủ với phần bị chặn); tự dựng giả lập cấu hình model/connector/giá nội bộ không nối runtime thật (làm hình thức) | Đọc «AD-57 xong» không có nghĩa đã có cấu hình model/connector/giá nội bộ thật; tài liệu và phiếu ghi rõ ranh giới này | Vòng tự động (quyết định kỹ thuật trong sandbox; phần bị chặn giữ cho chủ dự án) |",
    f"| {DAY} | Mở rộng tiếp dòng migration `migrations/support_desk/` bằng migration tiến (`002_help_tickets.sql` nâng `amc_acl.support_versions` lên `[1, 2]`, rồi `003_feature_flags.sql` lên `[1, 2, 3]`), không sửa `001_incidents.sql` đã cài và không mở bảng phiên bản thứ bảy | Tái dùng đúng mẫu migration tiến đã kiểm chứng ở AD-58 (`quote_versions` mức 1 đến 4), giữ cổng khởi động gọn trong `migrations/support_contract.py` và giữ nguyên 3 bảng, 7 chính sách dòng của AD-06 và lược đồ lõi 27 | Mở dòng migration thứ bảy riêng cho help center/ticket (tăng bảng phiên bản và cổng khởi động không cần thiết); sửa thẳng `001_incidents.sql` (vi phạm quy tắc bất biến migration đã cài) | Phép thử cổng khởi động của `tests/test_support_desk.py` cần cập nhật danh sách phiên bản `[1, 2]` khi cài v2 | Vòng tự động |",
    f"| {DAY} | Áp dụng ngay từ thiết kế ban đầu ba hàng rào PostgreSQL rút từ AD-58: lọc `published_at IS NOT NULL AND audience = 'client_visible'` trong RLS đọc bài trợ giúp; lọc `visibility = 'public'` cho `client_viewer` trong RLS đọc phản hồi ticket; mọi trigger chuyển trạng thái đều viết `IF wanted = 'nobody' OR (...)` | Ngăn ngay ở tầng cơ sở dữ liệu ba lỗi từng phải vá bằng migration sau ở AD-58 (nháp lưu trữ chưa xuất bản lộ sang khách; ghi chú nội bộ lọt sang khách; chuyển trạng thái cấm lọt ở SQL thô) | Chỉ lọc ở tầng API Python (bỏ sót đường SQL thô dưới RLS); dựa vào `state <> 'draft'` mà không kiểm `published_at` | Cần viết đủ phép thử SQL thô trên PostgreSQL lab chứng minh từng hàng rào từ lượt viết mã đầu tiên | Vòng tự động |",
    f"| {DAY} | Nâng cấp một phiếu hỗ trợ sang sự cố khẩn AD-06 bằng một thao tác nhân viên `POST /tickets/<id>/escalate` tạo sự cố với `request_key = 'ticket:' + ticket_id` và lưu `escalated_incident_id`, không khóa `FOR UPDATE` hàng cha trên đường thêm phản hồi hay đường ghi của khách | Tái dùng trọn quy trình SLA/owner/khôi phục của AD-06 mà không đổi bảng `support_incidents`, gọi lại trả cùng một sự cố (idempotent như `order:<id>` của AD-58), và tránh deadlock khóa ngoại `FOR KEY SHARE` khi đua thêm phản hồi như bài học 136 | Nhân bản logic SLA/owner vào bảng ticket (trùng lặp nghiệp vụ với AD-06); giữ `FOR UPDATE` hàng cha `support_tickets` khi thêm phản hồi con (gây treo đua ghi trên PostgreSQL) | Sự cố sinh từ ticket mang `request_key` có tiền tố `ticket:`; nếu ticket chưa đóng vẫn tiếp tục nhận phản hồi độc lập với tiến độ sự cố | Vòng tự động |",
    f"| {DAY} | Tách biệt rõ vai trò trên cờ tính năng (Phần hai): chỉ `admin`/`owner` lập và bật/tắt cờ kèm `reason` bắt buộc và khóa lạc quan `expected_version`, `viewer`/`editor` chỉ đọc, `client_viewer` nhận 404 ở API và 0 dòng ở RLS | Cờ tính năng là cấu hình vận hành của workspace, không phải dữ liệu chia sẻ với khách hàng; lý do bắt buộc và bảng lịch sử chỉ nhận thêm tạo vết đối soát đầy đủ khi điều tra sự cố | Cho `editor` bật/tắt cờ tính năng; cho khách đọc danh sách cờ của agency | Chưa có phân vai Platform Super Admin xuyên tenant trong sandbox: cờ hiện áp ở phạm vi từng tenant, phần xuyên tenant chờ chủ dự án | Vòng tự động |",
]
for row in reversed(DECISIONS):
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.decision(row)

SOURCES = [
    f"| {DAY} | Chín phần của SAA-09, vai Platform Super Admin và workflow hỗ trợ/sự cố | `docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]}, {SPEC[1]}, {SPEC[2]}; `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]}, {WB[1]}, {WB[2]}; `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI} | Văn bản điều lệ trong repo, đọc nguyên văn ở lượt này | SAA-09 gồm 9 phần (help center, ticket, SLA, incident, audit, feature flag, cấu hình model, connector, giá nội bộ); WF-10 và WF-22 cần đường tiếp nhận khiếu nại và chuyển sự cố có owner | Phạm vi trường 6 và ranh giới không làm trường 7 của phiếu AD-57 |",
    f"| {DAY} | Nền tảng module hỗ trợ đã đóng (AD-06) và kiểm kê mã nguồn hiện có | Phiếu AD-06 ở lưu trữ phần E; `app/support_desk.py`, `migrations/support_desk/001_incidents.sql`, `migrations/support_contract.py`; `docs/IMPLEMENTATION_STATUS.md` dòng {ST_LINE}; `docs/PR9-TRACEABILITY.md` dòng {TR_LINE}; đo bằng `$W/tmp/r87_inventory.py` trên `{PREV}` | Mã và phiếu đã đóng ở mức L3 trong lab + lệnh `git grep` ở lượt này | AD-06 có {OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_routes']} thao tác; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng về help center, ticket hay feature flag | Mở rộng tiếp dòng `migrations/support_desk/` mức 2–3 và nối nâng cấp ticket sang sự cố AD-06 |",
    f"| {DAY} | Bài học vận hành và bảo mật trên PostgreSQL lab từ AD-56 và AD-58 | `docs/AMC-AUTO-DEV-LESSONS.md` bài 134–137 và ghi chú phản hồi về bảng mới SQLite/PostgreSQL | Bằng chứng tự đo trong lab ở các lượt 83–86 | Cần `published_at IS NOT NULL` ở RLS, `wanted = 'nobody'` trong trigger, không giữ `FOR UPDATE` hàng cha khi chèn hàng con, đo bề rộng `varchar` và ghim route POST có `_id` trước khi migrate lab | Đưa thẳng vào trường 9 và trường 12 của phiếu AD-57 trước khi viết mã |",
]
for row in reversed(SOURCES):
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.source(row)

c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {CODE} | Mở hạng mục `{CODE}` (phần ngoài tín hiệu nghiệm thu của SAA-09 trong sandbox) bằng phiếu 15 trường ở mục 8 trước khi viết mã, 5 quyết định thiết kế ở lưu trữ phần B và 3 nguồn ở phần C. "
    f"Kiểm kê bằng lệnh trên cây `{PREV}` (`$W/tmp/r87_inventory.py`): AD-06 đã có {OLD['old_tables']} bảng, {OLD['old_policies']} chính sách dòng, {OLD['old_routes']} thao tác sự cố; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng cho help center, ticket hay feature flag. "
    "Chốt phạm vi hai phần sandbox: Phần một (trung tâm trợ giúp `support_articles` có `audience` và `published_at IS NOT NULL` ở RLS + phiếu hỗ trợ `support_tickets`/`support_ticket_replies` có ghi chú `staff_only` ẩn ở RLS và thao tác nâng cấp idempotent sang sự cố AD-06); Phần hai (cờ tính năng theo tenant `support_feature_flags` chỉ `admin`/`owner` đổi kèm `reason` và lịch sử chỉ nhận thêm); mở rộng tiếp dòng `migrations/support_desk/` (`support_versions` mức 2 rồi 3). "
    "Cấu hình model thật (XD-02), connector/bí mật ngoài, giá nội bộ, cảnh báo gửi ra ngoài và bảng điều khiển Platform Super Admin xuyên tenant giữ ở diện chờ chủ dự án. "
    f"Không viết mã, không đổi tệp dưới `app/`, `migrations/` hay `tests/` nên không chạy lại bộ thử mặc định (sàn giữ nguyên 1171 thu thập / 729 đạt / 442 bỏ qua trên cây `{FCT['floor_code']}`). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười bốn liên tiếp ({GAP} phút sau lượt trước). Sổ do tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống). | commit sổ và lưu trữ của lượt này (không đổi mã) | không chạy bộ thử (không đổi mã); kiểm kê `$W/tmp/r87_inventory.py`, `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: lấy khóa bằng mã `{CODE}` và viết mã phần một (trung tâm trợ giúp + phiếu hỗ trợ) theo phiếu ở mục 8 và 5 quyết định ở phần B |")

# --- the ledger: sections 7, 12, 0 -------------------------------------------------------------------------------------------------------
i = c._line(f"| {CODE} |")
row57 = c.rows[i]
assert row57.endswith("| OPEN |"), row57[-60:]
trust_text(row57)
stem = row57[:-len("| OPEN |")].rstrip()
c.rows[i] = stem + f". Mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã; phần một: trung tâm trợ giúp và phiếu hỗ trợ nối sự cố AD-06; phần hai: cờ tính năng theo tenant; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |"
items_after = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 22, 36, 1, 3), (len(items_after), tally)
c.items(len(items_after), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
c.pipe("| Chờ chủ dự án |",
       f"Thêm từ lượt {AT} ngày {DAY} (AD-57, phần ngoài tín hiệu nghiệm thu của SAA-09): cấu hình model và chọn nhà cung cấp ngoài (XD-02); chính sách kết nối connector ngoài và lưu bí mật OAuth; bảng giá nội bộ và biên lợi nhuận thương mại; phạm vi bảng điều khiển Platform Super Admin xuyên tenant (`/operator/*`) và kênh gửi cảnh báo quá hạn")

c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (mười hai|mười ba|mười bốn) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{CODE}` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã (phần ngoài tín hiệu nghiệm thu của SAA-09 trong sandbox: phần một trung tâm trợ giúp và phiếu hỗ trợ nối sự cố AD-06; phần hai cờ tính năng theo tenant; giữ cấu hình model/connector/giá nội bộ/super-admin ở diện chờ chủ dự án), 5 quyết định thiết kế ở lưu trữ phần B và 3 nguồn ở phần C. "
    f"Kiểm kê trên cây `{PREV}`: AD-06 có {OLD['old_tables']} bảng / {OLD['old_policies']} chính sách / {OLD['old_routes']} thao tác; hiện có {INV['new_routes']} route và {INV['new_tables']} bảng cho phần mới. Không viết mã, không chạy lại bộ thử (sàn giữ nguyên 1171 thu thập, 729 đạt, 442 bỏ qua trên `{FCT['floor_code']}`). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười bốn liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{CODE}` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}: phiếu 15 trường ở mục 8 lập trước khi viết mã (phần một: trung tâm trợ giúp và phiếu hỗ trợ nối sự cố AD-06; phần hai: cờ tính năng theo tenant; chưa viết mã). "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
c.swap(VK, "`AD-57`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của ba module) còn mở;",
       "`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở; `AD-57` đang làm;")
TAILOLD = re.search(r"Việc kế: mở `AD-57` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"`AD-57` (SAA-09 ngoài tín hiệu nghiệm thu trong sandbox: trung tâm trợ giúp, phiếu hỗ trợ nối AD-06, cờ tính năng theo tenant) đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {DAY}, 5 quyết định ở lưu trữ phần B. Việc kế: viết mã phần một của `AD-57` (phép thử cháy trước, migration v2, API), rồi trang/phần hai và đóng ở mức L3 trong lab, rồi AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 86 \(\d\d:\d\d\): trang phần hai `#/contracts`, hành trình Chromium 5/5, vá `quote_step\(\)` v4, tài liệu AGY-03 và đóng AD-58 ở mức L3 trong lab \(`424b4f4`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mở AD-57 bằng phiếu 15 trường ở mục 8 trước khi viết mã (5 quyết định ở phần B, 3 nguồn ở phần C, không viết mã)")

k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` (đang IN_PROGRESS; phiếu 15 trường ở mục 8, 5 quyết định ở lưu trữ phần B) và viết mã phần một của `{CODE}` (trung tâm trợ giúp `support_articles` + phiếu hỗ trợ `support_tickets` / `support_ticket_replies` + nâng cấp idempotent sang sự cố AD-06). Thứ tự: "
    "(1) TRƯỚC khi viết mã: mở ghi chú phản hồi về bảng mới (`feedback/amc-new-table-sqlite-vs-postgres.md`) và về đồng hồ/rollback (`feedback/amc-ordering-clock-and-rollback-expiry.md`); "
    "(2) viết phép thử cháy trước `tests/test_support_ops.py` (chuỗi nghiệm thu, chéo tenant/khách gửi 2 lần có đối chứng, SQL thô RLS gồm `published_at IS NOT NULL`, `visibility = 'staff_only'` và trigger `wanted = 'nobody'`, audit 1/0, chèn đối thủ từng nhánh `except`, chuỗi trống 422, cổng khởi động `support_versions` mức 2); "
    "(3) triển khai `migrations/support_desk/002_help_tickets.sql` (nâng `amc_acl.support_versions` lên `[1, 2]`), cập nhật `migrations/apply.py`, `migrations/support_contract.py` và `tests/test_support_desk.py` (cổng khởi động v2), viết `app/support_ops_models.py` (`GUARDS` SQLite), `app/support_ops.py`, đăng ký trong `app/main.py`, ghim mọi route POST có trường `_id` ở `tests/test_body_identifier_inventory.py`; "
    "(4) đo bề rộng `varchar` bằng script, chạy kiểm kê riêng, chạy SQLite, ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`, chạy PostgreSQL lab (`test_support_ops.py` + `test_support_desk.py`), đột biến từng nhánh `except` trên lab, ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch. "
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Sau `{CODE}`: AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Review 8 lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{CODE}` ở mục 8, `app/support_desk.py`, `migrations/support_desk/001_incidents.sql` và `migrations/support_contract.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (mười hai|mười ba|mười bốn) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (mười hai|mười ba|mười bốn) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST

print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": CODE, "prev": PREV, "head_full": HEADFULL, "lock": LOCKFULL,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "review": N,
             "old_support": OLD, "inventory": INV, "decisions": len(DECISIONS), "sources": len(SOURCES),
             "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
             "lines_read": LINES_READ, "floor_code": FCT["floor_code"]}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-87.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")

"""Run 63, step A: open the sheet of AD-06 (SAA-09 Support/Admin in the sandbox) in section 8 of the ledger, write the criteria of the
four-module stage into section 9 (section 9 asked for them before the first module starts), mark AD-06 IN_PROGRESS and record the part
of the module that no item covers as AD-57. Written and committed before any code changes.
Usage: r63_brief.py <repo> <W> [--write]"""
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

WRITE = "--write" in sys.argv[3:]
c = Closing(repo, W, not WRITE, "r63b")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])
H = c.head()
assert H["head"] == "7cbfb24" and H["backup"] == H["head"], H


def hits(paths, pattern):
    return sum(1 for path in paths if re.search(pattern, path.read_text(encoding="utf-8", errors="replace"), re.I))


code = sorted((repo / "app").rglob("*.py"))
sql = sorted((repo / "migrations").rglob("*.sql"))
F = c.fact(code_files=len(code), incident_code=hits(code, r"incident|help_center|feature_flag|\bsla\b"), incident_records=hits(sql, "incident_records"),
           tables=3, operations=8, sla=(30, 240, 240, 1440, 1440, 4320), severities=(1, 2, 3), version=1, schema=27, status_conflict=409, not_found=404,
           widths=(1440, 820, 390), modules=49, roles=37, workflows=24, sla_parts=9, audit=1, zero=0)
assert F["incident_code"] == F["incident_records"] == F["zero"], F
assert not any(line.startswith("### AD-06 ·") for line in c.rows), "a sheet of AD-06 already exists"
assert not any(line.startswith("| AD-57 |") for line in c.rows), "AD-57 already exists"
assert not any(line.startswith("**Tiêu chí của giai đoạn") for line in c.rows), "the stage criteria already exist"

SHEET = [
    "### AD-06 · SAA-09 Support/Admin trong sandbox: sự cố có owner, SLA và điều kiện khôi phục đã xác nhận",
    "",
    f"Phiếu mở lúc {AT} ngày {DAY['day']}, trước khi viết mã. Khóa lượt lấy với mã `AD-06`.",
    "",
    "Ưu tiên bậc 4, giai đoạn bốn module trong sandbox (sau M3). Phụ thuộc: không; dùng thành viên với vai nội bộ và vai khách, khách, brand và sự kiện audit có sẵn. Rủi ro: cấp quyền ở ứng dụng và ở chính sách dòng lệch nhau; giữ khóa quá hai giờ khi vừa viết migration vừa viết giao diện.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-06. Mỗi lượt của hạng mục lấy khóa với mã `AD-06`; nhãn `AD-06a`, `AD-06b` chỉ dùng trong tên log và bằng chứng. |",
    f"| 2. Background | Module SAA-09 ở `docs/AMC-WORK-BREAKDOWN.md` còn «Đặc tả» với tín hiệu nghiệm thu «Báo sự cố → owner → SLA → xác nhận điều kiện khôi phục»; `docs/PRODUCT_SPEC_V1.md` liệt kê {F['sla_parts']} phần của module (help center, ticket, SLA, incident, audit, feature flag, cấu hình model, connector, giá nội bộ). "
    f"Kiểm kê lúc mở phiếu, đếm bằng script trên {F['code_files']} tệp mã dưới `app/`: không tệp nào nói về sự cố, ticket, help center, feature flag hay SLA ({F['incident_code']} tệp); thực thể `incident_records` của đặc tả không có trong tệp migration nào ({F['incident_records']} tệp). "
    "Đã có để dùng lại: thành viên với vai nội bộ và vai khách, khách và brand, sự kiện audit (`audit_events`), khóa chống gửi trùng ở các module khác. WF-10 chuyển khiếu nại tới người có trách nhiệm; WF-22 cần sự cố có owner. |",
    "| 3. Business objective | Người gặp sự cố (nhân viên agency, chủ doanh nghiệp, người liên hệ của khách) báo một lần và biết ai chịu trách nhiệm, hạn nào; người chịu trách nhiệm thấy việc và ghi đã tiếp nhận; chủ tenant thấy sự cố nào còn trong hạn, cái nào đã vỡ hạn, và chỉ đóng được khi điều kiện khôi phục đã được người gặp sự cố xác nhận. Quy trình WF-22 có chỗ ghi owner và kết luận. |",
    "| 4. Canonical references | `docs/AMC-WORK-BREAKDOWN.md` (dòng SAA-09, WF-10, WF-22 và đoạn bốn module ở giai đoạn này); `docs/PRODUCT_SPEC_V1.md` (dòng SAA-09, vai Platform Super Admin, `/operator/incidents` và `/operator/support`, thực thể `incident_records`); Master Instructions phần E (dấu vết audit, cô lập tenant và khách) và phần F (dòng vận hành phòng marketing và agency có SLA); mục 3, mục 4 và mục 5 của sổ; `migrations/002_client_isolation.sql` và `migrations/business_workspace/001_workspace.sql` (dòng migration riêng của một module). |",
    f"| 5. Current baseline commit | `main` tại `{H['head']}` (đầu lượt); sàn bộ mặc định đo trên cây `41a79b9`, bộ đầy đủ có PostgreSQL đo trên cây `d70af2d`. |",
    f"| 6. Scope | (1) Dữ liệu: {F['tables']} bảng (`support_incidents`, `support_recovery_conditions`, `support_incident_events`) trong một dòng migration riêng của module (`migrations/support_desk/`), có RLS trên PostgreSQL và trigger giữ luật ở cả hai nhánh cơ sở dữ liệu. "
    f"(2) API dưới `/api/tenants/<tenant_id>/support/incidents`, {F['operations']} thao tác: báo sự cố (gửi lại cùng một khóa không sinh sự cố thứ hai); đọc danh sách và đọc một sự cố; gọi tên owner (chỉ admin hoặc chủ tenant; owner phải là nhân viên nội bộ của cùng tenant); tiếp nhận (chỉ owner); nêu điều kiện khôi phục; xác nhận điều kiện (người báo sự cố hoặc admin, chủ tenant; mỗi điều kiện xác nhận một lần); đóng sự cố (chỉ owner, sau khi tiếp nhận và khi mọi điều kiện đã được xác nhận). "
    "Thời hạn SLA tính từ mức độ lúc báo và lưu vào sự cố; trạng thái SLA tính lúc đọc. (3) Phép thử: chuỗi nghiệm thu, cô lập tenant và khách ở API và ở SQL thô, luật ở cấp SQL. (4) Sự kiện audit cho thao tác của nhân viên. (5) Tài liệu của module. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | Help center, feature flag, cấu hình model, connector và giá nội bộ của SAA-09: ghi ở hạng mục riêng (AD-57) vì cần phạm vi thương mại và vận hành. Không gửi thông báo hay thư (ghi ra ngoài vẫn bị từ chối cứng). Không mở lại sự cố đã đóng: báo sự cố mới. Không có ghi chú nội bộ ẩn người khách (mọi ghi chú của một sự cố hiện cho người xem được sự cố đó). Không đổi số lược đồ, không gọi mô hình, không đụng nguồn đóng băng ở mục 6. Mức SLA ở sandbox là giả định kỹ thuật, chưa là cam kết với khách. |",
    f"| 8. Functional requirements | Mức độ và thời hạn sandbox (giả định, quyết định ghi ở lưu trữ phần B): mức p{F['severities'][0]}: tiếp nhận trong {F['sla'][0]} phút, khôi phục trong {F['sla'][1]} phút; mức p{F['severities'][1]}: {F['sla'][2]} phút và {F['sla'][3]} phút; mức p{F['severities'][2]}: {F['sla'][4]} phút và {F['sla'][5]} phút; tính theo giờ đồng hồ, không theo giờ hành chính. "
    "Nhân viên nội bộ của tenant thấy mọi sự cố của tenant; người liên hệ của khách chỉ thấy và chỉ báo được sự cố của khách mình. Trạng thái: mở → đã tiếp nhận → đã khôi phục; đã khôi phục là chấm dứt, không sửa lại. "
    f"Lịch sử của một sự cố có số thứ tự tăng dần nên không phụ thuộc độ mịn của đồng hồ (AD-54). Gửi lại báo sự cố với cùng khóa và cùng nội dung trả lại chính sự cố đó; cùng khóa mà khác nội dung thì nhận {F['status_conflict']}. |",
    f"| 9. Technical constraints | Dòng migration riêng có bảng phiên bản `amc_acl.support_versions` (hiện {F['version']} mức), cài bởi `migrations/apply.py` và kiểm ở cổng khởi động; số lược đồ {F['schema']} giữ nguyên. Nhánh SQLite nhận các trigger tương ứng lúc dựng bảng. "
    "Đổi tệp dưới `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` và ghi fingerprint. Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE. Chạy nhánh PostgreSQL lab của tệp phép thử mới; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn. |",
    f"| 10. Acceptance criteria | Một phép thử đi hết tín hiệu nghiệm thu đạt trên SQLite và PostgreSQL lab: báo sự cố → có owner → thời hạn SLA hiện đúng → điều kiện khôi phục được xác nhận → sự cố mới đóng được. "
    f"Phép thử âm: người của tenant khác và người liên hệ của khách khác trong cùng tenant không đọc, báo, gọi tên owner, tiếp nhận, xác nhận hay đóng được sự cố ngoài scope của mình, ở API (gửi hai lần, không ghi gì, có đối chứng) và ở SQL thô trên PostgreSQL. "
    f"Ruff đạt; bộ mặc định không dưới sàn; fingerprint mới được ghi. Giao diện cho đúng người nhận đạt ở ba độ rộng ({F['widths'][0]} px, {F['widths'][1]} px, {F['widths'][2]} px), sáng và tối, đi hết bằng bàn phím. Tài liệu ghi mức L đã đạt và phần chưa làm. Đóng khi đủ các tiêu chí trên; mức tối đa L3 trong lab. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    f"| 11. Test requirements | `tests/test_support_desk.py`: phép thử dùng fixture `api` có hai nhánh, nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, nên số bỏ qua của bộ mặc định tăng thêm một cho mỗi hàm phép thử dùng fixture này (đây là lý do của lần tăng); đo riêng trên lab. Phép thử thuần cho cách tính trạng thái SLA với đồng hồ đặt được, không cần cơ sở dữ liệu. Ruff trên bốn thư mục. |",
    f"| 12. Security requirements | Cô lập tenant và khách ở cả ứng dụng và chính sách dòng; người của tenant khác nhận {F['not_found']} như một mã không tồn tại; người liên hệ của khách không được là owner; sự kiện audit chỉ ghi cho thao tác của nhân viên, vì chính sách của `audit_events` chỉ nhận từ vai nhân viên; không trường nào của sự cố nhận bí mật; không ghi bí mật vào log. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 9 (tiêu chí giai đoạn bốn module), mục 11 và mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định về dòng migration riêng và về mức SLA sandbox), phần D (số đo và fingerprint); khi đóng: dòng SAA-09 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`. |",
    "| 14. Required evidence | `$W/evidence/AD-06/`; `$W/logs/AD-06a-*` (không kể tệp chứa token); script `$W/tmp/r63_brief.py` (phiếu và tiêu chí) và `$W/tmp/r63.py` (ghi sổ). |",
    "| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá hai giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Quyết định chờ chủ dự án, không chặn phần sandbox: mức SLA cam kết với khách theo gói; ai được xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên. Bàn giao cho AD-07 sau khi AD-06 đóng. |",
    "",
]
assert all(not line.startswith("|") or line.endswith("|") for line in SHEET)
CRITERIA = [
    f"**Tiêu chí của giai đoạn bốn module trong sandbox (ghi lúc {AT} ngày {DAY['day']}, trước khi bắt đầu AD-06; không đổi tiêu chí đã có ở trên).** Giai đoạn gồm `AD-06` (SAA-09), `AD-07` (AGY-03), `AD-08` (SAA-05) và `AD-09` (MKT-14); đạt khi: "
    "(1) mỗi module có một phép thử đi hết tín hiệu nghiệm thu của nó ở `docs/AMC-WORK-BREAKDOWN.md`, đạt trên SQLite và trên PostgreSQL lab; "
    "(2) mỗi bảng mới có RLS trên PostgreSQL và có phép thử âm dùng bản ghi thật ở scope khác: người của tenant khác và người liên hệ của khách khác trong cùng tenant không đọc, ghi hay quyết định được (gửi hai lần, không ghi gì; đối chứng là cùng thân của người có quyền thì được chấp nhận); "
    "(3) mỗi thao tác ghi của nhân viên có sự kiện audit; "
    f"(4) có giao diện cho đúng người nhận, kiểm ở {F['widths'][0]} px, {F['widths'][1]} px và {F['widths'][2]} px, sáng và tối, đi hết bằng bàn phím; "
    "(5) `ruff` đạt, bộ mặc định không dưới sàn, fingerprint runtime được ghi sau mỗi lần đổi `app/` hay `migrations/`; "
    "(6) tài liệu của module ghi mức L đã đạt, phần chưa làm và quyết định còn chờ chủ dự án. Mức tối đa: L3 trong lab. "
    "Phần của module không nằm ở tín hiệu nghiệm thu (ví dụ help center và feature flag của SAA-09) không tính vào tiêu chí này; thiếu thì lập hạng mục riêng. Khi đóng giai đoạn: báo cáo ở lưu trữ phần A nêu module nào còn thiếu và vì sao; sau đó AD-19.",
    "",
]
c.before("**Khi đóng một milestone, hoặc khi còn dưới năm hạng mục OPEN.**", CRITERIA)
c.add_brief(SHEET)
c.swap("| AD-06 |", "| OPEN", "| IN_PROGRESS")
c.after("| AD-56 |", ["| AD-57 | 3 · SAA-09, phần ngoài tín hiệu nghiệm thu: help center, feature flag, cấu hình model, connector, giá nội bộ (sandbox) | Mỗi phần có phiếu và phép thử riêng khi bắt đầu; phạm vi thương mại và vận hành do chủ dự án quyết. Mở ở lượt 63 khi lập phiếu AD-06: tín hiệu nghiệm thu của SAA-09 ở danh mục công việc chỉ gom chuỗi sự cố, mà đặc tả V1 liệt kê chín phần | OPEN |"])
c.fact(run=63, rank=4, migration_files=("002", "001"))


def statuses():
    """Status counts of the item table in section 7, read from the last cell of each row."""
    found = {}
    for row in c.rows[c._line("| Mã | Giai đoạn · việc |") + 2:]:
        if not row.startswith("| AD-"):
            return found
        state = row.rstrip().rstrip("|").rsplit("|", 1)[1].strip()
        found[state] = found.get(state, 0) + 1
    return found


S = c.fact(states=statuses())
assert (S["states"]["DONE"], S["states"]["OPEN"], S["states"]["IN_PROGRESS"], S["states"]["BLOCKED-OWNER"]) == (15, 39, 1, 3), S  # AD-06 leaves OPEN and AD-57 joins it, so OPEN stays at 39
total = sum(S["states"].values())
assert total == 58, total
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {total} hạng mục (AD-00 đến AD-57): DONE {S['states']['DONE']}, OPEN {S['states']['OPEN']}, IN_PROGRESS {S['states']['IN_PROGRESS']}, BLOCKED {S['states']['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.items(total, S["states"]["DONE"])
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-06` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY['day']}: module SAA-09 Support/Admin trong sandbox; phiếu ở mục 8 đã mở, tiêu chí của giai đoạn bốn module ở mục 9 đã ghi trước khi bắt đầu; phần việc của lượt này ghi ở trường 10 và trường 15 của phiếu khi lượt kết thúc. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
start = c._line("### AD-06 ·")
assert c.rows[start - 1] == "" and c.rows[start + len(SHEET) - 1] == "" and c.rows[start + len(SHEET)].startswith("## 9."), (c.rows[start - 1][:30], c.rows[start + len(SHEET)][:30])
print(c.write())

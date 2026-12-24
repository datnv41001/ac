"""Run 66, first write: AD-07 (AGY-03 Commercial in the sandbox) is opened. The 15-field sheet goes into ledger section 8 and
the item row becomes IN_PROGRESS BEFORE any code is written; this commit holds the ledger alone. The eighth eight-run
review is written by the closing script of the same run. Numbers come from the inventory of the repository, from Git, from
the ledger rows and from the design constants, which the closing script checks against the code.
Usage: r66_brief.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

DRY = "--dry" in sys.argv[3:]
c = Closing(repo, W, DRY, "r66b")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])
HEAD = c.fact(head=subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip())
# --- the inventory, counted here: files that already speak of a statement of work or of a change order ------------------------------------------------
SOW = re.compile(r"\bSOW\b|statement_of_work|statement of work", re.I)
CHANGE = re.compile(r"change[-_ ]order", re.I)
signoff = re.compile(r"sign[-_ ]?off", re.I)
groups = {folder: [p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")] for folder in ("app", "migrations", "tests", "catalog")}
texts = {p: p.read_text(encoding="utf-8", errors="replace") for group in groups.values() for p in group}
code_texts = [texts[p] for folder in ("app", "migrations", "tests") for p in groups[folder]]
I = c.fact(code_files={folder: len(group) for folder, group in groups.items() if folder != "catalog"}, catalog_sow_files=sum(bool(SOW.search(texts[p])) for p in groups["catalog"]),
           sow_files=sum(bool(SOW.search(t)) for t in code_texts),
           change_order_files=sum(bool(CHANGE.search(t)) for t in code_texts), signoff_files={folder: sum(bool(signoff.search(texts[p])) for p in group) for folder, group in groups.items()},
           digest_functions=len(re.findall(r"^def \w*digest\w*\(", (repo / "app" / "support_desk.py").read_text(encoding="utf-8"), re.M)),
           staff_roles=["viewer", "editor", "admin", "owner"], client_role="client_viewer")
assert (I["sow_files"], I["change_order_files"], I["catalog_sow_files"]) == (0, 0, 1) and I["signoff_files"]["app"] > 0, I
rows = c.rows
floor = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Sàn test |")))
pg = re.search(r"chạy ở lượt \d\d:\d\d đến \d\d:\d\d ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Bộ đầy đủ có PostgreSQL |")))
c.fact(floor_at=floor.group(1), floor_day=floor.group(2), floor_code=floor.group(3), pg_day=pg.group(1), pg_code=pg.group(2))
# --- the design of the sandbox module, as constants the closing script will check against the code -------------------------------------
D = c.fact(design={"tables": 3, "operations": 5, "version": 1, "schema": 27, "parts": 9, "refused": [404, 409, 42501], "widths": [1440, 820, 390], "bits": 256, "revisions": [1, 2, 3], "hours": 2},
           codes=["WF-01", "WF-21", "AIO-07", "L3"], fields=15, run=66, module="AGY-03", spec="V1", pattern_migration="001_incidents.sql")
assert (D["design"]["tables"], D["design"]["operations"], D["design"]["schema"]) == (3, 5, 27), D
ITEM_OLD = "| Đổi giá/phạm vi SOW buộc signoff đúng revision | OPEN |"
c.swap("| AD-07 |", ITEM_OLD, f"| Đổi giá/phạm vi SOW buộc signoff đúng revision; mở ở lượt {AT} ngày {DAY['day']} (phiếu ở mục 8, khóa lượt lấy bằng mã `AD-07`) | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in items:
    tally[r.rstrip().split("|")[-2].strip()] = tally.get(r.rstrip().split("|")[-2].strip(), 0) + 1
assert (len(items), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (58, 16, 38, 1, 3), tally
c.items(len(items), tally["DONE"])
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {tally['DONE']}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-07` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY['day']}: phiếu lập ở mục 8 trước khi viết mã; phần dữ liệu và API của AGY-03 (SOW có các bản đánh số, ký đúng bản hiện tại) theo tín hiệu nghiệm thu «Thay đổi giá hoặc phạm vi SOW. "
          f"Yêu cầu signoff đúng revision.»; giao diện và phần đóng ở lượt sau. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
INTRO1 = f"Phiếu mở lúc {AT} ngày {DAY['day']}, trước khi viết mã. Khóa lượt lấy với mã `AD-07`."
INTRO2 = (f"Ưu tiên bậc 4, giai đoạn bốn module trong sandbox (sau M3). Phụ thuộc: không; dùng thành viên với vai nội bộ và vai khách, khách, sự kiện audit và các hàm của chính sách dòng (`member_role`, `client_scope`) có sẵn. "
          "Rủi ro: chữ ký sai bản vì người ký nhìn bản cũ; quyền ở ứng dụng và ở chính sách dòng lệch nhau; giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử.")
SHEET = [
    "### AD-07 · AGY-03 Commercial trong sandbox: SOW có các bản đánh số, ký đúng bản hiện tại",
    "",
    INTRO1,
    "",
    INTRO2,
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | AD-07. Mỗi lượt của hạng mục lấy khóa với mã `AD-07`; nhãn `AD-07a`, `AD-07b` chỉ dùng trong tên log và bằng chứng. |",
    f"| 2. Background | Module AGY-03 ở `docs/AMC-WORK-BREAKDOWN.md` còn «Đặc tả» với tín hiệu nghiệm thu «Thay đổi giá hoặc phạm vi SOW. Yêu cầu signoff đúng revision.»; `docs/PRODUCT_SPEC_V1.md` liệt kê {D['design']['parts']} phần của module (proposal, service catalog, báo giá, SOW, order, hợp đồng, phụ lục, điều chỉnh phạm vi, client signoff). "
    f"WF-01 có bước «commercial signoff» và tình huống «sửa giá sau signoff»; WF-21 có bước «change approval»; vai `ai-commercial-proposal-specialist` «Soạn SOW và điều kiện → người có thẩm quyền ký». "
    f"Kiểm kê lúc mở phiếu, đếm bằng script trên {I['code_files']['app']} tệp dưới `app/`, {I['code_files']['migrations']} tệp dưới `migrations/` và {I['code_files']['tests']} tệp dưới `tests/`: không tệp nào nói về SOW ({I['sow_files']} tệp) hay change order ({I['change_order_files']} tệp); đã có chữ «sign-off» ở {I['signoff_files']['app']} tệp dưới `app/` nhưng của Studio và của vận hành chiến dịch, không phải của SOW. "
    "Đã có để dùng lại: thành viên với vai nội bộ và vai khách, khách, sự kiện audit (`audit_events`), chính sách dòng với `member_role` và `client_scope`, khóa chống gửi trùng và cách ghi lịch sử đánh số của module hỗ trợ. |",
    "| 3. Business objective | Agency soạn một bản phạm vi công việc (SOW) có giá cho một khách; người liên hệ của khách ký đúng bản họ nhìn thấy; khi agency đổi giá hoặc phạm vi, chữ ký cũ không còn hiệu lực và khách phải ký lại bản mới; hai bên đều thấy bản nào đang có hiệu lực và bản nào đã bị thay. WF-01 có bước ký thương mại; WF-21 có bước duyệt thay đổi. |",
    f"| 4. Canonical references | `docs/AMC-WORK-BREAKDOWN.md` (dòng AGY-03, WF-01, WF-21, vai commercial); `docs/PRODUCT_SPEC_V1.md` (dòng AGY-03, vai Agency Owner, WF-01, WF-21, AIO-07); Master Instructions phần E (cô lập tenant và khách, dấu vết audit) và thước đo «một đầu ra đúng revision mà người thực sự sử dụng và người có thẩm quyền tiếp nhận»; mục 3, mục 4 và mục 5 của sổ; "
    "`migrations/support_desk/001_incidents.sql` và `app/support_desk.py` (mẫu một module của giai đoạn này). |",
    f"| 5. Current baseline commit | `main` tại `{HEAD['head']}` (đầu lượt); sàn bộ mặc định đo trên cây `{floor.group(3)}`, bộ đầy đủ có PostgreSQL đo trên cây `{pg.group(2)}`. |",
    f"| 6. Scope | (1) Dữ liệu: {D['design']['tables']} bảng (`sow_documents`, `sow_revisions`, `sow_signoffs`) trong một dòng migration riêng của module (`migrations/commercial/`), có RLS trên PostgreSQL; hai bảng lịch sử chỉ nhận thêm, luật lặp lại ở SQLite bằng trigger. "
    f"(2) API dưới `/api/tenants/<tenant_id>/commercial/sows`, {D['design']['operations']} thao tác: lập SOW (kèm bản đầu tiên); đọc danh sách; đọc một SOW; đổi giá hoặc phạm vi (tạo bản mới); ký (nêu số bản và digest). "
    "(3) Phép thử: chuỗi nghiệm thu, cô lập tenant và khách ở API và ở SQL thô, sự kiện audit, cổng khởi động. (4) Giao diện cho đúng người nhận (lượt sau). (5) Tài liệu của module. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | Proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn, thuế, số tiền bằng chữ, chữ ký số, mẫu văn bản, lưu trữ hồ sơ pháp lý, ký hai phía, nhiều người ký cho một khách, phê duyệt đơn giá nội bộ: cần phạm vi thương mại và pháp lý nên thuộc hạng mục riêng (ghi ở trường 15). Không gửi thư hay thông báo. Không sửa hay xóa một bản đã lập: sửa là lập bản mới. Mức sandbox: chữ ký là một bản ghi của người liên hệ của khách, không phải chữ ký thật. Không đổi số lược đồ, không gọi mô hình, không đụng nguồn đóng băng ở mục 6. |",
    f"| 8. Functional requirements | Một SOW thuộc đúng một khách của tenant; chỉ nhân viên (từ vai editor) lập và đổi; người liên hệ của khách chỉ đọc SOW của khách mình. Các bản của một SOW đánh số tăng dần từ {D['design']['revisions'][0]}; bản mới phải khác bản hiện tại về giá hoặc phạm vi và nêu lý do; đổi dựa trên số bản đã đọc (`base_revision`), lệch thì trả {D['design']['refused'][1]}. "
    f"Digest của một bản là SHA-{D['design']['bits']} của (số bản, khách, tiêu đề, giá, tiền tệ, phạm vi). Người liên hệ của khách đó ký bằng cách nêu số bản và digest; chỉ ký được bản hiện tại, lệch số bản hoặc digest thì trả {D['design']['refused'][1]}; một bản được một người ký một lần, gửi lại thì trả lại cùng bản ghi. "
    "Hiệu lực tính lúc đọc: SOW có hiệu lực khi bản hiện tại có chữ ký; đổi giá hoặc phạm vi làm chữ ký của các bản trước sang trạng thái «bị thay». Người của tenant khác và người liên hệ của khách khác không đọc, lập, đổi hay ký được (như một mã không tồn tại, không ghi gì). Giờ theo đồng hồ của máy chủ. |",
    f"| 9. Technical constraints | Dòng migration riêng có bảng phiên bản `amc_acl.commercial_versions` (hiện {D['design']['version']} mức), cài bởi `migrations/apply.py` và kiểm ở cổng khởi động (`migrations/commercial_contract.py`); số lược đồ {D['design']['schema']} giữ nguyên. Nhánh SQLite nhận các trigger tương ứng lúc dựng bảng. Đổi tệp dưới `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` và ghi fingerprint. Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE. Chạy nhánh PostgreSQL lab của tệp phép thử mới; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn. |",
    f"| 10. Acceptance criteria | Một phép thử đi hết tín hiệu nghiệm thu, đạt trên SQLite và PostgreSQL lab: lập SOW bản {D['design']['revisions'][0]} → người liên hệ của khách ký bản đó → SOW có hiệu lực → agency đổi giá (bản {D['design']['revisions'][1]}) → chữ ký bản đầu hết hiệu lực → ký với số bản cũ hoặc digest sai bị từ chối ({D['design']['refused'][1]}) → ký bản {D['design']['revisions'][1]} → có hiệu lực → đổi phạm vi (bản {D['design']['revisions'][2]}) → lại hết hiệu lực. "
    f"Phép thử âm: người của tenant khác và người liên hệ của khách khác trong cùng tenant không đọc, lập, đổi, ký được SOW ngoài scope của mình, ở API (gửi hai lần, không ghi gì, có đối chứng) và ở SQL thô trên PostgreSQL. Mỗi thao tác ghi của nhân viên có một sự kiện audit (có phép thử). Giao diện cho đúng người nhận đạt ở {D['design']['widths'][0]} px, {D['design']['widths'][1]} px và {D['design']['widths'][2]} px, sáng và tối, đi hết bằng bàn phím (lượt sau). Ruff đạt; bộ mặc định không dưới sàn; fingerprint mới được ghi. Tài liệu ghi mức L đã đạt và phần chưa làm. Đóng khi đủ các tiêu chí trên; mức tối đa L3 trong lab. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 11. Test requirements | `tests/test_commercial.py`: phép thử dùng fixture `api` có hai nhánh, nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, nên số bỏ qua của bộ mặc định tăng thêm một cho mỗi hàm phép thử dùng fixture này; đo riêng trên lab. Ruff trên bốn thư mục. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    f"| 12. Security requirements | Cô lập tenant và khách ở cả ứng dụng và chính sách dòng; người của tenant khác nhận {D['design']['refused'][0]} như một mã không tồn tại; chỉ người liên hệ của khách của SOW ký; chính sách dòng của bảng chữ ký tự kiểm số bản và digest khớp bản hiện tại; bảng lịch sử chỉ nhận thêm (trigger); chính sách chèn của bảng chữ ký chỉ nhận từ vai khách; sự kiện audit chỉ ghi cho thao tác của nhân viên; không trường nào của SOW nhận bí mật; không ghi bí mật vào log. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định về người ký và về digest), phần D (số đo và fingerprint); khi đóng: dòng AGY-03 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`. |",
    "| 14. Required evidence | `$W/evidence/AD-07/`; `$W/logs/AD-07a-*` (không kể tệp chứa token); script `$W/tmp/r66_brief.py` (phiếu) và `$W/tmp/r66.py` (ghi sổ). |",
    f"| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá {D['design']['hours']} giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Quyết định chờ chủ dự án, không chặn phần sandbox: ai là người có thẩm quyền ký phía agency; một SOW cần những trường nào để thành văn bản có giá trị pháp lý; thuế và tiền tệ tính thế nào. Việc ngoài tín hiệu nghiệm thu của module (nine phần ở trường 2) lập hạng mục riêng khi bắt đầu. Lab cần cài dòng migration này trước khi chạy nhánh PostgreSQL lab. |",
    "",
]
assert len(SHEET) == 24 and sum(line.startswith("| ") and line.endswith(" |") for line in SHEET[8:23]) == 15, len(SHEET)
SHEET[22] = SHEET[22].replace("(nine phần ở trường 2)", f"({D['design']['parts']} phần nêu ở trường 2)")
assert "nine" not in SHEET[22]
c.add_brief(SHEET)
print(c.write())

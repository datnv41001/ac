"""Run 68, first write: AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider) is opened. The 15-field
sheet goes into ledger section 8 and the item row becomes IN_PROGRESS BEFORE any code is written; this commit holds the
ledger alone. The records of the run are written by r68.py. Numbers come from the inventory of the repository (recounted here
and compared with the JSON line of r68_inventory.py), from Git, from the ledger rows and from the design constants, which
r68.py checks against the code.
Usage: r68_brief.py <repo> <W> <inventory counts json> [--dry]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

DRY = "--dry" in sys.argv[4:]
c = Closing(repo, W, DRY, "r68b")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])
HEAD = c.fact(head=subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip())
# --- the inventory, recounted here and compared with the report of r68_inventory.py --------------------------------------------------
groups = {folder: [p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")] for folder in ("app", "migrations", "tests", "catalog")}
subscription = re.compile(r"subscription|subscribe", re.I)
recount = {"files": {folder: len(group) for folder, group in groups.items()}, "subscription": {"app": sum(bool(subscription.search(p.read_text(encoding="utf-8", errors="replace"))) for p in groups["app"])}}
reported = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))["counts"]
assert recount == {"files": reported["files"], "subscription": {"app": reported["subscription"]["app"]}}, (recount, reported)
assert (reported["entitlement"]["app"], reported["period"]["app"], reported["seat"]["app"], reported["subscription"]["migrations"]) == (0, 0, 0, 0), reported
I = c.fact(code_files={folder: reported["files"][folder] for folder in ("app", "migrations", "tests")}, subscription_files=reported["subscription"]["app"], knowledge="022_business_knowledge.sql")
rows = c.rows
floor = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Sàn test |")))
pg = re.search(r"chạy ở lượt \d\d:\d\d đến \d\d:\d\d ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Bộ đầy đủ có PostgreSQL |")))
c.fact(floor_at=floor.group(1), floor_day=floor.group(2), floor_code=floor.group(3), pg_day=pg.group(1), pg_code=pg.group(2))
# --- the design of the sandbox module, as constants the closing script will check against the code -------------------------------------
d = {"tables": 4, "operations": 6, "plans": 3, "version": 1, "schema": 27, "days": 30, "limits": [20, 100, 500], "refused": [404, 409, 422, 42501],
     "hours": 2, "priority": 4, "widths": [1440, 820, 390]}
D = c.fact(design=d, codes=["WF-24", "L3"], fields=15, run=68, module="SAA-05", migration="001_subscription.sql",
           table_names=["billing_plans", "subscriptions", "subscription_periods", "work_grants"], plan_codes=["sandbox-starter", "sandbox-team", "sandbox-scale"], trace="PR9-TRACEABILITY.md")
assert (d["tables"], d["operations"], d["plans"], d["schema"], d["refused"]) == (4, 6, 3, 27, [404, 409, 422, 42501]), d
ITEM_OLD = "| Đổi gói, hủy; đối chiếu entitlement theo kỳ trước khi cấp việc | OPEN |"
c.swap("| AD-08 |", ITEM_OLD, f"| Đổi gói, hủy; đối chiếu entitlement theo kỳ trước khi cấp việc; mở ở lượt {AT} ngày {DAY['day']} (phiếu ở mục 8, khóa lượt lấy bằng mã `AD-08`) | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in items:
    tally[r.rstrip().split("|")[-2].strip()] = tally.get(r.rstrip().split("|")[-2].strip(), 0) + 1
assert (len(items), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (58, 17, 37, 1, 3), tally
c.items(len(items), tally["DONE"])
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {tally['DONE']}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-08` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY['day']}: phiếu lập ở mục 8 trước khi viết mã; phần dữ liệu và API của SAA-05 (thuê bao theo kỳ, đổi gói, hủy, cổng cấp việc có đối chiếu theo kỳ) theo tín hiệu nghiệm thu "
          "«Đổi gói và hủy. Đối chiếu entitlement theo kỳ trước khi cấp việc.»; giao diện và phần đóng ở lượt sau. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
INTRO1 = f"Phiếu mở lúc {AT} ngày {DAY['day']}, trước khi viết mã. Khóa lượt lấy với mã `AD-08`."
INTRO2 = (f"Ưu tiên bậc {d['priority']}, giai đoạn bốn module trong sandbox (sau M3). Phụ thuộc: không; dùng thành viên với vai nội bộ, sự kiện audit và các hàm của chính sách dòng (`member_role`) có sẵn. "
          "Rủi ro: cổng cấp việc bị đọc thành cổng thật của đường điều phối trong khi nó mới là một đơn vị của module; hai yêu cầu cấp việc cùng lúc vượt hạn mức của kỳ; giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử.")
SHEET = [
    "### AD-08 · SAA-05 Subscription & Billing trong sandbox: thuê bao theo kỳ, đổi gói, hủy và cổng cấp việc",
    "",
    INTRO1,
    "",
    INTRO2,
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-08. Mỗi lượt của hạng mục lấy khóa với mã `AD-08`; nhãn `AD-08a`, `AD-08b` chỉ dùng trong tên log và bằng chứng. |",
    f"| 2. Background | Module SAA-05 ở `docs/AMC-WORK-BREAKDOWN.md` còn «Đặc tả» với tín hiệu nghiệm thu «Đổi gói và hủy. Đối chiếu entitlement theo kỳ trước khi cấp việc.»; WF-24 Subscription Lifecycle có điểm khởi phát «billing event», các bước «subscription → entitlement → proration → invoice/refund → renewal/dunning → graceful limit» "
    f"và ghi chú «Hồ sơ gói, thu/hoàn và đối soát. Replay callback không thu hai lần.»; `docs/PRODUCT_SPEC_V1.md` liệt kê phần của module (gói cước, entitlements, chu kỳ, invoice, thanh toán qua PSP hỗ trợ, công nợ, refund, trial/credit) và các bảng SaaS (`subscriptions`, `plans`, `plan_entitlements`, `payments`, `invoices`, `refunds`); "
    f"vai «Platform Super Admin» quản lý thuê bao; mục 10 của sổ: «AD-08 chỉ làm entitlement trong sandbox». Kiểm kê lúc mở phiếu, đếm bằng script trên {I['code_files']['app']} tệp dưới `app/`, {I['code_files']['migrations']} tệp dưới `migrations/` và {I['code_files']['tests']} tệp dưới `tests/`: "
    f"không bảng nào về gói, thuê bao hay entitlement; chữ «entitlement» chỉ có ở một chú thích của `migrations/{I['knowledge']}` (về người nhận, không phải về gói) và ở các bước WF-24 trong catalog; chữ «subscription» ở {I['subscription_files']} tệp dưới `app/` là đơn vị tính «tháng thuê bao» của bảng đơn vị; chữ «plan» là kế hoạch campaign; chữ «billing» là một loại sự cố của module hỗ trợ. "
    "Đã có để dùng lại: thành viên với vai nội bộ và vai khách, sự kiện audit (`audit_events`), chính sách dòng với `member_role`, khóa chống gửi trùng và mẫu một module của giai đoạn này (thương mại, hỗ trợ sự cố). |",
    "| 3. Business objective | Một tenant (agency) có một thuê bao trên một gói, chia thành các kỳ đánh số. Chủ tenant hoặc admin đổi gói và hủy. Trước mỗi lần cấp việc, hệ thống đối chiếu entitlement của kỳ hiện tại: đóng kỳ đã hết hạn, mở kỳ mới theo gói đang có hiệu lực, kết thúc thuê bao đã hủy; chỉ cấp việc khi kỳ hiện tại còn hạn mức. "
    "Gửi lại một yêu cầu cấp việc không tính hai lần. Hết hiệu lực thì không cấp việc nữa nhưng dữ liệu vẫn đọc được (graceful limit của WF-24). |",
    "| 4. Canonical references | `docs/AMC-WORK-BREAKDOWN.md` (dòng SAA-05, WF-24, vai Platform Super Admin); `docs/PRODUCT_SPEC_V1.md` (dòng SAA-05, các bảng SaaS, đoạn «Plan/entitlement», mẫu nghiệm thu H về thuê bao bị ngưng vì thanh toán thất bại); Master Instructions phần E (cô lập tenant, RBAC, dấu vết audit) và phần F (dòng «Tài chính và thương mại»: SAA-05, SAA-06, WF-24); "
    "mục 3, mục 4 và mục 5 của sổ; mục 10 của sổ (giới hạn của hạng mục); `migrations/commercial/001_sow.sql` và `app/commercial.py` (mẫu một module của giai đoạn này). |",
    f"| 5. Current baseline commit | `main` tại `{HEAD['head']}` (đầu lượt); sàn bộ mặc định đo trên cây `{floor.group(3)}`, bộ đầy đủ có PostgreSQL đo trên cây `{pg.group(2)}`. |",
    f"| 6. Scope | (1) Dữ liệu: {d['tables']} bảng (`billing_plans` là danh mục gói do migration gieo, chung cho mọi tenant, chỉ đọc với vai runtime; `subscriptions`, `subscription_periods`, `work_grants` thuộc tenant) trong một dòng migration riêng của module (`migrations/billing/`), có RLS trên PostgreSQL; "
    f"bảng cấp việc chỉ nhận thêm, các bước chuyển của thuê bao và của bộ đếm kỳ được trigger giữ ở cả hai nhánh. (2) API dưới `/api/tenants/<tenant_id>/billing`, {d['operations']} thao tác: đọc danh mục gói; đăng ký gói (mở kỳ đầu tiên); đọc thuê bao (trạng thái, gói, gói chờ, các kỳ, entitlement của kỳ hiện tại); đổi gói (có hiệu lực từ kỳ kế tiếp); hủy (hết hiệu lực khi kỳ hiện tại kết thúc); cấp việc (một đơn vị việc trong kỳ hiện tại, sau khi đối chiếu, có khóa yêu cầu). "
    "(3) Phép thử: chuỗi nghiệm thu, cô lập tenant và người liên hệ của khách ở API và ở SQL thô, sự kiện audit, cổng khởi động, số học của kỳ. (4) Giao diện cho đúng người nhận (lượt sau). (5) Tài liệu của module. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | PSP, thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ (proration), nhắc nợ khi thanh toán thất bại, dùng thử và tín dụng, giá của các gói thật, tiền tệ: thuộc chủ dự án (mục 10 của sổ). Bảng điều khiển của người vận hành (`/operator/plans`). Ghế, thương hiệu, khách, số việc đồng thời, hạn mức mô hình: gói ở sandbox chỉ mang một hạn mức được kiểm (số lần cấp việc mỗi kỳ). "
    "Nối cổng cấp việc vào các đường điều phối thật: vài tệp nằm ở nguồn đóng băng và cần quyết định chủ dự án về tenant chưa có thuê bao, nên thuộc hạng mục riêng (ghi ở trường 15). Mẫu nghiệm thu H (thuê bao bị ngưng vì thanh toán thất bại) cần PSP. Không gửi thư hay thông báo. Không đổi số lược đồ, không gọi mô hình, không đụng nguồn đóng băng ở mục 6. |",
    f"| 8. Functional requirements | Một tenant có nhiều nhất một thuê bao; chỉ chủ tenant và admin đăng ký, đổi gói, hủy; nhân viên (từ vai viewer) đọc; người liên hệ của khách không có quyền nào ở module này (như một mã không tồn tại). Các kỳ đánh số tăng dần từ {d['version']}, mỗi kỳ có gói, lúc bắt đầu, lúc kết thúc và số lần cấp việc; "
    f"đổi gói ghi gói chờ, có hiệu lực từ kỳ kế tiếp (không có tính tiền theo tỷ lệ vì không có PSP); hủy giữ nguyên quyền tới hết kỳ hiện tại rồi thuê bao kết thúc. Cấp việc: nhân viên từ vai editor ghi một đơn vị việc vào kỳ hiện tại kèm khóa yêu cầu duy nhất trong tenant; gửi lại cùng khóa và cùng nội dung trả lại cùng bản ghi, không tính hai lần; cùng khóa mà khác nội dung trả {d['refused'][1]}; hết hạn mức của kỳ thì từ chối và không ghi gì. "
    "Đối chiếu trước khi cấp việc và trước khi đổi gói hay hủy: kỳ đã hết hạn bị đóng, kỳ mà đồng hồ đã đi vào được mở theo gói đang có hiệu lực, thuê bao đã hủy quá cuối kỳ chuyển sang kết thúc; phép đọc suy ra kỳ hiện tại mà không ghi. "
    f"Đổi gói và hủy mang số phiên bản đã đọc, lệch thì trả {d['refused'][1]}. Giờ theo đồng hồ của máy chủ. |",
    f"| 9. Technical constraints | Dòng migration riêng có bảng phiên bản `amc_acl.billing_versions` (hiện {d['version']} mức), cài bởi `migrations/apply.py` và kiểm ở cổng khởi động (`migrations/billing_contract.py`); số lược đồ {d['schema']} giữ nguyên. Danh mục gói có {d['plans']} gói sandbox (`sandbox-starter`, `sandbox-team`, `sandbox-scale`; kỳ {d['days']} ngày; hạn mức {d['limits'][0]}, {d['limits'][1]}, {d['limits'][2]} lần cấp việc mỗi kỳ), gieo bởi migration trên PostgreSQL và bởi cùng một hằng số của mã lúc dựng bảng ở SQLite. "
    "Nhánh SQLite nhận các trigger tương ứng lúc dựng bảng. Đổi tệp dưới `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` và ghi fingerprint. Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE. Chạy nhánh PostgreSQL lab của tệp phép thử mới; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn. |",
    f"| 10. Acceptance criteria | Một phép thử đi hết tín hiệu nghiệm thu, đạt trên SQLite và PostgreSQL lab: đăng ký gói đầu (kỳ {d['version']}) → cấp việc tới hạn mức của gói → lần nữa bị từ chối, không ghi gì → gửi lại yêu cầu đầu trả lại cùng bản ghi, không tính hai lần → đổi sang gói thứ hai (ghi gói chờ) → đồng hồ qua cuối kỳ {d['version']} → một lần cấp việc đối chiếu trước (đóng kỳ {d['version']}, mở kỳ tiếp theo theo gói mới) rồi được nhận với hạn mức của gói mới → hủy → vẫn còn quyền tới hết kỳ đó → đồng hồ qua cuối kỳ → đọc thấy thuê bao đã kết thúc, cấp việc bị từ chối, không ghi gì, các kỳ và các lần cấp việc vẫn còn. "
    f"Phép thử âm: người của tenant khác và người liên hệ của khách (cả khách khác trong cùng tenant) không đọc, đổi gói, hủy hay cấp việc được, ở API (gửi hai lần, không ghi gì, có đối chứng) và ở SQL thô trên PostgreSQL; vai runtime không sửa được danh mục gói. Mỗi thao tác ghi của nhân viên có một sự kiện audit (có phép thử). Giao diện cho đúng người nhận đạt ở {d['widths'][0]} px, {d['widths'][1]} px và {d['widths'][2]} px, sáng và tối, đi hết bằng bàn phím (lượt sau). "
    "Ruff đạt; bộ mặc định không dưới sàn; fingerprint mới được ghi. Tài liệu ghi mức L đã đạt và phần chưa làm. Đóng khi đủ các tiêu chí trên; mức tối đa L3 trong lab. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 11. Test requirements | `tests/test_billing.py`: phép thử dùng fixture `api` có hai nhánh, nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, nên số bỏ qua của bộ mặc định tăng thêm một cho mỗi hàm phép thử dùng fixture này; đo riêng trên lab. Phép thử kiểm kê mã định danh trong thân yêu cầu chạy riêng sau khi thêm route. Ruff trên bốn thư mục. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    f"| 12. Security requirements | Cô lập tenant ở cả ứng dụng và chính sách dòng; người của tenant khác và người liên hệ của khách nhận {d['refused'][0]} như một mã không tồn tại; chỉ vai admin và owner ghi thuê bao, vai editor trở lên cấp việc; danh mục gói chỉ đọc với vai runtime (không cấp quyền ghi), chỉ nhân viên đọc; các bước chuyển của thuê bao và bước của bộ đếm kỳ do trigger giữ ({d['refused'][3]} khi vi phạm ở PostgreSQL); bảng cấp việc chỉ nhận thêm; mỗi thao tác ghi của nhân viên có một sự kiện audit; không trường nào nhận bí mật; không ghi bí mật vào log. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 11, mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định về thời điểm đổi gói có hiệu lực, về hủy và về đơn vị cấp việc), phần D (số đo và fingerprint); khi đóng: dòng SAA-05 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`. |",
    "| 14. Required evidence | `$W/evidence/AD-08/`; `$W/logs/AD-08a-*` (không kể tệp chứa token); script `$W/tmp/r68_sources.py` (nguồn), `$W/tmp/r68_inventory.py` (kiểm kê), `$W/tmp/r68_brief.py` (phiếu) và `$W/tmp/r68.py` (ghi sổ). |",
    f"| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá {d['hours']} giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Quyết định chờ chủ dự án, không chặn phần sandbox: đổi gói có hiệu lực khi nào và tính tiền theo tỷ lệ thế nào khi có PSP; đường điều phối nào phải qua cổng cấp việc và tenant chưa có thuê bao hiểu thế nào; danh sách hạn mức và giá của các gói thật. "
    "Việc ngoài tín hiệu nghiệm thu của module (ghi ở trường 7) lập hạng mục riêng khi bắt đầu. Lab cần cài dòng migration này trước khi chạy nhánh PostgreSQL lab. |",
    "",
]
assert len(SHEET) == 24 and sum(line.startswith("| ") and line.endswith(" |") for line in SHEET[8:23]) == 15, len(SHEET)
assert all(line.count(" | ") == 1 for line in SHEET[8:23]), [line[:40] for line in SHEET[8:23] if line.count(" | ") != 1]
assert max(len(line) for line in SHEET[8:23]) < 1500
c.add_brief(SHEET)
print(c.write())

"""Run 115: the texts of the item AD-59 that run 115 writes before any code: the 15-field sheet for ledger section 8, the design
decisions for archive part B and the verified sources for archive part C. Plain data for r115.py; every number of the inventory is
asserted against the repository by r115.py before the sheet is written.
"""


def sheet(AT, DAY, RUN, PREFIX, HEAD7, HEADFULL, LOCK, NEXT, NDEC, NSRC, INVENTORY):
    old_routes, old_classes, old_tables, old_policies, old_triggers, old_tests, old_journeys = (INVENTORY[k] for k in ("routes", "classes", "tables", "policies", "triggers_pg", "tests", "journeys"))
    return [
        "### AD-59 · SAA-05 ngoài tín hiệu nghiệm thu trong sandbox: giá giả định và hóa đơn, thuế là dữ liệu, xem trước tính tiền theo tỷ lệ, dùng thử và tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ",
        "",
        f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `AD-59`.",
        "",
        "Ưu tiên bậc 3, phần ngoài tín hiệu nghiệm thu của SAA-05; thứ tự của review 8 lần thứ 12 (AD-60 rồi AD-59) giữ ở lượt 115. "
        "Phụ thuộc: thuê bao, các kỳ và cổng cấp việc của `AD-08` (`app/billing.py`, `app/billing_models.py`, `migrations/billing/001_subscription.sql`), bộ nhận webhook của `AD-56` (dòng hiệu ứng `invoice`), "
        "thành viên với vai nội bộ, sự kiện audit, khóa yêu cầu và các hàm của chính sách dòng (`member_role`). "
        "Rủi ro: giá và hóa đơn giả định bị đọc là giá thật hay hóa đơn pháp lý; tỷ lệ thuế do người nhập bị đọc là quy luật thuế của một thị trường; sản phẩm bị đọc là đã thu hay đã hoàn tiền trong khi cổng thanh toán giả định chỉ ghi lại; "
        "bảng mới trên PostgreSQL lab khác SQLite (độ rộng, chính sách, trigger); hành trình Chromium `tests/browser_billing.py` đỏ không ổn định dưới tải (mục 11); giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử.",
        "",
        "| Trường | Nội dung |",
        "|---|---|",
        f"| 1. Task ID | AD-59. Mỗi lượt của hạng mục lấy khóa với mã `AD-59`; nhãn `{PREFIX}`, `AD-59b` chỉ dùng trong tên log và bằng chứng. Lượt {RUN} (`{PREFIX}`) mở hạng mục bằng phiếu này, {NDEC} quyết định thiết kế ở lưu trữ phần B và {NSRC} nguồn ở phần C; chưa viết mã. |",
        f"| 2. Background | `AD-08` đóng ở mức L3 trong lab ở lượt 11:07 ngày 13/12/2026 với tín hiệu nghiệm thu của SAA-05 («Đổi gói và hủy. Đối chiếu entitlement theo kỳ trước khi cấp việc», `docs/AMC-WORK-BREAKDOWN.md` dòng 46); phần ngoài tín hiệu để cho hạng mục riêng (trường 7 và «Thách thức» mục 5 của phiếu AD-08 ở lưu trữ phần E). "
        f"Kiểm kê bằng lệnh trên `{HEAD7}`: {old_routes} thao tác API, {old_classes} lớp mô hình (`BillingPlan`, `Subscription`, `SubscriptionPeriod`, `WorkGrant`), {old_tables} bảng (kể cả `amc_acl.billing_versions` ở mức 1), {old_policies} chính sách dòng, {old_triggers} trigger PostgreSQL, {old_tests} hàm phép thử và {old_journeys} hành trình Chromium; "
        "ba gói sandbox chỉ mang một hạn mức (`PLANS`: 30 ngày, 20, 100, 500 lần cấp việc mỗi kỳ) và không có giá; không có bảng, route hay trang nào cho thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử, tín dụng hay `/operator/*`; không gì gọi cổng cấp việc (bản kiểm kê: `$W/tmp/r115-ad59-inventory.txt`). "
        "Quyết định ngày 13/12/2026 ở lưu trữ phần B: đổi gói có hiệu lực từ kỳ kế tiếp vì chưa có nhà cung cấp thanh toán; thứ tự AD-58, AD-57, AD-60, AD-59. Lượt 115 viết review 8 lần thứ 14 trước khi mở hạng mục này. |",
        "| 3. Business objective | Người nhận là chủ tenant (vai `admin`, `owner`) của một agency dùng bản sandbox: thấy giá giả định của gói, hóa đơn từng kỳ có thuế theo tỷ lệ của tenant, số tín dụng còn lại, và ở phần ba trạng thái các lần thanh toán giả định, hoàn tiền và lịch nhắc nợ, để đối soát được và để người tiếp quản thấy mô hình dữ liệu của WF-24 («subscription -> entitlement -> proration -> invoice/refund -> renewal/dunning -> graceful limit») chạy với dữ liệu tổng hợp. "
        "Người xem (`viewer`) đọc được, không sửa; `editor` không có trang hóa đơn; người liên hệ của khách không có lối vào. Kết quả mong đợi: mỗi phần có phép thử trên SQLite và PostgreSQL lab và một trang cho đúng người. Không tiền thật, không khách thật, không giá thật; hạng mục này không thêm năng lực AI. Chưa có người dùng thật nào được hỏi; giá trị tới nay là khả năng kiểm trong lab. |",
        "| 4. Canonical references | `docs/PRODUCT_SPEC_V1.md`: dòng 85 (SAA-05), 177 (WF-24), 219 (Finance/payments), 227 (các bảng SaaS, trong đó `payments, invoices, refunds`), 253 (`/operator/plans`), 264 (`GET /v1/billing/invoices`), 309 (sổ doanh thu SaaS), 313 (Plan/entitlement), 359 (mẫu nghiệm thu H); "
        "`docs/AMC-WORK-BREAKDOWN.md` dòng 34 (WF-24; tín hiệu «Hồ sơ gói, thu/hoàn và đối soát. Replay callback không thu hai lần.») và dòng 46 (SAA-05); "
        "`docs/AMC-MASTER-INSTRUCTIONS.md` phần F (dòng 126, 128), phần J (dòng 195: «thanh toán thuộc chủ dự án»), phần N (dòng 233); `catalog/workflows.json` WF-24 (nhãn `specification_only` giữ nguyên); "
        "`AGENTS.md` «Task Generation Protocol» (15 trường); sổ: dòng `| AD-59 |` ở mục 7, mục 10 dòng «Thanh toán: PSP, hóa đơn, thuế», mục 11 dòng rủi ro SAA-05; lưu trữ phần E (phiếu AD-08: trường 7, 15 và «Thách thức»), phần B (các quyết định ngày 13/12/2026 về AD-08 và về thứ tự); `migrations/billing_contract.py`. |",
        f"| 5. Current baseline commit | `main` tại `{HEADFULL}` (đầu lượt {LOCK} ngày {DAY}); sàn bộ mặc định đo trên cây `4161326` (1238 thu thập, 761 đạt, 477 bỏ qua, 43 subtest), bộ đầy đủ có PostgreSQL đo lần gần nhất ở lượt 113 (13:58 đến 15:02 ngày 15/12/2026) trên cây `ec7f755`: 1229 đạt, 3 lỗi đã biết của AD-44, 6 bỏ qua; hành trình trên nhánh lab của lượt 113: 37 tệp, 49 đạt, 4 bỏ qua, 3 lỗi (kiểm độ tương phản); fingerprint runtime ghi ở lượt 109 (`eb3b1a83c3c1`), lab đang chạy dòng thanh toán ở mức 1. |",
        "| 6. Scope | Phần một, giá giả định và hóa đơn (làm trước): migration `migrations/billing/002_invoicing.sql` nâng `amc_acl.billing_versions` lên `[1, 2]`; ba gói sandbox có giá giả định (số nguyên đơn vị tiền nhỏ, do migration gieo, gắn nhãn «giá giả định của sandbox»); `billing_tax_rates` của tenant (tên, tỷ lệ theo phần nghìn, hiệu lực từ lúc nào; chỉ thêm); "
        "`billing_invoices` và `billing_invoice_lines` của tenant (chỉ thêm): mỗi kỳ mở đúng một hóa đơn nháp với dòng giá của kỳ; phát hành chuyển `draft` sang `open`, ghi tên và tỷ lệ thuế đang hiệu lực lúc phát hành; số hóa đơn tăng dần theo tenant; `void` có lý do. Trang `#/billing` thêm mục «Hóa đơn» cho chủ tenant. "
        "Phần hai, xem trước tính tiền theo tỷ lệ, dùng thử và tín dụng (`003_balance.sql`): hàm số học thuần (thời gian còn lại trên thời gian của kỳ nhân chênh lệch giá, làm tròn ở dòng; đồng hồ và số truyền vào); `POST /subscription/change/preview` chỉ tính, không đổi thuê bao, không ghi gì (quy tắc có hiệu lực từ kỳ kế tiếp giữ nguyên tới khi chủ dự án quyết); `trial_days` của yêu cầu đăng ký và `trial_end` trên thuê bao (trong thời gian dùng thử cấp việc được, không có hóa đơn); `billing_credits` của tenant (chỉ thêm: cấp, dùng, hết hạn; số dư tính lúc đọc). "
        "Phần ba, cổng thanh toán giả định, hoàn tiền và nhắc nợ (`004_payments.sql`): một giao diện cổng thanh toán và đúng một cổng giả định chạy trong tiến trình (tất định theo trường `simulated_outcome` của yêu cầu, không mở kết nối mạng, không bí mật); `billing_payments` (`pending` tới `succeeded` hoặc `failed`; khóa yêu cầu); `billing_refunds` (`requested`, rồi `approved` hoặc `rejected`, rồi `recorded`); `billing_dunning_attempts` (lịch thử lại tất định tính từ lần thất bại; hết lịch thì thuê bao `past_due` rồi `unpaid`); sự kiện của nhà cung cấp chỉ vào qua bộ nhận webhook của `AD-56`. Trang `#/billing` thêm mục «Thanh toán giả định», «Hoàn tiền» và «Nhắc nợ». "
        "Mỗi phần: phép thử SQLite và PostgreSQL lab, kiểm kê mã định danh, đột biến nhánh `except`, giao diện ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím, tài liệu theo `docs/PR16-ONBOARDING.md` (`docs/BILLING-OPERATIONS.md`). Phần làm của từng lượt ghi ở trường 10 và trường 15; hành trình nghiệm thu của từng phần ghi ở lưu trữ phần B khi làm phần đó. |",
        "| 7. Non-scope | Thu hay chi tiền thật; gọi nhà cung cấp thanh toán, cổng thanh toán hay API ngoài nào; khóa API, bí mật; hóa đơn điện tử theo luật, mã số thuế thật, chữ ký số; quy luật thuế của một thị trường (chỉ có bảng tỷ lệ do tenant tự nhập); giá, tiền tệ, hạn mức và chính sách hoàn tiền của các gói thật; gửi thư, thông báo hay nhắc nợ qua kênh nào (lịch nhắc nợ chỉ hiển thị); "
        "đổi quy tắc có hiệu lực của việc đổi gói hay của việc hủy (quyết định của chủ dự án); bảng điều khiển `/operator/*` và danh tính người vận hành xuyên tenant; nối cổng cấp việc vào đường điều phối thật (nguồn đóng băng ở mục 6; ghi ở trường 15); nhãn `specification_only` của WF-24; số lược đồ; mô hình; AD-61 (phép thử âm còn thiếu); các câu hỏi thuế, tiền tệ, chiết khấu của AD-58. |",
        "| 8. Functional requirements | Tiền tố tuyến giữ `/api/tenants/<tenant_id>/billing`; mọi bản ghi mới thuộc đúng một tenant; `staff()` và chính sách dòng như của `AD-08`; người liên hệ của khách nhận 404 ở API và ở SQL thô. "
        "Hóa đơn: `GET /invoices`, `GET /invoices/<invoice_id>`, `POST /invoices/<invoice_id>/issue` và `POST /invoices/<invoice_id>/void` (chủ tenant, `expected_version`; nội dung không đổi trả 422). "
        "Xem trước và tín dụng: `POST /subscription/change/preview` (chủ tenant; trả các dòng âm và dương, không ghi gì nên không có sự kiện audit); `POST /credits` (cấp, `request_key`) và `GET /credits` (sổ và số dư). "
        "Thanh toán giả định: `POST /invoices/<invoice_id>/payments` (`request_key`, `simulated_outcome`; gửi lại cùng khóa không tính hai lần, cùng khóa khác nội dung trả 409) và `GET /payments`; hóa đơn `open` thành `paid` khi tổng các lần ghi là thành công đủ số tiền. "
        "Hoàn tiền: `POST /payments/<payment_id>/refunds`, `POST /refunds/<refund_id>/decide`, `POST /refunds/<refund_id>/record`; số tiền không vượt số đã ghi là thành công của lần thanh toán đó. "
        "Nhắc nợ: `POST /dunning/run` (chủ tenant; chạy các lần đến hạn theo đồng hồ của máy chủ) và `GET /dunning`. "
        "Mỗi thao tác ghi của nhân viên để lại đúng một sự kiện audit; giờ theo đồng hồ của máy chủ, hạn mang múi giờ rõ; thông điệp từ chối là tiếng Việt. |",
        "| 9. Technical constraints | Dòng migration riêng của module (`002_invoicing.sql`, `003_balance.sql`, `004_payments.sql`, mỗi phần một migration tiến; không sửa `001_subscription.sql`); `migrations/billing_contract.py` nhận `[1, 2]`, rồi `[1, 2, 3]`, rồi `[1, 2, 3, 4]`; thêm trigger SQLite tương ứng vào `install_sqlite_guards`. "
        "Tiền là số nguyên đơn vị tiền nhỏ (cùng cách đọc với tiền của AD-58, quyết định ngày 13/12/2026), tỷ lệ thuế là số nguyên phần nghìn, làm tròn nửa lên ở dòng; hàm số học thuần, đồng hồ truyền vào. "
        "`expected_version` cho mọi sửa đổi, `request_key` cho mọi thêm; mỗi route ghi một nhánh `except DBAPIError`; RLS ENABLE và FORCE trên mọi bảng mới; trigger giữ trạng thái và sự kiện audit. "
        "Ghim mọi tuyến `POST` có trường `_id` vào `tests/test_body_identifier_inventory.py` và chạy riêng; trước `auto_lab.py migrate`: `auto_runtime_lock.py check` rồi `append --reason`, ghi fingerprint runtime trước khi migrate; đột biến trên lab trước bộ mặc định; `tests/browser_billing.py` chạy riêng khi đỏ dưới tải. Giữ 49 module, 37 vai trò, 24 workflow; tối đa L3 trong lab. |",
        "| 10. Acceptance criteria | Phần một: mỗi kỳ có một hóa đơn nháp; phát hành thì số tăng dần, tên và tỷ lệ thuế hiệu lực ghi vào hóa đơn; đổi tỷ lệ về sau không sửa hóa đơn đã phát hành; vô hiệu có lý do. "
        "Phần hai: xem trước trả dòng âm và dòng dương đúng số tay, không đổi thuê bao; dùng thử thì cấp việc được, không có hóa đơn; tín dụng trừ theo thứ tự hóa đơn mở, không âm. "
        "Phần ba: thanh toán giả định thất bại làm thuê bao `past_due`, hết lịch thử thì `unpaid`, cấp việc bị từ chối; gửi lại cùng khóa không ghi hai lần; hoàn tiền không vượt số đã ghi là thành công. "
        "Chung: người của tenant khác và người liên hệ của khách nhận 404 ở API và SQL thô; ruff đạt; bộ mặc định không dưới sàn; đóng khi đủ, tối đa L3 trong lab. |",
"| 11. Test requirements | `tests/test_billing_invoicing.py` (phần một), `tests/test_billing_balance.py` (phần hai), `tests/test_billing_payments.py` (phần ba; tên chốt ở lượt viết mã): fixture `api` hai nhánh (SQLite + PostgreSQL lab; nhánh lab bỏ qua khi thiếu `AMC_TEST_PG`), chạy kèm `tests/test_billing.py`; kiểm kê mã định danh; SQL thô mỗi câu một lần đọc mã trạng thái; đột biến nhánh `except`; hành trình Chromium có bước mới ở `tests/browser_billing.py`; số đo, đột biến và ảnh ở `$W/evidence/AD-59/`. |",
        "| 12. Security requirements | Cô lập tenant và khách ở cả API và RLS (ENABLE + FORCE): bản ghi mới đọc được khi đọc được thuê bao của tenant; người của tenant khác và người liên hệ của khách (kể cả của khách khác trong cùng tenant) nhận 404; `editor` không có thao tác nào trên hóa đơn, tín dụng, thanh toán, hoàn tiền, nhắc nợ (chỉ `admin`, `owner` quyết định; `viewer` đọc). "
        "Cổng giả định không có khóa, không mạng, không ghi ra ngoài; khác biệt (diff) không chứa bí mật; chỉ dùng dữ liệu tổng hợp trong lab; không đụng nguồn đóng băng ở mục 6; không gọi mô hình. |",
        "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ khi áp dụng; lưu trữ phần A, B, C, D; `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` ghi mức thật (L3 trong lab, phần chưa làm, quyết định chờ chủ dự án); khi đóng hạng mục: `docs/BILLING-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md`. |",
        f"| 14. Required evidence | `$W/evidence/AD-59/`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/tmp/r115-ad59-inventory.txt` (bản kiểm kê), `$W/tmp/r115.py` (script chốt của lượt mở); các lượt sau ghi số đo, đột biến và ảnh chụp vào `$W/evidence/AD-59/`. |",
        f"| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ giữ khóa: commit phần xanh, ghi phần dở ở trường này, giữ IN_PROGRESS; hoàn nguyên bằng `git checkout`. "
        "Chờ chủ dự án (không chặn ba phần sandbox): đổi gói có hiệu lực khi nào và tính tiền theo tỷ lệ thế nào khi có nhà cung cấp thanh toán; đường điều phối nào phải qua cổng cấp việc và tenant chưa có thuê bao hiểu thế nào; hạn mức, giá, tiền tệ và chính sách hoàn tiền của các gói thật; thuế theo thị trường; phạm vi bảng điều khiển `/operator/*` và danh tính người vận hành; chữ ký số (AD-58). "
        f"Bàn giao từ lượt mở {RUN}: lượt {NEXT} lấy khóa bằng mã `AD-59` và viết mã phần một (giá giả định, hóa đơn, thuế là dữ liệu) theo phiếu: phép thử cháy trước, migration `002_invoicing.sql`, fingerprint runtime, ruff, bộ mặc định; rồi giao diện của phần một; phần hai và phần ba theo thứ tự; bảng điều khiển gói của người vận hành và việc nối cổng cấp việc chỉ mở khi chủ dự án quyết. |",
    ]


DECISIONS = [
    "Chia `AD-59` thành ba phần làm được trong sandbox và hai phần chờ chủ dự án: giá giả định và hóa đơn trước, rồi xem trước tính tiền theo tỷ lệ với dùng thử và tín dụng, rồi cổng thanh toán giả định với hoàn tiền và nhắc nợ; bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi có quyết định",
    "Giá của ba gói sandbox là số nguyên đơn vị tiền nhỏ do migration gieo và gắn nhãn «giá giả định»; tiền trong module luôn là số nguyên đơn vị nhỏ, tỷ lệ thuế là số nguyên phần nghìn, làm tròn nửa lên ở dòng",
    "Thuế là dữ liệu do tenant tự nhập (`billing_tax_rates`: tên, tỷ lệ phần nghìn, hiệu lực); hóa đơn ghi tên và tỷ lệ lúc phát hành; không có quy luật thuế nào trong mã",
    "Tính tiền theo tỷ lệ mới chỉ là phép tính xem trước (thao tác không ghi gì); quy tắc «đổi gói có hiệu lực từ kỳ kế tiếp» giữ nguyên",
    "Cổng thanh toán là một giao diện trong module và đúng một cổng giả định trong tiến trình: tất định theo trường `simulated_outcome` của yêu cầu, không mạng, không bí mật; sự kiện của nhà cung cấp chỉ vào qua bộ nhận webhook của `AD-56`",
    "Nhắc nợ là lịch tất định tính từ lần thất bại và chính sách của tenant, chạy khi chủ tenant bấm chạy thử lại trong sandbox; không gửi thư; hết lịch thì thuê bao `past_due` rồi `unpaid` và lần cấp việc kế bị từ chối",
    "Hoàn tiền và tín dụng là sổ chỉ thêm có trạng thái; sản phẩm chỉ ghi lại việc người làm ở ngoài, không di chuyển tiền",
    "Mỗi phần của `AD-59` đóng bằng một hành trình nghiệm thu cố định, chép vào trường 10 của phiếu ở lượt làm phần đó; trường 10 của phiếu mở chỉ nêu mốc chốt của ba phần"]
REASONS = [
    "Tách phần làm được khỏi phần chờ quyết định từ đầu thì không có phần nào phải làm lại; giá là dữ liệu phải có trước hóa đơn; Master Instructions phần J ghi «thanh toán thuộc chủ dự án» nên trong sandbox chỉ có cổng giả định",
    "Cùng cách đọc với tiền của AD-58 (quyết định ngày 13/12/2026); số nguyên tránh sai số dấu phẩy động khác nhau giữa SQLite và PostgreSQL",
    "Quy luật hóa đơn thuế khác nhau theo thị trường (nguồn phần C); thuế là quyết định của chủ dự án (mục 10 của sổ)",
    "Thời điểm có hiệu lực khi có nhà cung cấp thanh toán là quyết định chưa có của chủ dự án; phép tính thuần kiểm được bằng số tay trước khi dùng (nguồn phần C: một hệ thống tham chiếu có xem trước không đổi thuê bao)",
    "Tín hiệu «Replay callback không thu hai lần» của WF-24 cần được kiểm trên mô hình dữ liệu trước khi có nhà cung cấp thật; cơ chế này không phải adapter hay manifest của nguồn đóng băng",
    "Lab không có tiến trình nền; «graceful limit» của WF-24 nghĩa là quyền của kỳ đã trả giữ tới hết kỳ, còn kỳ chưa trả thì không cấp việc (mẫu nghiệm thu H)",
    "Người đọc «đã hoàn tiền» là tiền đã về là đọc quá mức; sổ chỉ thêm thì truy vết được",
    "Thước 700 ký tự của trường 10 không đủ cho ba hành trình; cách này đã dùng cho năm phần của AD-60"]
REJECTED = [
    "Làm nhà cung cấp thanh toán thật trước (cần khóa API, chi tiền, quyết định của chủ dự án); để tất cả trong một phần (giữ khóa quá hai giờ)",
    "Số thập phân (`numeric`) ở hai nhánh; giá thật của gói (chưa có quyết định)",
    "Một tỷ lệ cứng cho mọi tenant; động cơ thuế theo quốc gia",
    "Áp dụng ngay với dòng âm và dòng dương (đổi quy tắc trước khi có quyết định)",
    "Giả cổng bằng một máy chủ HTTP trong phép thử; nối nhà cung cấp thật",
    "Tiến trình nền tự chạy; nhắc nợ qua thư điện tử",
    "Sửa số tiền của hóa đơn đã phát hành",
    "Viết đủ ba hành trình vào phiếu mở (vượt thước)"]
RISKS = [
    "Ba phần vẫn là giả định và có thể bị đọc là giá thật; thứ tự có thể đổi khi chủ dự án quyết",
    "Người đọc bỏ qua nhãn; đơn vị tiền tệ thật chưa chọn",
    "Tỷ lệ do người nhập sai thì hóa đơn sai; chưa có số thuế của người bán",
    "Người xem trước đọc kết quả là số sẽ phải trả",
    "Người đọc trang là đã thu tiền; cơ chế của nhà cung cấp thật có thể khác giao diện",
    "Trang không tự đổi khi đến hạn (giới hạn đã ghi ở «Thách thức» mục 8 của AD-08)",
    "Đọc quá mức là tiền đã di chuyển",
    "Đến lượt làm phần mới có hành trình đầy đủ"]
OWNERS = ["Vòng tự động (quyết định kỹ thuật, đảo ngược được)"] * 8

SOURCES = [
    ("Tính tiền theo tỷ lệ và xem trước",
     "Stripe Billing, tài liệu «Prorations», https://docs.stripe.com/billing/subscriptions/prorations (tài liệu chính thức của một nhà cung cấp; trang không ghi ngày; đọc và đối chiếu lại ngày 15/12/2026)",
     "Cao về cách một hệ thống tham chiếu hành xử; không phải tiêu chuẩn",
     "«Prorations, where the customer is charged a percentage of a subscription’s cost to reflect partial use»; mặc định tính tới giây; có ba hành vi (`create_prorations`, `always_invoice`, `none`); có thể xem trước «to view the amount before applying the changes»",
     "Phần hai: xem trước trả các dòng âm và dương, không đổi thuê bao; hành vi tính tiền là tham số"),
    ("Nhắc nợ và thử lại thanh toán",
     "Stripe Billing, tài liệu «How subscriptions work», https://docs.stripe.com/billing/subscriptions/overview (như trên)",
     "Cao về cách tham chiếu; không phải tiêu chuẩn",
     "Một lần thanh toán cứu kỳ thất bại làm thuê bao `past_due`; thử lại theo cấu hình; hết thử thì `past_due`, `unpaid` hoặc `canceled` theo cấu hình; khi `unpaid` thì ngừng thử và thu hồi quyền truy cập",
     "Phần ba: `past_due` rồi `unpaid` theo chính sách của tenant; `unpaid` thì cấp việc bị từ chối"),
    ("Hóa đơn thuế gtgt",
     "GOV.UK (HMRC), «Charge, reclaim and record VAT: Charging VAT», https://www.gov.uk/vat-record-keeping/vat-invoices (cơ quan thuế một quốc gia; trang không ghi ngày cập nhật trong nội dung đọc; đọc và đối chiếu lại ngày 15/12/2026)",
     "Cao với thị trường đó; chỉ một quốc gia",
     "«invoices must include your VAT number and display the VAT separately»",
     "Thuế là dữ liệu: tên và tỷ lệ do tenant nhập, thuế hiện thành dòng riêng trên hóa đơn"),
]


def decision_rows(DAY):
    return [f"| {DAY} | {d} | {r} | {x} | {k} | {o} |" for d, r, x, k, o in zip(DECISIONS, REASONS, REJECTED, RISKS, OWNERS)]


def source_rows(DAY):
    return [f"| {DAY} | {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in SOURCES]


def field_body(lines, number):
    """The body cell of one sheet row `| <label> | <body> |`, without label and closing pipe."""
    line = next(line for line in lines if line.startswith(f"| {number}. "))
    return " | ".join(line.rstrip()[2:-1].split(" | ")[1:])

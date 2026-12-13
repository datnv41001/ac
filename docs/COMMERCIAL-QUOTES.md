# Biểu giá, báo giá, đơn hàng, hợp đồng và phụ lục trong sandbox (AD-58, phần ngoài tín hiệu nghiệm thu của AGY-03)

Phát triển nội bộ trong sandbox cho phần ngoài tín hiệu nghiệm thu của module thương mại AGY-03, không gọi mạng, không gọi mô hình, không hóa đơn hay thanh toán thật. Hạng mục `AD-58` gồm hai phần trên cùng một dòng migration độc lập (`amc_acl.quote_versions` mức 4):
- **Phần một (`4b4d231`, `32daaa7`, `46a3240`, `b6b84ef`):** biểu giá dịch vụ, báo giá theo phiên bản dòng, đơn hàng theo digest, thao tác lập SOW từ đơn hàng, trang `#/quotes`, migration `001_catalog.sql` và `002_withdrawn_draft_hidden.sql`.
- **Phần hai (`2882088` và lượt 86):** hợp đồng lập từ SOW đã ký có hiệu lực, phụ lục đánh số ghép vào tổng hiệu lực và bản in tất định, trang `#/contracts`, migration `003_contracts.sql`, và migration `004_quote_step_nobody.sql` siết nhánh `wanted = 'nobody'` của `amc_acl.quote_step()`.

Một mô hình, một phiên viết mã, phép thử và tài liệu này; chưa có đánh giá độc lập hay nghiệm thu nghiệp vụ từ người dùng thật. **Mức đạt của `AD-58`: L3 trong lab** (tích hợp đã xác minh trên SQLite, PostgreSQL lab và Chromium cục bộ; chưa chạy trên hosted CI; chưa có nghiệm thu L4, chưa bật production).

## Hành trình và trạng thái

Module thương mại đóng trước đó (`AD-07`) dừng ở hợp đồng phạm vi công việc (`SOW`) có các bản đánh số để khách ký. `AD-58` nối đủ hai chặng quanh SOW:
1. **Trước SOW (`#/quotes`):** nhân viên agency duy trì biểu giá dịch vụ dùng chung trong tenant, lập báo giá nháp nhiều dòng chụp tên, đơn vị và đơn giá từ biểu giá tại thời điểm lập/sửa, gửi cho người liên hệ của khách, để khách từ chối hoặc đặt hàng kèm mã bản (digest) và số đơn đặt hàng (PO) không bắt buộc; từ đơn hàng đã xác nhận, nhân viên lập SOW bản 1 trên đường đã đóng của `AD-07` với đúng một thao tác idempotent (khóa yêu cầu `order:<order_id>`), rồi khách ký SOW trên `#/commercial`. Đổi đơn giá trong biểu giá không làm đổi bất kỳ báo giá nào đã lập hay đã gửi.
2. **Sau SOW đã ký (`#/contracts`):** nhân viên lập hợp đồng nháp từ một SOW đã ký có hiệu lực (chụp bản SOW, giá gốc, phạm vi gốc, bổ sung điều khoản chung và ngày hiệu lực), sửa nháp theo `base_digest`, gửi cho khách để khách ký theo `digest` (hợp đồng chuyển `active`), thêm phụ lục đánh số (`1, 2, …`) điều chỉnh phạm vi và chênh lệch giá (không làm tổng hiệu lực âm), rút phụ lục đang gửi, hoặc chấm dứt hợp đồng (chặn phụ lục mới). Cả nhân viên và người liên hệ của khách đọc được bản in tất định (`GET /contracts/{id}/printable`) ghép đúng hợp đồng gốc và các phụ lục đã ký (bỏ phụ lục đã rút hoặc chưa ký).

| Đối tượng | Chuyển trạng thái |
| --- | --- |
| Mục biểu giá (`service_items`) | Nhân viên từ vai `editor` lập (khóa yêu cầu idempotent theo tenant/tác giả) và cập nhật tên, mô tả, đơn vị, đơn giá (đơn vị nhỏ nguyên dương), tiền tệ 3 chữ in hoa, cờ `active`. Mục ngừng hoạt động (`active=false`) không được chọn vào báo giá mới hay bản sửa mới. |
| Báo giá (`quotes`) | `draft` → `sent` (nhân viên từ vai `editor`; đòi tối thiểu hai dòng và tổng/phạm vi nằm trong trần của SOW `AD-07`); `draft` → `withdrawn` (nhân viên; giữ `sent_at` trống nên ẩn hoàn toàn với khách); `sent` → `withdrawn` (nhân viên; giữ `sent_at` nên khách vẫn thấy đã bị rút nhưng không đặt được); `sent` → `ordered` hoặc `declined` (chỉ người liên hệ của khách sở hữu báo giá đó). Báo giá đã gửi không bao giờ sửa: muốn đổi phải rút và lập báo giá mới. |
| Dòng báo giá (`quote_lines`) | Chỉ nhận thêm theo `(quote_id, version, position)`. Mỗi lần sửa báo giá nháp tăng `line_version` và ghi bộ dòng mới; các phiên bản cũ giữ nguyên. |
| Đơn hàng (`orders`) | Chỉ nhận thêm; tối đa một đơn hàng cho mỗi báo giá (`uq_orders_quote`). Yêu cầu gửi lại cùng `digest`, cùng người đặt và cùng `po_reference` trả về 200 cùng bản ghi cũ; gửi khác hoặc trên báo giá không ở trạng thái `sent` bị từ chối 409. |
| SOW từ đơn hàng | Nhân viên từ vai `editor` gọi `POST /orders/{order_id}/statement`: lần đầu trả 201 và lập SOW bản 1 trên bảng của `AD-07` với `request_key = "order:" + order_id`; gọi lại trả 200 cùng SOW đó. |
| Hợp đồng (`commercial_contracts`) | Lập từ SOW đã ký có hiệu lực (chụp `sow_revision`, `sow_digest`, `base_price_minor`, `base_scope`). `draft` → `sent` (nhân viên); `sent` → `active` (người liên hệ của khách theo `digest`; gửi lại cùng người ký và digest trả 200); `draft`/`sent`/`active` → `terminated` (nhân viên; nếu chấm dứt khi còn `draft` thì `sent_at` trống nên ẩn hoàn toàn với khách). |
| Phụ lục (`commercial_annexes`) | Nhân viên từ vai `editor` gắn vào hợp đồng `active`, đánh số tuần tự `1, 2, …`, cùng tiền tệ và không làm tổng hiệu lực âm. `sent` → `signed` (người liên hệ của khách theo `digest`; gửi lại idempotent trả 200); `sent` → `withdrawn` (nhân viên). Chỉ phụ lục `signed` cộng vào tổng hiệu lực và xuất hiện trong bản in. |

## Lưu trữ và nâng cấp

Sáu bảng nằm trên một dòng migration độc lập có bảng phiên bản riêng `amc_acl.quote_versions` (mức 4 sau `001_catalog.sql`, `002_withdrawn_draft_hidden.sql`, `003_contracts.sql`, `004_quote_step_nobody.sql`); lược đồ lõi giữ nguyên 27. `migrations/apply.py` cài tuần tự từ mức 1 đến mức 4, và cổng khởi động `app/database.py` (qua `migrations/quotes_contract.py`) từ chối khởi động nếu bảng phiên bản thiếu hoặc không đúng `[1, 2, 3, 4]`. Cả sáu bảng đều bật `ENABLE` và `FORCE ROW LEVEL SECURITY`; vai `amc_runtime` không có quyền `DELETE` trên bảng nào và không có quyền `UPDATE` trên `quote_lines` hay `orders`.

```mermaid
erDiagram
    TENANT ||--o{ SERVICE_ITEM : maintains
    TENANT ||--o{ QUOTE : issues
    CLIENT ||--o{ QUOTE : receives
    QUOTE ||--|{ QUOTE_LINE : snapshots
    QUOTE ||--o| ORDER : confirms
    ORDER ||--o| SOW_DOCUMENT : spawns
    SOW_DOCUMENT ||--o{ COMMERCIAL_CONTRACT : generates
    COMMERCIAL_CONTRACT ||--o{ COMMERCIAL_ANNEX : amends
```

Các khóa duy nhất và ràng buộc chính: `uq_service_items_request`, `uq_quotes_request`, `uq_quote_lines`, `uq_orders_quote`, `uq_contracts_request`, `uq_annexes_number`, `uq_annexes_request`. Các trigger PostgreSQL (`amc_acl.quote_step`, `amc_acl.quote_history_fixed`, `amc_acl.contract_step`, `amc_acl.annex_step`) cố định danh tính, khóa điều khoản ngoài trạng thái `draft`, chặn sửa lại bản ghi đã đóng, phân vai chuyển trạng thái và từ chối mọi nhánh chuyển cấm (`wanted = 'nobody'` trả `42501`, gồm bản vá tiến `004_quote_step_nobody.sql` cho `quote_step()`). Trên SQLite, `app/quote_models.py` và `app/contract_models.py` (`GUARDS`) phản chiếu các luật không cần vai trò; các luật cần vai trò do tầng API và PostgreSQL RLS/trigger giữ.

Lùi lại: dừng ghi trên `/api/tenants/{tenant_id}/commercial/quotes`, `/service-items` và `/contracts`; bảng lịch sử chỉ nhận thêm nên xóa bảng là migration không đảo ngược, thuộc quyền chủ dự án. Bộ PostgreSQL đầy đủ chạy lần gần nhất ở cây `3f627c5` (trước khi mở `AD-58`); nhánh PostgreSQL lab của cả ba tệp thương mại (`test_commercial.py`, `test_quotes.py`, `test_contracts.py`) đã chạy và đạt sau `004_quote_step_nobody.sql`.

## API, giao diện và ma trận quyền

Tiền tố tuyến: `/api/tenants/{tenant_id}/commercial`.

| Chủ thể | Thao tác | Kết quả |
| --- | --- | --- |
| Nhân viên (từ `viewer`) | `GET /service-items`, `GET /quotes`, `GET /quotes/{id}`, `GET /contracts`, `GET /contracts/{id}`, `GET /contracts/{id}/printable` | Đọc toàn bộ biểu giá, báo giá, hợp đồng, phụ lục và bản in trong tenant. |
| Nhân viên viết (từ `editor`) | `POST/PUT /service-items`, `POST/PUT /quotes`, `POST .../send`, `POST .../withdraw`, `POST /orders/{id}/statement` | 201 / 200; 409 nếu sai `base_digest`, sai trạng thái hoặc đua khóa; mỗi thao tác ghi để lại đúng 1 sự kiện audit. |
| Nhân viên viết (từ `editor`) | `POST/PUT /contracts`, `POST .../send`, `POST .../terminate`, `POST .../annexes`, `POST .../annexes/{id}/withdraw` | 201 / 200; 409 nếu SOW chưa ký, hợp đồng không `active` hoặc đua khóa; 422 nếu ngày hiệu lực ngược, sai tiền tệ hoặc làm tổng hiệu lực âm; mỗi thao tác ghi để lại đúng 1 sự kiện audit. |
| Người liên hệ của khách (`client_viewer`) | `GET /quotes`, `POST .../decline`, `POST .../orders`, `GET /contracts`, `GET .../printable`, `POST .../sign`, `POST .../annexes/{id}/sign` | Chỉ thấy báo giá và hợp đồng của khách mình có `state <> 'draft'` và `sent_at IS NOT NULL`. Đặt hàng/từ chối báo giá và ký hợp đồng/phụ lục theo `digest` (idempotent 200 khi gửi lại); không ghi audit nhân viên. |
| Người liên hệ của khách (`client_viewer`) | `GET/POST /service-items`, bản nháp, bản nháp đã rút/chấm dứt khi `sent_at` trống, bản ghi của khách khác | 404 như tài nguyên không tồn tại. |
| Nhân viên trên tuyến của khách | `POST .../orders`, `POST .../decline`, `POST /contracts/{id}/sign`, `POST .../annexes/{id}/sign` | 403 (chỉ người liên hệ của khách được đặt hàng/từ chối/ký). |
| Người của tenant khác | Mọi tuyến | 404, không ghi gì. |

Giao diện nằm ở hai màn hình riêng `#/quotes` (`app/static/quote-desk.js`, `quote-desk.css`) và `#/contracts` (`app/static/contract-desk.js`, `contract-desk.css`), giữ nguyên `#commercial-desk` đã đóng của `AD-07`. Mọi chuỗi hiển thị bằng `textContent`. Hành trình Chromium `tests/browser_quotes.py` và `tests/browser_contracts.py` đi hết bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối.

## Mô hình đe dọa và ranh giới vận hành

Máy chủ tự tính mọi thành tiền, tổng báo giá, tổng hiệu lực hợp đồng, bản in tất định và mã băm SHA-256 (`commercial-quote-order/1` và `commercial-contract-annex/1`); client không gửi giá hay tổng. Thân yêu cầu bật `extra="forbid"` và `str_strip_whitespace=True` (từ chối 422 chuỗi toàn dấu cách hoặc trường lạ trước cơ sở dữ liệu). Mọi tuyến `POST` nhận mã định danh trong thân (`client_id`, `service_item_id`, `sow_id`) đều ghim trong `tests/test_body_identifier_inventory.py`. Các đường ghi của khách (`orders`, `decline`, `sign_contract`, `sign_annex`) và đường thêm phụ lục (`create_annex`) không giữ `FOR UPDATE` trên hàng cha để tránh khóa chờ FK `FOR KEY SHARE` trên PostgreSQL; mọi nhánh `except` đều có phép thử chèn đối thủ qua kết nối thứ hai và đã vượt kiểm tra đột biến (6/6 ở báo giá, 4/4 ở hợp đồng).

Trên PostgreSQL, các chính sách RLS tra vai và `client_scope` từ bảng thành viên, lọc `sent_at IS NOT NULL` cho `client_viewer` trên cả `quotes` và `commercial_contracts`. Bản vá `004_quote_step_nobody.sql` đóng lỗ hổng SQL thô khiến `wanted = 'nobody'` trong `quote_step()` từng để lọt chuyển trạng thái cấm (`ordered` → `draft`).

Ranh giới và phần chưa thuộc phạm vi sandbox: không có hóa đơn, thuế, chiết khấu nhiều cấp, chuyển đổi tiền tệ, cổng thanh toán, thông báo tự động khi có bản mới hay chữ ký số pháp lý. Bốn câu hỏi chờ chủ dự án vẫn mở ở mục 10/11 của sổ: ai có thẩm quyền ký phía agency; các trường pháp lý bắt buộc của SOW/hợp đồng; quy tắc thuế/tiền tệ/chiết khấu; nhà cung cấp chữ ký số.

## Nghiệm thu và bằng chứng

`tests/test_quotes.py` (8 hàm, 14 thu thập) và `tests/test_contracts.py` (7 hàm, 12 thu thập) chạy trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`); `tests/browser_quotes.py` (2 hàm) và `tests/browser_contracts.py` (2 hàm) chạy trên Chromium cục bộ (không thuộc bộ mặc định).

| Điều được chứng minh | Bằng chứng chạy được |
| --- | --- |
| Định dạng tiền, digest và phạm vi SOW / bản in hợp đồng tất định | `tests/test_quotes.py::test_money_digest_and_scope_text_are_written_the_same_way_every_time`, `tests/test_contracts.py::test_digest_and_printable_are_deterministic` |
| Chuỗi nghiệm thu phần một: biểu giá → báo giá → đặt hàng theo digest & PO → lập SOW → ký SOW | `tests/test_quotes.py::test_a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order` |
| Chuỗi nghiệm thu phần hai: SOW đã ký → hợp đồng nháp → sửa theo digest → gửi → khách ký → phụ lục 1 ký & phụ lục 2 rút → bản in ghép phụ lục 1 → chấm dứt | `tests/test_contracts.py::test_full_contract_and_annex_acceptance_chain` |
| Cách ly chéo tenant/khách, ẩn nháp rút/chấm dứt khi `sent_at` trống, SQL thô RLS & trigger (gồm `wanted = 'nobody'`) | `tests/test_quotes.py::test_only_this_tenant_and_this_client_see_change_send_or_order_a_quote`, `test_a_draft_withdrawn_before_sending_stays_hidden_from_the_client_while_a_sent_one_stays_visible`, `tests/test_contracts.py::test_cross_tenant_client_isolation_and_raw_sql_rls` |
| Audit 1 sự kiện mỗi thao tác ghi nhân viên; 0 sự kiện cho khách | `tests/test_quotes.py::test_every_staff_write_leaves_one_audit_event_and_a_client_order_leaves_none`, `tests/test_contracts.py::test_audit_trail_staff_one_event_client_none` |
| Đua ghi đối thủ qua kết nối thứ hai cho mọi nhánh `except` + đột biến 6/6 và 4/4 | `tests/test_quotes.py::test_a_rival_write_between_the_read_and_the_write_is_answered_409_and_keeps_nothing`, `tests/test_contracts.py::test_rival_insertion_on_every_except_branch` |
| Dữ liệu trống / ngày hiệu lực sai bị từ chối 422; cổng khởi động mức 4 | `tests/test_quotes.py::test_a_value_of_spaces_alone_is_an_invalid_body`, `test_startup_refuses_a_partial_quotes_line`, `tests/test_contracts.py::test_blank_and_invalid_dates_refused_422`, `test_startup_refuses_a_partial_quotes_v3_line` |
| Giao diện `#/quotes` và `#/contracts` ở 1440/820/390 px, sáng/tối, bàn phím, vai `viewer`/khách khác/tenant khác cách ly | `tests/browser_quotes.py`, `tests/browser_contracts.py` |

Mức đạt: **`AD-58` đóng ở mức L3 trong lab** (tích hợp đã xác minh cục bộ). Phần còn lại ngoài `AD-58` (hóa đơn, thuế, chữ ký số, thông báo, nghiệm thu L4) giữ mở chờ chủ dự án và các hạng mục riêng.

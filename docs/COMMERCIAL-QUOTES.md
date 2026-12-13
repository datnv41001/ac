# Biểu giá, báo giá và đơn hàng trong sandbox (AD-58, phần một của AGY-03)

Phát triển nội bộ trong sandbox cho phần ngoài tín hiệu nghiệm thu của module thương mại AGY-03, không gọi mạng, không gọi mô hình, không hóa đơn hay thanh toán thật. Phần một đi vào repo ở bốn mốc chính: `4b4d231` (biểu giá dịch vụ, báo giá theo phiên bản dòng, đơn hàng theo digest, thao tác lập SOW từ đơn hàng, migration `001_catalog.sql`), `32daaa7` (phép thử chèn đối thủ cho cả năm nhánh bắt lỗi của đường ghi và hai sửa đổi tối thiểu), `46a3240` (trang `#/quotes` và hành trình Chromium), và lượt 84 (migration `002_withdrawn_draft_hidden.sql` cùng bản sửa lọc `sent_at` cho báo giá nháp bị rút trước khi gửi và tài liệu này). Một mô hình, một phiên viết mã, phép thử và tài liệu này; chưa có đánh giá độc lập. Trạng thái hạng mục `AD-58`: **đang làm (`IN_PROGRESS`)** — phần một đã xác minh trong lab trên SQLite, PostgreSQL lab và Chromium, nhưng chưa đóng `AD-58` ở mức L3 vì phần hợp đồng và phụ lục chưa triển khai.

## Hành trình và trạng thái

Module thương mại đóng trước đó (`AD-07`) dừng ở hợp đồng phạm vi công việc (`SOW`) có các bản đánh số để khách ký. Phần một của `AD-58` nối chặng đứng trước SOW: nhân viên agency duy trì biểu giá dịch vụ dùng chung trong tenant, lập báo giá nháp nhiều dòng chụp tên, đơn vị và đơn giá từ biểu giá tại thời điểm lập/sửa, gửi cho người liên hệ của khách, để khách từ chối hoặc đặt hàng kèm mã bản (digest) và số đơn đặt hàng (PO) không bắt buộc; từ đơn hàng đã xác nhận, nhân viên lập SOW bản 1 trên đường đã đóng của `AD-07` với đúng một thao tác lặp lại không nhân đôi (khóa yêu cầu `order:<order_id>`), rồi khách ký SOW trên `#/commercial`. Đổi đơn giá trong biểu giá không làm đổi bất kỳ báo giá nào đã lập hay đã gửi.

| Đối tượng | Chuyển trạng thái |
| --- | --- |
| Mục biểu giá (`service_items`) | Nhân viên từ vai `editor` lập (khóa yêu cầu idempotent theo tenant/tác giả) và cập nhật tên, mô tả, đơn vị, đơn giá (đơn vị nhỏ nguyên dương), tiền tệ 3 chữ in hoa, cờ `active`. Mục ngừng hoạt động (`active=false`) không được chọn vào báo giá mới hay bản sửa mới. |
| Báo giá (`quotes`) | `draft` → `sent` (nhân viên từ vai `editor`; đòi tối thiểu hai dòng và tổng/phạm vi nằm trong trần của SOW `AD-07`); `draft` → `withdrawn` (nhân viên; giữ `sent_at` trống nên ẩn hoàn toàn với khách); `sent` → `withdrawn` (nhân viên; giữ `sent_at` nên khách vẫn thấy đã bị rút nhưng không đặt được); `sent` → `ordered` hoặc `declined` (chỉ người liên hệ của khách sở hữu báo giá đó). Báo giá đã gửi không bao giờ sửa: muốn đổi phải rút và lập báo giá mới. |
| Dòng báo giá (`quote_lines`) | Chỉ nhận thêm theo `(quote_id, version, position)`. Mỗi lần sửa báo giá nháp tăng `line_version` và ghi bộ dòng mới; các phiên bản cũ giữ nguyên. |
| Đơn hàng (`orders`) | Chỉ nhận thêm; tối đa một đơn hàng cho mỗi báo giá (`uq_orders_quote`). Yêu cầu gửi lại cùng `digest`, cùng người đặt và cùng `po_reference` trả về 200 cùng bản ghi cũ; gửi khác hoặc trên báo giá không ở trạng thái `sent` bị từ chối 409. |
| SOW từ đơn hàng | Nhân viên từ vai `editor` gọi `POST /orders/{order_id}/statement`: lần đầu trả 201 và lập SOW bản 1 trên bảng của `AD-07` với `request_key = "order:" + order_id`; gọi lại trả 200 cùng SOW đó. |

## Lưu trữ và nâng cấp

Bốn bảng nằm trên một dòng migration độc lập có bảng phiên bản riêng `amc_acl.quote_versions` (mức 2 sau `001_catalog.sql` và `002_withdrawn_draft_hidden.sql`); lược đồ lõi giữ nguyên 27. `migrations/apply.py` cài tuần tự mức 1 rồi mức 2, và cổng khởi động `app/database.py` (qua `migrations/quotes_contract.py`) từ chối khởi động nếu bảng phiên bản thiếu hoặc không đúng `[1, 2]`. Cả bốn bảng đều bật `ENABLE` và `FORCE ROW LEVEL SECURITY`; vai `amc_runtime` không có quyền `DELETE` trên bảng nào và không có quyền `UPDATE` trên `quote_lines` hay `orders`.

```mermaid
erDiagram
    TENANT ||--o{ SERVICE_ITEM : maintains
    TENANT ||--o{ QUOTE : issues
    CLIENT ||--o{ QUOTE : receives
    QUOTE ||--|{ QUOTE_LINE : snapshots
    QUOTE ||--o| ORDER : confirms
    ORDER ||--o| SOW_DOCUMENT : spawns
```

Các khóa duy nhất và ràng buộc chính: `uq_service_items_request`, `uq_quotes_request`, `uq_quote_lines`, `uq_orders_quote`; các kiểm `service_items_price`, `quotes_state`, `quotes_digest`, `quote_lines_amount`, `orders_digest`, `orders_reference`. Trigger PostgreSQL `amc_acl.quote_step()` kiểm soát cố định danh tính, chỉ cho sửa điều khoản khi ở `draft`, cấm sửa lại báo giá đã đóng, phân vai chuyển trạng thái và bắt buộc `sent_at` / `closed_at`; `amc_acl.quote_history_fixed()` chặn `UPDATE`/`DELETE` trên dòng báo giá và đơn hàng. Trên SQLite, `app/quote_models.py` (`GUARDS`) phản chiếu các luật không cần vai trò (danh tính cố định, điều khoản chỉ đổi khi `draft`, bảng chuyển trạng thái, `quote_closed_kept`, dòng và đơn hàng chỉ nhận thêm); các luật cần vai trò do tầng API và PostgreSQL RLS/trigger giữ.

Lùi lại: dừng ghi trên `/api/tenants/{tenant_id}/commercial/quotes` và `/service-items`; dữ liệu `quote_lines` và `orders` chỉ nhận thêm nên xóa bảng là migration không đảo ngược, thuộc quyền chủ dự án. Bộ PostgreSQL đầy đủ chưa chạy lại sau khi cài dòng migration này (lần gần nhất ở cây `3f627c5`).

## API, giao diện và ma trận quyền

Tiền tố tuyến: `/api/tenants/{tenant_id}/commercial`.

| Chủ thể | Thao tác | Kết quả |
| --- | --- | --- |
| Nhân viên (từ `viewer`) | `GET /service-items`, `GET /quotes`, `GET /quotes/{quote_id}` | Đọc toàn bộ biểu giá và báo giá (kể cả nháp) trong tenant. |
| Nhân viên viết (từ `editor`) | `POST /service-items`, `PUT /service-items/{item_id}` | 201 / 200; 409 nếu trùng `request_key` khác thân; audit `commercial.service_created` / `commercial.service_changed`. |
| Nhân viên viết (từ `editor`) | `POST /quotes`, `PUT /quotes/{quote_id}` (kèm `base_digest`), `POST .../send`, `POST .../withdraw`, `POST /orders/{order_id}/statement` | 201 / 200; 409 nếu sai `base_digest`, sai trạng thái hoặc đua khóa; 422 nếu dưới 2 dòng khi gửi hoặc quá trần SOW; mỗi thao tác ghi để lại một sự kiện audit. |
| Người liên hệ của khách (`client_viewer`) | `GET /quotes`, `GET /quotes/{quote_id}`, `POST .../decline`, `POST .../orders` | Chỉ thấy báo giá của khách mình có `state <> 'draft'` và `sent_at IS NOT NULL`. Từ chối (200) hoặc đặt hàng theo digest kèm PO tùy chọn (201, gửi lại cùng thân trả 200); không ghi audit nhân viên. |
| Người liên hệ của khách (`client_viewer`) | `GET/POST /service-items`, báo giá nháp hoặc báo giá nháp bị rút trước khi gửi, báo giá của khách khác | 404 như tài nguyên không tồn tại. |
| Nhân viên trên `/orders` hoặc `/decline` | `POST /quotes/{quote_id}/orders`, `POST /quotes/{quote_id}/decline` | 403 (chỉ người liên hệ của khách được đặt hàng/từ chối). |
| Người của tenant khác | Mọi tuyến | 404, không ghi gì. |

Giao diện «Biểu giá và báo giá» nằm ở màn hình riêng `#/quotes` (`app/static/quote-desk.js`, `quote-desk.css`), giữ nguyên `#commercial-desk` đã đóng của `AD-07`: nhân viên từ vai `editor` lập/sửa biểu giá, lập/sửa/gửi/rút báo giá, lập SOW từ đơn hàng và mở liên kết sang `#/commercial`; nhân viên `viewer` chỉ đọc; người liên hệ khách ẩn hẳn cột biểu giá và không gọi `/service-items`. Mọi chuỗi hiển thị bằng `textContent`. Hành trình Chromium `tests/browser_quotes.py` đi hết bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối.

## Mô hình đe dọa và ranh giới vận hành

Máy chủ tự tính mọi thành tiền, tổng tiền và mã băm SHA-256 (`commercial-quote-order/1`) trên JSON chuẩn hóa gồm tenant, khách, tiêu đề, ghi chú, tiền tệ và toàn bộ dòng đã định giá; client không gửi giá hay tổng. Thân yêu cầu bật `extra="forbid"` và `str_strip_whitespace=True` nên chuỗi toàn dấu cách hay trường lạ bị từ chối 422 trước khi chạm cơ sở dữ liệu. Nhân viên dùng khóa hàng `FOR UPDATE` trên PostgreSQL khi sửa/gửi/rút/lập SOW; người liên hệ khách không khóa hàng cha mà dựa vào trigger `quote_step()` và khóa duy nhất `uq_orders_quote`.

Trên PostgreSQL, các chính sách RLS (`service_read`, `service_add`, `service_change`, `quote_read`, `quote_add`, `quote_change`, `quote_answer`, `quote_line_read`, `quote_line_add`, `order_read`, `order_add`) tra vai và `client_scope` từ bảng thành viên, không tin trường trong thân. Phiên bản 2 (`002_withdrawn_draft_hidden.sql`) siết `quote_read` thêm `sent_at IS NOT NULL` cho `client_viewer` sau khi ảnh chụp 390 px ở lượt 83 phát hiện báo giá nháp bị rút trước khi gửi vẫn lộ sang danh sách khách.

Ranh giới và phần chưa thuộc phạm vi sandbox: không có hóa đơn, thuế, chiết khấu nhiều cấp, chuyển đổi tiền tệ, cổng thanh toán hay chữ ký số pháp lý (bốn câu hỏi chờ chủ dự án ở dòng «Chờ chủ dự án» và trường 15 của phiếu `AD-58`: ai có thẩm quyền ký phía agency; các trường pháp lý của SOW; quy tắc thuế/tiền tệ/chiết khấu; nhà cung cấp chữ ký số). Phần hợp đồng và phụ lục của `AD-58` chưa làm.

## Nghiệm thu và việc kế

`tests/test_quotes.py` có tám hàm kiểm thử chạy trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`); `tests/browser_quotes.py` có hai hàm hành trình Chromium chạy trên SQLite cục bộ dùng một lần (không thuộc bộ mặc định).

| Điều được chứng minh | Bằng chứng chạy được |
| --- | --- |
| Định dạng tiền, digest và văn bản phạm vi SOW tất định | `tests/test_quotes.py::test_money_digest_and_scope_text_are_written_the_same_way_every_time` |
| Chuỗi nghiệm thu phần một: biểu giá → báo giá 2 dòng → sửa theo digest → gửi → đổi giá biểu giá không đổi báo giá đã gửi → đặt hàng kèm digest & PO → lập SOW từ đơn hàng (idempotent) → ký SOW `AD-07` | `tests/test_quotes.py::test_a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order` |
| Cách ly chéo tenant, chéo khách, vai chỉ đọc, mục biểu giá của tenant khác, SQL thô trên PostgreSQL (RLS + trigger) | `tests/test_quotes.py::test_only_this_tenant_and_this_client_see_change_send_or_order_a_quote` |
| Mỗi thao tác ghi nhân viên để lại đúng 1 sự kiện audit; thao tác của khách để lại 0 | `tests/test_quotes.py::test_every_staff_write_leaves_one_audit_event_and_a_client_order_leaves_none` |
| Đua ghi đối thủ qua kết nối khác cho cả năm nhánh bắt lỗi (409/422, không ghi dư) + 6 đột biến bị bắt | `tests/test_quotes.py::test_a_rival_write_between_the_read_and_the_write_is_answered_409_and_keeps_nothing` |
| Chuỗi toàn dấu cách bị từ chối 422 trước cơ sở dữ liệu | `tests/test_quotes.py::test_a_value_of_spaces_alone_is_an_invalid_body` |
| Báo giá nháp rút trước khi gửi ẩn với khách ở cả API và SQL thô RLS; báo giá đã gửi rồi rút vẫn hiện và từ chối đặt hàng 409 | `tests/test_quotes.py::test_a_draft_withdrawn_before_sending_stays_hidden_from_the_client_while_a_sent_one_stays_visible` |
| Cổng khởi động từ chối dòng migration cài thiếu/sai phiên bản (chỉ PostgreSQL) | `tests/test_quotes.py::test_startup_refuses_a_partial_quotes_line` |
| Giao diện `#/quotes`: nhân viên lập/sửa biểu giá, báo giá, gửi, rút, lập SOW mở `#/commercial`; khách từ chối/đặt hàng theo digest & PO; 1440/820/390 px sáng/tối bằng bàn phím | `tests/browser_quotes.py::test_staff_manage_catalog_quotes_and_sow_while_client_orders_or_declines_from_keyboard` |
| Giao diện `#/quotes`: `viewer` chỉ đọc; khách khác và tenant khác cách ly | `tests/browser_quotes.py::test_viewer_reads_only_and_other_client_or_tenant_reads_nothing_of_the_first` |

Mức đạt hiện tại: phần một của `AD-58` đã xác minh trong lab (SQLite, PostgreSQL lab và Chromium cục bộ); hạng mục `AD-58` vẫn `IN_PROGRESS` (chưa đóng ở L3). Việc kế: (1) mở rộng phiếu `AD-58` ở trường 6, 8 và 10 trước khi viết mã cho hợp đồng và phụ lục (không tự quyết các câu hỏi thuộc chủ dự án); (2) triển khai, kiểm thử SQLite/PostgreSQL lab và giao diện phần hợp đồng và phụ lục; (3) rà đủ tiêu chí trường 10, cập nhật dòng AGY-03 của `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, viết «Thách thức dành cho người phản biện» và đóng `AD-58` ở mức L3 trong lab.

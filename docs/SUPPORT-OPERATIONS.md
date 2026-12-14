# Trung tâm trợ giúp, phiếu hỗ trợ và cờ tính năng trong sandbox (AD-57, phần ngoài tín hiệu nghiệm thu của SAA-09)

Phát triển nội bộ trong sandbox cho phần ngoài tín hiệu nghiệm thu của module hỗ trợ SAA-09, nối tiếp sự cố đã có ở mục `AD-06` (`app/support_desk.py`, trang `#/support`). Không gọi mạng, không gọi mô hình, không gửi email hay phiếu hỗ trợ thật. Hạng mục `AD-57` gồm ba phần trên dòng migration của hỗ trợ (`migrations/support_desk/`, bảng phiên bản `amc_acl.support_versions` mức 3):
- **Phần một (`7ec5e98`):** trung tâm trợ giúp (bài viết nháp, xuất bản, lưu trữ), phiếu hỗ trợ với trả lời đánh số, ghi chú riêng của nhân viên và leo thang lên sự cố; migration `002_help_tickets.sql`.
- **Phần hai (`5058d5b`):** cờ tính năng theo tenant với lý do bắt buộc và lịch sử chỉ thêm; migration `003_feature_flags.sql`.
- **Phần ba (`e13a8cf`):** trang `#/support-ops` (`app/static/support-ops.js`, `app/static/support-ops.css`) và hành trình Chromium.

Một mô hình, một phiên viết mã, phép thử và tài liệu này; chưa có đánh giá độc lập hay nghiệm thu nghiệp vụ từ người dùng thật. **Mức đạt của `AD-57`: L3 trong lab** (tích hợp đã xác minh trên SQLite, PostgreSQL lab và Chromium cục bộ; chưa chạy trên hosted CI; chưa có nghiệm thu L4, chưa bật production).

## Hành trình và trạng thái

Nhân viên viết bài trợ giúp theo chuyên mục, đổi `audience` giữa `client_visible` và `staff_only`, đưa từ nháp lên xuất bản rồi lưu trữ; người liên hệ của khách chỉ đọc bài đã xuất bản và đang hiện với khách. Người liên hệ của khách mở phiếu hỗ trợ cho khách của mình; nhân viên mở được cho khách bất kỳ trong tenant. Nhân viên giao người phụ trách, bắt đầu, trả lời công khai hoặc bằng ghi chú `staff_only` mà khách không thấy, giải quyết; khách trả lời công khai và mở lại phiếu đã giải quyết mà vẫn còn lỗi; nhân viên đóng phiếu hoặc leo thang phiếu chưa đóng thành một sự cố của `AD-06` (lặp lại cùng một yêu cầu không lập sự cố thứ hai). Quản trị viên lập cờ tính năng và đảo trạng thái kèm lý do; mỗi thay đổi thêm một dòng lịch sử.

| Đối tượng | Chuyển trạng thái |
|---|---|
| Bài trợ giúp (`support_articles.state`) | `draft` → `published` (đặt `published_at`); `draft` hoặc `published` → `archived` (đặt `archived_at`, giữ `published_at`); `archived` là trạng thái cuối. Mỗi lần ghi tăng `version` đúng một. |
| Phiếu hỗ trợ (`support_tickets.status`) | `open` → `in_progress` hoặc `resolved`; `in_progress` → `resolved`; `resolved` → `in_progress` (mở lại, nhân viên hoặc người liên hệ của khách) hoặc `closed` (trạng thái cuối). Chuyển trạng thái khác bị từ chối ở câu lệnh SQL thô. `resolved_at` và `closed_at` chỉ đổi khi đổi trạng thái; sửa phiếu tại chỗ (gán người) chỉ dành cho nhân viên. |
| Trả lời (`support_ticket_replies`) | Chỉ thêm: `seq` tăng trong mỗi phiếu, `visibility` là `public` hoặc `staff_only`; sửa và xóa bị từ chối. |
| Cờ tính năng (`support_feature_flags`) | `flag_key` duy nhất trong tenant; đảo `enabled` tăng `version` đúng một; mỗi thay đổi thêm một dòng `support_feature_flag_events` mang `reason`. |

## Lưu trữ và nâng cấp

Dòng migration riêng `migrations/support_desk/` với bảng phiên bản `amc_acl.support_versions`: `001_incidents.sql` của `AD-06` (mức 1), `002_help_tickets.sql` (mức 2), `003_feature_flags.sql` (mức 3); schema lõi không đổi. `migrations/apply.py` áp `002` khi dòng đang ở `[(1,)]` và `003` khi đang ở `[(1,), (2,)]`; `migrations/support_contract.py` chỉ cho API khởi động khi dòng đã cài đúng bằng `[1, 2, 3]`.

```mermaid
erDiagram
    clients ||--o{ support_tickets : "client_id"
    support_incidents ||--o{ support_tickets : "escalated_incident_id"
    support_tickets ||--|{ support_ticket_replies : "ticket_id"
    support_feature_flags ||--|{ support_feature_flag_events : "flag_id"
```

Năm bảng của `AD-57` bật RLS ở chế độ FORCE. Vai chạy ứng dụng `amc_runtime` bị thu hồi mọi quyền rồi chỉ nhận `SELECT, INSERT`; `UPDATE` giới hạn ở cột được liệt kê của `support_articles`, `support_tickets` (chỉ `assignee_id`, `status`, `escalated_incident_id`, ba cột thời gian) và `support_feature_flags`; `support_ticket_replies` và `support_feature_flag_events` không có `UPDATE`; không bảng nào có `DELETE`. Mười bốn chính sách (`article_read`, `article_add`, `article_change`, `ticket_read`, `ticket_add`, `ticket_change_staff`, `ticket_reopen_client`, `ticket_reply_read`, `ticket_reply_add`, `feature_flag_read`, `feature_flag_add`, `feature_flag_change`, `feature_flag_event_read`, `feature_flag_event_add`) và năm trigger (`support_article_step`, `support_ticket_step`, `support_ticket_reply_fixed`, `support_feature_flag_step`, `support_feature_flag_event_fixed`) trong schema `amc_acl` giữ các luật không phụ thuộc vai. Các khóa duy nhất: `uq_support_articles_tenant_id`, `uq_support_articles_slug`, `uq_support_tickets_tenant_id`, `uq_support_tickets_request`, `uq_support_ticket_replies_seq`, `uq_support_ticket_replies_request`, `uq_support_feature_flags_tenant_id`, `uq_support_feature_flags_key`, `uq_support_feature_flag_events_seq`. Các luật không phụ thuộc vai có bản phản chiếu cho SQLite trong `app/support_ops_models.py` và `app/support_flags_models.py`.

**Lùi.** Dừng ghi; lịch sử cờ và trả lời không có đường `UPDATE` hay `DELETE` cho vai ứng dụng. Xóa bảng là migration không đảo ngược: chỉ chủ dự án quyết.

**Sàn PostgreSQL.** Bộ mặc định chạy trọn trên PostgreSQL lab lần cuối ở `3f627c5`, trước `AD-58` và `AD-57`; sau đó chỉ nhánh lab của các tệp bị đụng được chạy (ba tệp hỗ trợ: 26 passed ở lượt 89; `tests/test_webhooks.py`: 11 passed, 2 skipped ở lượt 90).

## API, giao diện và ma trận quyền

Tiền tố `/api/tenants/{tenant_id}/support`: `GET`, `POST /articles`; `GET`, `PUT /articles/{article_id}`; `POST /articles/{article_id}/publish`, `/archive`; `GET`, `POST /tickets`; `GET /tickets/{ticket_id}`; `POST /tickets/{ticket_id}/assign`, `/replies`, `/start`, `/resolve`, `/reopen`, `/close`, `/escalate`. Tiền tố `/api/tenants/{tenant_id}/support/feature-flags`: `GET`, `POST` (gốc) và `GET`, `PUT /{flag_id}`. Thân yêu cầu cấm trường lạ và coi chuỗi chỉ toàn khoảng trống là không hợp lệ (422). Lập phiếu, trả lời và leo thang nhận `request_key`: cùng khóa và cùng nội dung trả lại bản ghi có sẵn, cùng khóa mà khác nội dung bị từ chối.

| Chủ thể | Thao tác | Kết quả |
|---|---|---|
| `viewer` | Đọc bài, phiếu, trả lời (kể cả `staff_only`) và cờ tính năng | 200 |
| `viewer` | Lập, sửa, xuất bản, lưu trữ bài; giao, bắt đầu, giải quyết, đóng, leo thang phiếu | 404 (vai thấp hơn mức yêu cầu bị trả 404, không lộ tenant tồn tại) |
| `viewer` | Lập phiếu, trả lời, mở lại | 403 (`Viewers cannot open support tickets`, `Viewers cannot reply to support tickets`, `Viewers cannot reopen support tickets`) |
| `editor`, `admin`, `owner` | Lập, sửa, xuất bản, lưu trữ bài | 201/200; 409 khi sai thứ tự (`Only a draft article can be published`, `The article is already archived`, `An archived article is final`) |
| `editor`, `admin`, `owner` | Giao, bắt đầu, giải quyết, đóng, leo thang phiếu | 200/201; 409 (`Only an open ticket can be started`, `Only an open or in-progress ticket can be resolved`, `Only a resolved ticket can be closed`, `A closed ticket cannot be escalated`, `A closed ticket is final`) |
| `editor`, `admin`, `owner` | Trả lời `public` hoặc `staff_only` | 201 |
| Người liên hệ của khách (`client_viewer`) | Đọc bài `published` và `client_visible`; đọc phiếu của khách mình | 200 |
| Người liên hệ của khách | Lập phiếu cho khách mình, trả lời `public`, mở lại phiếu `resolved` của khách mình | 201, 201 và 200; trả lời `staff_only` bị 403 (`Client contacts can only post public replies`) |
| Người liên hệ của khách | Bài `draft`, `archived`, `staff_only`; ghi chú `staff_only`; phiếu của khách khác; phiếu mở cho «không ai» | Không có trong danh sách; 404 với mã trực tiếp |
| Người liên hệ của khách | Sửa bài; giao, bắt đầu, giải quyết, đóng, leo thang phiếu | 404 |
| Người liên hệ của khách | Đọc hoặc đổi cờ tính năng | 404 |
| `admin`, `owner` | Lập cờ; đảo `enabled` kèm `reason` và `expected_version` | 201/200; 409 (`A feature flag with this key already exists`, `The feature flag changed since it was read; read it again`) |
| Thành viên của tenant khác | Mọi tuyến | 404 |

Giao diện: trang `#/support-ops` có ba thẻ «Bài trợ giúp», «Phiếu hỗ trợ», «Cờ tính năng» (thẻ cờ không hiện với người liên hệ của khách), dùng `textContent`, đi bằng bàn phím, kiểm ở 1440 px, 820 px và 390 px, sáng và tối; trang `#/support` của `AD-06` không đổi. Mỗi thao tác ghi của nhân viên để lại một sự kiện audit (`support.article_created`, `support.article_updated`, `support.article_published`, `support.article_archived`, `support.ticket_created`, `support.ticket_assigned`, `support.ticket_replied`, `support.ticket_started`, `support.ticket_resolved`, `support.ticket_reopened`, `support.ticket_closed`, `support.ticket_escalated`, `support.feature_flag_created`, `support.feature_flag_updated`); thao tác của người liên hệ của khách không để lại sự kiện.

## Mô hình đe dọa và ranh giới vận hành

- **Đọc chéo tenant, chéo khách.** Chính sách đọc buộc `tenant_id`; người liên hệ của khách chỉ thấy phiếu có `client_id` trùng phạm vi của chính mình (so sánh `IS NOT DISTINCT FROM`), nên phiếu mở cho «không ai» vô hình với mọi khách; ghi chú `staff_only` bị giấu ở cả API và RLS.
- **Ghi thật bằng SQL thô.** Trigger giữ tenant, khóa, người tạo; phiên bản phải tăng đúng một; trạng thái cuối không mở lại; người không phải nhân viên không đổi bài hay phiếu; hợp lệ kể cả khi `wanted = 'nobody'`. Phép thử đột biến: phần một 7 biến thể, 6 bị bắt, 1 do mệnh đề chuyển trạng thái giữ; phần hai 4/4.
- **Đua ghi và nhập xấu.** Mỗi nhánh `except` có phép thử ghi đối thủ; phiếu và trả lời có `request_digest` với khóa yêu cầu duy nhất; cơ thể yêu cầu từ chối trường lạ; 38 cột `varchar` của hai phần đo theo giá trị dài nhất (27 và 11).
- **Đánh giá chủ quan của chính người viết.** Một mô hình, một phiên; phép đột biến và hành trình trình bày chưa có người thứ hai kiểm lại.

Ranh giới còn mở (không chặn phần sandbox): cờ tính năng mới là cấu hình được lưu theo tenant, chưa có mã sản phẩm nào đọc một cờ; ô «Nhân viên phụ trách» chỉ liệt kê người đã xuất hiện trong các phiếu đang tải vì chưa có API danh sách thành viên; thông báo quá hạn và kênh gửi cảnh báo quá hạn, cấu hình model và chọn nhà cung cấp ngoài (XD-02), chính sách kết nối connector ngoài và lưu bí mật OAuth, bảng giá nội bộ và biên lợi nhuận thương mại, phạm vi bảng điều khiển `/operator/*` chưa làm.

Câu hỏi chờ chủ dự án: mức SLA cam kết theo gói; ai được xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên; các điểm chưa làm ở trên. Ghi chú nhỏ: docstring của `app/support_ops_models.py` ghi tên trigger `support_reply_fixed` trong khi tên thật là `support_ticket_reply_fixed` (chưa sửa để không đổi fingerprint runtime ở lượt đóng).

## Nghiệm thu và bằng chứng

`tests/test_support_ops.py`, `tests/test_support_flags.py` (API, RLS, trigger, đua ghi, cổng khởi động); `tests/browser_support_ops.py` (Chromium); `tests/test_support_desk.py` (sự cố, được sửa ở hai phần để giữ cổng phiên bản). Các phép thử PostgreSQL cần lab `amc-auto-pg`; chạy `--tb=short` để traceback không in bí mật của fixture.

| Điều được chứng minh | Bằng chứng chạy được |
|---|---|
| Trung tâm trợ giúp: nháp → xuất bản → lưu trữ, bài `staff_only` và phiếu đã lưu trữ không lộ cho khách | `tests/test_support_ops.py::test_help_center_draft_publish_archive_and_client_visibility` |
| Vòng đời phiếu: ghi chú `staff_only`, mở lại, đóng, leo thang lên sự cố `AD-06` | `tests/test_support_ops.py::test_support_ticket_lifecycle_internal_notes_reopen_close_and_escalation` |
| Cách ly liên tenant, liên khách và luật RLS, trigger dưới SQL thô | `tests/test_support_ops.py::test_cross_tenant_and_cross_client_isolation_and_raw_sql_rls_and_triggers`, `tests/test_support_flags.py::test_feature_flag_cross_tenant_and_client_isolation_and_raw_sql_rls` |
| Một sự kiện audit cho mỗi thao tác ghi của nhân viên, không có cho thao tác của khách | `tests/test_support_ops.py::test_audit_trail_leaves_one_event_per_staff_write_and_none_for_client_writes` |
| Ghi đối thủ ở mọi nhánh `except` và guard SQLite (phần một: đột biến 6/7, 1 do mệnh đề chuyển trạng thái giữ; phần hai 4/4) | `tests/test_support_ops.py::test_rival_insertions_and_sqlite_guards_on_every_except_branch`, `tests/test_support_flags.py::test_feature_flag_rival_writes_and_sqlite_guards` |
| Vai, phiên bản tăng một và lịch sử của cờ tính năng | `tests/test_support_flags.py::test_feature_flag_lifecycle_roles_versioning_and_audit` |
| API không khởi động khi dòng hỗ trợ cài thiếu hoặc thừa | `tests/test_support_ops.py::test_startup_refuses_a_partial_support_desk_v2_line`, `tests/test_support_flags.py::test_startup_refuses_a_partial_support_desk_v3_line` |
| Trang `#/support-ops` ở 1440/820/390 px, sáng/tối, bằng bàn phím; khách khác và tenant khác không đọc được gì của người thứ nhất | `tests/browser_support_ops.py` |

Sàn đã ghi: bộ mặc định ở `9f537d1` (sau mã giao diện `e13a8cf`) chạy 1189 collected, 737 passed, 452 skipped, 43 subtests; hành trình Chromium 2 passed; 30 ảnh chụp, 30 số đo tương phản (nhỏ nhất 6.923), các bước mất 94 đến 156 ms. Bộ mặc định không chứa các hành trình Chromium và không chạy trên CI.

Mức đạt: **`AD-57` đóng ở mức L3 trong lab** (tích hợp đã xác minh cục bộ). Phần còn lại của SAA-09 ngoài `AD-06` và `AD-57` (thông báo quá hạn, cấu hình model, connector, giá nội bộ, nghiệm thu L4) giữ mở chờ chủ dự án và các hạng mục riêng.

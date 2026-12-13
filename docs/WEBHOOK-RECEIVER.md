# Bộ nhận webhook trong sandbox (AD-56)

Phát triển nội bộ, chỉ với một nhà cung cấp thử, không gọi mạng, không gọi mô hình. Mã vào repo ở hai commit: `6818319` (bộ nhận, dòng migration, API quản lý, phép thử) và `9fa285f` (trang cho nhân viên, hành trình Chromium), cùng hai sửa đổi nhỏ của bộ nhận ở lượt đóng (ghi ở lưu trữ phần E của hạng mục): dấu giờ của sự kiện tăng dần theo điểm nhận, để thứ tự tới được giữ cả khi đồng hồ đứng yên; nhánh «cùng một sự kiện tới hai lần đồng thời» trả về kết quả của lần thắng trên PostgreSQL thay vì lỗi 500. Một mô hình, một phiên viết mã, phép thử và tài liệu này; chưa có đánh giá độc lập. Mức đạt: L3 trong lab cho phần sandbox (tích hợp đã xác minh trong lab bằng pytest trên SQLite và PostgreSQL lab, và bằng hành trình trình duyệt); không phải nghiệm thu nghiệp vụ, chưa có nhà cung cấp thật.

## Hành trình và trạng thái

Trước hạng mục này không có điểm cuối nào nhận kết quả từ nhà cung cấp: điều lệ (`docs/PRODUCT_SPEC_V1.md`) ghi tuyến `POST /v1/webhooks/<provider>` có xác minh chữ ký, và cổng GA đòi «webhook signature checks and strict event idempotency». Nay mỗi tenant lập được điểm nhận cho một nhà cung cấp. Chủ agency lập điểm nhận và nhận bí mật ký đúng một lần. Nhà cung cấp gửi mỗi kết quả tới `POST /api/webhooks/{provider}` kèm ba đầu đề. Một lần gửi hợp lệ ghi đúng một sự kiện và đúng một hiệu ứng; gửi lại trả về kết quả của lần đầu; một lần gửi bị từ chối không ghi gì. Hai lần gửi của cùng một sự kiện tới gần nhau thì khóa duy nhất giữ một dòng và lần thua cuộc nhận kết quả của lần thắng. Nhân viên đọc điểm nhận và sự kiện ở trang «Điểm nhận webhook và sự kiện».

| Đối tượng | Chuyển trạng thái |
| --- | --- |
| Điểm nhận (`webhook_endpoints`) | Không có → đang nhận: chỉ chủ agency (`owner`) của tenant lập; bí mật sinh từ 32 byte ngẫu nhiên và chỉ hiện ở phản hồi của lần lập. Đang nhận → đã thu hồi: chỉ chủ agency, một lần; trigger `amc_acl.webhook_endpoint_transition()` giữ các cột còn lại và nhận đúng một lần thu hồi. |
| Sự kiện (`webhook_events`) | Không có → đã nhận: chỉ bộ nhận ký ghi; một dòng cho mỗi cặp (điểm nhận, mã sự kiện của nhà cung cấp); chỉ nhận thêm. |
| Hiệu ứng (`webhook_effects`) | Không có → đã ghi: đúng một dòng cho mỗi sự kiện (khóa duy nhất theo sự kiện); chỉ nhận thêm. Bốn loại: `spend` (chi tiêu quảng cáo), `post` (đăng bài), `mail` (thư), `invoice` (hóa đơn). |
| Một lần gửi của nhà cung cấp | Lần đầu: 201 cùng kết quả xử lý. Gửi lại cùng mã và cùng digest của thân: 200 cùng kết quả của lần đầu, không thêm dòng. Mã cũ với digest khác: 409, không ghi gì. Thiếu đầu đề, chữ ký sai, dấu giờ lệch quá năm phút, điểm nhận đã thu hồi hoặc không thuộc nhà cung cấp đó: 401, không ghi gì. Thân thiếu trường, sai kiểu hay thừa trường: 422, không ghi gì. |

## Lưu trữ và nâng cấp

Ba bảng thuộc một dòng migration riêng, `migrations/webhooks/001_receiver.sql`, có bảng phiên bản riêng `amc_acl.webhook_versions` ở mức 1; `migrations/apply.py` cài dòng này, và cổng khởi động trong `app/database.py` từ chối khởi động khi dòng còn thiếu hoặc ở mức khác. Số lược đồ chung giữ nguyên 27. Ba bảng đều bật RLS và buộc RLS; vai runtime chỉ được `SELECT` và `INSERT` trên ba bảng, cộng `UPDATE` của hai cột `revoked_at` và `revoked_by` trên bảng điểm nhận; không có `DELETE`, không có `UPDATE` trên sự kiện và hiệu ứng.

```mermaid
erDiagram
    TENANT ||--o{ WEBHOOK_ENDPOINT : has
    WEBHOOK_ENDPOINT ||--o{ WEBHOOK_EVENT : receives
    WEBHOOK_EVENT ||--o| WEBHOOK_EFFECT : causes
```

Các khóa duy nhất: `uq_webhook_endpoints_tenant_id` (tenant, id), `uq_webhook_events_tenant_id` (tenant, id), `uq_webhook_events_provider_event` (điểm nhận, mã sự kiện của nhà cung cấp), `uq_webhook_effects_tenant_id` (tenant, id), `uq_webhook_effects_event` (sự kiện). Các kiểm: `webhook_provider`, `webhook_secret`, `webhook_revoked`, `webhook_event_kind`, `webhook_event_external`, `webhook_effect_kind`, `webhook_effect_amount`, `webhook_effect_currency`. Trên SQLite, các bộ giữ tương ứng được cài trong `app/webhook_models.py`; SQLite không có chính sách dòng, nên các phép thử về chính sách chỉ có nghĩa trên PostgreSQL lab.

Lùi lại: dừng ghi, thu hồi mọi điểm nhận đang nhận. Các bảng chỉ nhận thêm; xóa chúng là mất sổ ghi hiệu ứng, một migration như vậy không đảo ngược được và thuộc chủ dự án. Bộ đầy đủ có PostgreSQL chưa chạy lại sau khi cài dòng migration này (lần gần nhất trên cây `3f627c5`, trước module này).

## API, giao diện và ma trận quyền

| Chủ thể | Thao tác | Kết quả |
| --- | --- | --- |
| Chủ agency | `POST /api/tenants/{tenant_id}/webhooks/endpoints` với `provider` | 201; phản hồi giữ bí mật ký, chỉ lần này; một sự kiện audit `webhook.endpoint_created`. |
| Chủ agency | `POST /api/tenants/{tenant_id}/webhooks/endpoints/{endpoint_id}/revoke` | 200 cùng điểm nhận đã thu hồi; 409 nếu đã thu hồi; một sự kiện audit `webhook.endpoint_revoked`. |
| Nhân viên của tenant (từ `viewer`) | `GET /api/tenants/{tenant_id}/webhooks/endpoints`, `GET /api/tenants/{tenant_id}/webhooks/events` | Danh sách của tenant; không bao giờ có bí mật ký. |
| Người của tenant khác, người liên hệ của khách | Bốn thao tác trên | 404, như một tài nguyên không tồn tại. |
| Nhà cung cấp (không có phiên) | `POST /api/webhooks/{provider}` với ba đầu đề `X-AMC-Webhook-Endpoint`, `X-AMC-Webhook-Timestamp`, `X-AMC-Webhook-Signature` | 201 lần đầu; 200 khi gửi lại; 401 khi từ chối; 422 khi thân không hợp lệ; 409 khi mã cũ với thân khác. |

Trang «Điểm nhận webhook và sự kiện» (`app/static/webhook-desk.js`) dành cho nhân viên: chủ agency lập điểm nhận trong một biểu mẫu gập, đọc bí mật ký trong một bảng chỉ giữ tới khi bấm «Đã lưu, đóng», thu hồi sau khi đánh dấu một ô xác nhận ngay trên thẻ điểm nhận; mọi nhân viên đọc hai danh sách và bấm «Đọc lại»; người liên hệ của khách không có liên kết, trang giữ kín và không gọi API. Hành trình Chromium `tests/browser_webhooks.py` đi trang này bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối.

Tiền tố tuyến nhận là `/api/webhooks/{provider}`, khác điều lệ (`/v1/webhooks/{provider}`): lúc mở hạng mục mọi route đã làm của sản phẩm đều nằm dưới `/api/tenants/{tenant_id}/`, không route nào dưới `/v1/`. Đổi chỗ này là một quyết định kỹ thuật, gộp vào hạng mục của module tích hợp khi có nhà cung cấp thật.

## Mô hình đe dọa và ranh giới vận hành

Chữ ký là HMAC-SHA256 của bí mật điểm nhận, tính trên «dấu giờ.thân JSON thô», so bằng hàm so sánh thời gian không đổi; dấu giờ lệch quá năm phút thì từ chối, để một lần gửi bị chặn bắt được không dùng lại được. Mọi lần từ chối trả cùng một câu (401), nên phản hồi không hé lộ điểm nhận nào đang tồn tại. Thân sự kiện là dữ liệu từ bên ngoài: chỉ được đọc thành dữ liệu có kiểu (mọi trường ngoài danh sách bị từ chối), không điều khiển công cụ, không đổi chính sách, vai hay ngân sách.

Trên PostgreSQL, cơ sở dữ liệu lặp lại các quy tắc cho người viết SQL thô. Chính sách đọc: `endpoint_read`, `event_read`, `effect_read` cho nhân viên của tenant. Chính sách ghi: `endpoint_add` và `endpoint_revoke` cho chủ agency; `event_receive` và `effect_record` chỉ cho bộ nhận, kèm điều kiện đúng tenant, đúng điểm nhận của cài đặt giao dịch `amc.webhook_endpoint`, và đúng loại. Bộ nhận là tên hệ thống `webhook-receiver`: giao dịch của nó có chứng minh ký bằng khóa của tiến trình API; một cài đặt giao dịch thì bất kỳ ai viết SQL thô với vai runtime cũng tự đặt được, nên nó chỉ là hàng rào chứ không phải chứng minh. Việc tra điểm nhận theo mã khi chưa biết tenant dùng chính sách đọc riêng `endpoint_receiver_read` cho tên hệ thống đó. Hai trigger `webhook_event_fixed` và `webhook_effect_fixed` (hàm `amc_acl.webhook_history_fixed()`) giữ sự kiện và hiệu ứng không sửa, không xóa.

Hai điểm vốn chỉ được tin theo cách đọc mã và đã lộ lỗi thật khi đo lại ở lượt đóng, mỗi điểm nay có một phép thử hồi quy. (1) Thứ tự sự kiện: danh sách sắp xếp theo dấu giờ rồi theo `id` ngẫu nhiên, trong khi đồng hồ `utcnow()` của máy chạy nhích từng bước vài miligiây, nên hai lần gửi liên tiếp có thể cùng dấu giờ và đổi chỗ; bộ nhận nay đóng dấu mỗi sự kiện ngay sau sự kiện mới nhất của điểm nhận đó. (2) Nhánh đua: sau `rollback()` giao dịch đã mất chứng minh của bộ nhận, nên nó không đọc lại được dòng điểm nhận (bị chính sách dòng giữ) lẫn câu trả lời sau `commit()`; bộ nhận nay đọc các giá trị đó trước khi ghi và đọc câu trả lời trong giao dịch còn giữ chứng minh.

Ranh giới: một tiến trình có khóa chứng minh của API ghi được sự kiện với tên hệ thống; mất khóa đó hoặc bị chiếm tiến trình API thì mất ranh giới này. Bí mật ký lưu dạng thường trong bảng của module ở lab; điều lệ đòi kho bí mật (KMS) cho nhà cung cấp thật, là chi tiêu và quyết định của chủ dự án (dòng «Triển khai production: KMS, TLS, sao lưu, giám sát» ở mục 10 của sổ). Chưa làm và không thuộc phạm vi: nhà cung cấp thật; hàng đợi, thử lại và backoff (AIO-11); kho bí mật; việc xử lý sự kiện thành việc của sản phẩm (đổi trạng thái chiến dịch hay thuê bao). Mỗi việc đó lập hạng mục riêng khi có nhà cung cấp thật.

## Nghiệm thu và việc kế

`tests/test_webhooks.py` có bảy hàm, chạy trên SQLite và với `AMC_TEST_PG=1` trên PostgreSQL lab; đo ở lượt đóng trên cây có hai sửa đổi: SQLite 4 đạt, 9 bỏ qua (bốn hàm chạy được trên SQLite; ba hàm còn lại, SQL thô, đua và cổng khởi động, chỉ đạt trên PostgreSQL); lab 11 đạt, 2 bỏ qua (nhánh SQLite của hai hàm SQL thô và đua). `tests/browser_webhooks.py` có hai hàm, chạy trên Chromium với cơ sở dữ liệu SQLite dùng một lần; tệp này không thuộc bộ mặc định và chưa chạy trên PostgreSQL lab. Chạy lại ở đầu lượt đóng thì hành trình đỏ một hàm (hai sự kiện cùng dấu giờ đổi chỗ); sau hai sửa đổi nó đạt cả ba lần chạy liên tiếp. Bộ mặc định đo trên cây `9fa285f` trước hai sửa đổi và đo lại trên cây của lượt đóng (số ghi ở lưu trữ phần D). Dòng 5 của `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` dẫn tới các phép thử dưới đây.

| Điều được chứng minh | Bằng chứng chạy được |
| --- | --- |
| Chuỗi nghiệm thu và phép thử âm của dòng 5: bốn sự kiện có chữ ký, gửi lại ba lần, chữ ký sai, dấu giờ quá hạn, điểm nhận đã thu hồi, mã cũ với digest khác, bí mật của tenant này với điểm nhận của tenant khác | `tests/test_webhooks.py::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing` |
| Hai lần gửi liên tiếp cùng dấu giờ giữ đúng thứ tự tới | `tests/test_webhooks.py::test_two_deliveries_with_the_same_clock_value_keep_their_order_of_arrival` |
| Lần gửi thua cuộc đua với chính nó nhận câu trả lời của lần thắng, không ghi thêm (chỉ PostgreSQL) | `tests/test_webhooks.py::test_a_delivery_that_loses_the_race_to_its_own_twin_gets_the_twin_s_answer_and_records_nothing_more` |
| Chỉ chủ agency lập và thu hồi; chỉ nhân viên đọc; tenant khác và người liên hệ của khách nhận 404 | `tests/test_webhooks.py::test_only_the_owner_of_the_tenant_manages_endpoints_and_only_staff_read_them` |
| Mỗi thao tác ghi của nhân viên có một sự kiện audit, không có bí mật | `tests/test_webhooks.py::test_every_staff_write_leaves_one_audit_event_without_the_secret` |
| Lớp cơ sở dữ liệu ở cấp SQL thô (chỉ PostgreSQL): phiên không có cài đặt giao dịch không chèn được; hiệu ứng thứ hai của một sự kiện bị khóa duy nhất từ chối | `tests/test_webhooks.py::test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event` |
| Cổng khởi động từ chối dòng migration cài dở | `tests/test_webhooks.py::test_startup_refuses_a_partial_webhook_line` |
| Trang: bí mật hiện đúng một lần, đọc sự kiện, thu hồi bằng bàn phím | `tests/browser_webhooks.py::test_the_owner_reads_the_secret_once_reads_the_events_and_revokes_from_the_keyboard` |
| Trang: nhân viên chỉ đọc; người liên hệ của khách và chủ của tenant khác không đọc được gì | `tests/browser_webhooks.py::test_staff_read_both_lists_without_any_action_and_a_client_contact_or_another_tenant_reads_nothing` |

Mức đạt: L3 trong lab cho phần sandbox. Phần chưa làm: nhà cung cấp thật và kho bí mật (chủ dự án); phép thử đua mới chèn đối thủ qua một kết nối khác đúng lúc tra trước khi chèn, chưa có phép thử tải đồng thời thật; hành trình trình duyệt trên PostgreSQL lab; bộ đầy đủ có PostgreSQL sau khi cài dòng migration này; người phản biện độc lập cho mô hình đe dọa. Việc kế, mỗi việc một hạng mục khi có nhà cung cấp thật: nối sự kiện vào công việc của sản phẩm; hàng đợi, thử lại và backoff; đối chiếu tiền tố tuyến với điều lệ.

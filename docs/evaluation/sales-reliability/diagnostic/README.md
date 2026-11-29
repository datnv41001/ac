# AMC-R64-02 · Độ tin cậy của lệnh giao tư vấn

**Câu hỏi.** Vì sao một lệnh `refer` cho inquiry thứ hai bị từ chối trên Windows? Hai nhánh trong `crm.observation` cùng trả HTTP 409 khi state hiện tại không cho phép thao tác hoặc khi `occurred_at < last_event_at`. Lỗi kiểm revision và lỗi thời gian tương lai có thông báo riêng. [Kiểm tra trong CRM](../../../../app/campaign_operations_crm.py) · [Kiểm tra quyền và revision trước khi vào CRM](../../../../app/campaign_role_desk.py)

**Sự cố gốc.** Đọc lại JUnit đã bỏ thông tin máy, xác minh SHA-256 `5e00c03997e0bf92a0c5e171820d11329783bdcf04fead66c48634770ba4eb0e`. Fixture gọi `record(operator, routing, payload("refer",1,assignee_id=...) | {"rfq_id":second})` và nhận đúng thông báo dùng chung. JUnit thiếu state và hai timestamp của chính giao dịch bị từ chối. Trước vòng này, hai lần thử trên #63 và #64 đều thành công, với chênh lệch thời gian sự kiện lần lượt +0,903 ms và +12,119 ms. Hai giả thuyết vẫn cần được xét độc lập cho sự cố gốc. [JUnit cố định](https://github.com/datnv41001/ai-company/blob/f4f0d990e7841e52173b1f733f2f6649db6ad1c5/docs/evaluation/round64-closure-proof/sales/reviewed-native-failure.xml) · [Đối chứng lịch sử](../../round64/closure/sales-observations.json)

## Chạy fixture tự nhiên

Dùng merge commit `88af810a71363b3a1e06e1ded04dfbc3598c2da7`, tree `1f785a489e3f5e9327a915cb9ccb6505e61a9db5`, PostgreSQL 16.16 trên Windows. Mỗi invocation có database tổng hợp riêng. Lượt 01 chạy trực tiếp test lịch sử. Ở các lượt ghi trace, fixture tự tạo payload và gọi endpoint kế tiếp như cũ. Observer không chen câu lệnh Sales, truy vấn DB hoặc lượt chờ vào khoảng từ khi trả intake receipt đến lúc gửi referral. Mẫu clock đầu lấy trước intake, mẫu kế tiếp lấy sau phản hồi. Các đối chứng có chủ ý chạy sau khi fixture lịch sử đã xử lý xong, trên inquiry khác. [Probe và cách chọn case](../../../../tests/check_sales_diagnostic.py)

| Lượt Windows chuyên biệt | Giá trị quan sát |
| --- | --- |
| [01 · fixture nguyên bản](windows-natural-01.xml) | Testcase đạt trong 44,857 giây, toàn lượt pytest là 45,845 giây. JUnit không đo khoảng lệch hai clock. Chỉ bỏ hostname khi chia sẻ; SHA-256 JUnit gốc `4dfed4dcea6aefb6fc599f948fc2080191883e9139680ff744154fa1614b40a1`. |
| [02 · trace và hai đối chứng](windows-natural-02.json) | Lệnh tự nhiên trả 200; thời điểm sự kiện muộn hơn lần cuối 8,513 ms. |
| [03 · trace và hai đối chứng](windows-natural-03.json) | Lệnh tự nhiên trả 200; thời điểm sự kiện muộn hơn lần cuối 9,228 ms. |
| [04 · chỉ quan sát](windows-natural-04.json) | Lệnh tự nhiên trả 200; thời điểm sự kiện muộn hơn lần cuối 6,291 ms. |

**Kết quả R64-02 vẫn OPEN.** Cả bốn lượt Windows chuyên biệt đều đạt. Ba trace ghi cùng chuyển trạng thái `received → consulting`, revision 1 → 2, sequence 31 → 32. Không tái hiện được 409 tự nhiên trên baseline này. Một full regression Windows của candidate chạy cùng testcase thêm một lần và được hạch toán riêng trong báo cáo vòng, tổng ngân sách đã dùng cho hai nhóm là 5 invocation Windows. Hai đối chứng của lượt 02 và hai đối chứng của lượt 03 là lệnh chủ ý trên inquiry riêng. Chúng chứng minh hai nhánh validation hoạt động, chưa xác định nguyên nhân của sự cố #64.

Các trace ghi đủ khóa request, scope, actor, người nhận, mục đích consent, kết quả chuyển, transaction tạo dòng (PostgreSQL `xmin`), event sequence, `recorded_at` theo server và khoảng lệch clock có tính thời gian truy vấn. Độ lệch có dấu dương giữa hai **sự kiện** chỉ chứng minh lệnh hợp lệ trong lần đó. Khoảng lệch giữa hai **clock** được lấy ở hai thời điểm gần bên; phép đo chưa xác định đồng hồ ở ngay quá trình xử lý của lần lỗi lịch sử.

Trace 02 và 03 đều có kết quả đọc inbox theo quyền, denial ngoài scope và kiểm journal. Trace 03 còn ghi role theo campaign và các mốc clock cho từng đối chứng. Các trường bổ sung này chưa được thu ở trace 02; giữ nguyên dữ liệu đã quan sát của mỗi lượt. Phiên local không có bản phân phối WSL khả dụng. Docker Desktop đang chạy nhưng cả hai named pipe cho Docker Engine đều trả access denied trong phiên. Số lượt probe client-clock local Linux là 0. Kiểm tra Linux của main và phép đối chiếu đúng tên testcase trong JUnit CI được lưu riêng. Không dùng JUnit pass để suy ngược hai timestamp. [Chứng nhận main #71](../MAIN-71.md)

## Người vận hành có phân biệt được hai nguyên nhân?

Trong hai lượt đối chứng, operator thực của campaign lấy inquiry `received`, revision 1, consent `quote_request`, số lượng 3 box và MOQ 5. Sau mỗi denial, operator tải lại inbox có quyền đọc, observer kiểm số dòng journal đúng inquiry và campaign trong transaction chỉ đọc. Cả bốn denial đều không tạo receipt, giữ nguyên revision và số dòng 1 → 1; quyền đọc inbox của người ở client khác trả 404. [Chứng cứ scope, grant, clock và trạng thái trước/sau](windows-natural-03.json)

| Đối chứng đã gửi | Quan sát đủ để phân loại |
| --- | --- |
| `refer` tại `last_event_at − 1 µs` | `received` cho phép `refer`. So thời điểm trong request với inbox xác nhận lệnh đến sớm. |
| `assign` tại đúng `last_event_at` | Thời gian bằng nhau được phép, nhưng `received` chưa đủ điều kiện cho `assign`. |

Response riêng lẻ không phân biệt được nguyên nhân. Người có quyền sử dụng API có thể so lệnh mình đã gửi với `state`, `revision` và `last_event_at` từ inbox, đối chiếu trạng thái nguồn hợp lệ của thao tác. Cần lưu dữ liệu của chính revision đó, vì có thể đã có sự kiện khác vào thời điểm người dùng tải lại. Trong màn hình hiện hữu, operator thấy state, revision và lựa chọn thao tác hợp lệ. Phân tích mã frontend cho thấy timestamp sự kiện cuối cùng và timestamp được gửi chưa hiện cùng thông báo lỗi. Vòng này kiểm endpoint bằng phiên có quyền, chưa tổ chức đánh giá người dùng cho khả năng tự chẩn đoán trên UI. [Trình bày và cách lập lệnh tại Business Desk](../../../../app/static/campaign-role-desk.js)

**Đề xuất chẩn đoán.** Khi một khách thử nghiệm báo lỗi, lưu bản sao tối thiểu của command, inbox cùng revision và denial theo cùng request ID trong phạm vi đã được phép đọc. Giữ bằng chứng ở lần lỗi trước khi chạy lại. Nếu vẫn không phân loại được với dữ liệu đó, cân nhắc bổ sung chỉ dẫn trong Business Desk cho hai tình huống đã xác minh. Chưa cần đổi policy về thời gian, RLS, contract trả lỗi hoặc semantics của receipt.

## Tái hiện trên máy khác

Dùng quy trình PostgreSQL tổng hợp của dự án, với migration DSN cục bộ, API login hạn chế và `AMC_TEST_PG=1`. Mỗi dòng chạy trên một database thử mới; thư mục chứa tệp kết quả phải có sẵn. Probe sẽ từ chối ghi đè tệp kết quả. Theo dõi số lần chạy thực tế, kể cả full regression chứa cùng testcase. Không thêm lượt chỉ để lấy kết quả đạt.

```shell
python -m pytest -q 'tests/test_production_studios.py::test_restricted_production[False]' --junitxml=<baseline.xml>
python tests/check_sales_diagnostic.py --out <natural-and-controls.json> --controls
python tests/check_sales_diagnostic.py --out <natural-only.json>
```

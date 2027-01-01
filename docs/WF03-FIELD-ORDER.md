# WF-03 · Đo thứ tự trường yêu cầu và kết quả

Từ MS202, nhóm AI và QA có thể phân biệt hai lần gửi nội dung giống nhau theo mã băm chuẩn nhưng khác thứ tự trường. Đây là phần (a) của AD-51. Chủ dự án quyết định phần (b) về việc có cố định thứ tự khi tạo yêu cầu. Chưa thay đổi gateway, mô hình, cách tính giá, bộ nhớ đệm hoặc cổng AD-46.

## Cách đọc

Đối chiếu từng lần thử trong `attempts` hoặc từng bản ghi phát lại. Trường `field_order` lấy thứ tự thực tế từ `response_format.json_schema.schema.properties` và đối tượng JSON đã giải mã. Mảng `required` chỉ quy định trường bắt buộc. Mã băm chuẩn vẫn sắp xếp khóa. [Kết quả cũ, mục 8](AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md) là bằng chứng riêng.

| Trạng thái | Cách hiểu |
|---|---|
| `match` | Cùng trường và cùng thứ tự. Giá trị vẫn có thể sai. |
| `mismatch` | Đổi thứ tự, thiếu hoặc thừa trường, hoặc sai cấu trúc đối tượng con. |
| `unavailable` | Thiếu lược đồ hoặc đối tượng đầy đủ để so sánh. Bao gồm lần gọi lỗi chưa có kết quả và biên nhận cũ chưa đo. |

Đánh số từ 0 theo thứ tự tên trường đã sắp xếp trong từng đối tượng. Với hai khóa `a` và `z`, yêu cầu đặt `z` trước `a` ghi `request: [1, 0]`. Đầu ra ngược lại ghi `output: [0, 1]`. Khóa lạ là −1, chưa đo là `null`. Mỗi phần tử đối tượng trong mảng có đường dẫn số riêng trong `nested`. Chỉ số mảng `null` chỉ lược đồ khi không có phần tử. Mảng chuỗi `source_ids` chỉ chiếm một vị trí. Không đánh giá kiểu hoặc nội dung giá trị đơn. Khóa JSON trùng có thể đã bị gộp khi giải mã.

Báo cáo `field_order` đếm từng lần, kể cả lần lỗi trước khi thử lại. `request_order_versions` đếm số hoán vị cấp đầu quan sát được theo vai trò, không tính lần thiếu lược đồ. Đặt cạnh `agreement.request_versions` khi so cùng bộ trường. Tệp tổng hợp cũ thiếu chỉ số được tính vào `unavailable`. Phần phát lại giữ thứ tự của thân đã lưu, không giả định nó trùng thứ tự ứng dụng đã gửi. Khối cũ giữ nguyên định dạng. So các biên nhận với nhau chỉ khi cùng bộ trường.

Chỉ số mới không chứa lời dẫn, tên trường, giá trị hay mã nguồn dẫn. Nếu phát hiện khóa lạ, bảng so độ ổn định dùng nhãn số cho vai trò đó. Biên nhận gốc vẫn có thể chứa nội dung nhạy cảm. Giữ ngoài Git và chỉ chia sẻ thông tin được phép.

## Mẫu kiểm chứng trong lab

Ngày 01/01/2027, dùng lược đồ thật của ba vai trò WF-03 với dữ liệu giả. Đọc lại từng thân qua `SELECT %s::jsonb` trong giao dịch chỉ đọc PostgreSQL 16.16. So hai thân với cùng một đầu ra mô phỏng theo thứ tự khai báo. Cả ba cặp có mã băm chuẩn giống nhau.

| Vai trò | Khi tạo | Sau khi đọc jsonb | Kết quả so với đầu ra cố định sau khi đọc |
|---|---|---|---|
| Director | 0 1 | 0 1 | Khớp |
| Research | 2 1 3 0 4 | 3 4 0 1 2 | Khác |
| Strategy | 3 4 0 6 1 2 5 | 4 5 3 0 6 1 2 | Khác |

Bốn lần khớp và hai lần khác trong sáu phép so. Đây là kiểm tra công cụ. Chưa suy ra ảnh hưởng tới chất lượng AI. Thứ tự quan sát được có thể thay đổi. PostgreSQL không bảo đảm thứ tự khóa trong `jsonb`. [PostgreSQL 16](https://www.postgresql.org/docs/16/datatype-json.html). Bộ giải mã JSON mặc định của Python giữ thứ tự khi kiểu lưu trữ hỗ trợ. [Python 3.12](https://docs.python.org/3.12/library/json.html).

## Kiểm tra ngoại tuyến

```sh
python -m pytest -q tests/test_model_replay.py tests/test_strategy_stability.py tests/test_holdout_brief.py tests/test_strategy_measurement.py
python scripts/model_replay.py --help
python scripts/strategy_stability.py --help
```

Các phép thử thay cuộc gọi mạng bằng hàm mô phỏng. Lệnh phát lại thật vẫn cần máy chủ cục bộ và phạm vi đã phê duyệt. Có thể lùi bộ công cụ về MS201, giữ nguyên biên nhận. Xem [mã so thứ tự](../scripts/field_order.py), [hành trình](../tests/strategy_measurement.py) và [phát lại](../scripts/model_replay.py).

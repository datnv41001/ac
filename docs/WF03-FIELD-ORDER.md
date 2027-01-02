# WF-03 · Đo thứ tự trường yêu cầu và kết quả

Từ MS202, nhóm AI và QA có thể phân biệt hai lần gửi nội dung giống nhau theo mã băm chuẩn nhưng khác thứ tự trường. Đây là phần (a) của AD-51. Phần (b) đã quyết ngày 02/01/2027, xem ngay dưới đây. Gateway đóng băng, mô hình, cách tính giá và mã băm giữ nguyên.

## Quyết định: thứ tự nằm trong mã (AD-51, phần b)

Mô hình điền các trường theo đúng thứ tự trong yêu cầu, và thứ tự khác cho bản nháp khác. Trước đây thứ tự này do cách PostgreSQL xếp khóa quyết định. Nay hàm `settled` trong [system_guards.py](../app/system_guards.py) ghi rõ thứ tự đó ngay trước khi gửi: tên trường ngắn đứng trước, cùng độ dài thì theo bảng chữ cái.

- **Không bản nháp nào đổi.** Đây là đúng thứ tự đã dùng tới nay. Phép thử trên PostgreSQL so từng byte của phần lược đồ gửi đi trước và sau thay đổi, cho yêu cầu lập kế hoạch và 28 vai đã phát hành.
- **Nơi lưu không còn ảnh hưởng.** Cùng một yêu cầu, lưu ở đâu hay khóa xếp thế nào, mô hình cũng nhận cùng một thứ tự trường.
- **Số đo cũ còn dùng được.** Mã băm chuẩn sắp xếp khóa nên không đổi, biên nhận cũ vẫn đọc được.
- **Cách lùi.** Gọi lại `infer(config, body)` như trước trong `receive`. Không có dữ liệu phải chuyển đổi.

Vì sao chưa dùng thứ tự do người viết kỹ năng đặt (định vị, lý do, kênh, …): việc đó đổi mọi bản nháp nghiên cứu và chiến lược của các vai đã phát hành, nên cần một quyết định phát hành. Bằng chứng hiện có chỉ là ba yêu cầu đã lưu câu trả lời ở cả hai thứ tự, bộ nhớ đệm tắt, trên model trình diễn 0,5B:

| Yêu cầu | Trường khác nhau | Trường chép lại trường khác: thứ tự của người viết / thứ tự đang dùng |
|---|---|---|
| `seller-01`, nghiên cứu | 4 trong 4 | 0 / 0 |
| `v2-05`, chiến lược | 4 trong 6 | 1 / 1 |
| `agency-01`, nghiên cứu | 2 trong 4 | 0 / 1 |

Ba cặp đủ để nói thứ tự có ảnh hưởng, không đủ để nói thứ tự nào tốt hơn. Một trợ lý AI đọc như trưởng nhóm Marketing, không biết thứ tự, chọn mỗi bên một cặp và thấy cặp còn lại không khác rõ. Cả sáu bản đều phải viết lại, nên ở ba cặp này đổi thứ tự không đủ để có bản dùng được. Câu hỏi này được đo một lần với model được chọn ở gói XD-02, theo quy tắc ghi sẵn trong [gói quyết định](AMC-DECISION-PACKAGES.md).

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

Bốn lần khớp và hai lần khác trong sáu phép so. Đây là kiểm tra công cụ. Chưa suy ra ảnh hưởng tới chất lượng AI. Thứ tự quan sát được có thể thay đổi. PostgreSQL không bảo đảm thứ tự khóa trong `jsonb`, vì vậy từ phần (b) ứng dụng tự xếp lại trước khi gửi. [PostgreSQL 16](https://www.postgresql.org/docs/16/datatype-json.html). Bộ giải mã JSON mặc định của Python giữ thứ tự khi kiểu lưu trữ hỗ trợ. [Python 3.12](https://docs.python.org/3.12/library/json.html).

## Kiểm tra ngoại tuyến

```sh
python -m pytest -q tests/test_model_replay.py tests/test_strategy_stability.py tests/test_holdout_brief.py tests/test_strategy_measurement.py
python scripts/model_replay.py --help
python scripts/strategy_stability.py --help
```

Các phép thử thay cuộc gọi mạng bằng hàm mô phỏng. Lệnh phát lại thật vẫn cần máy chủ cục bộ và phạm vi đã phê duyệt. Có thể lùi bộ công cụ về MS201, giữ nguyên biên nhận. Xem [mã so thứ tự](../scripts/field_order.py), [hành trình](../tests/strategy_measurement.py) và [phát lại](../scripts/model_replay.py).

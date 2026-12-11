# AMC AI Capability Benchmark · kết quả lượt đo WF-03 (AD-35)

Ngày 11/12/2026. Mức L3: đo trong phòng lab bằng máy, trên model trình diễn Qwen2.5-0.5B đã ghim (`scripts/fetch_workforce_model.py`); không có điểm của người làm Marketing. Mọi số dưới đây do script đọc từ `$W/evidence/AD-35/benchmark.json` và các tệp tóm tắt trong cùng thư mục; không số nào chép tay. Thiết kế ở `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`.

## 1. Kết luận

1. Về kỹ thuật model làm trọn việc: 24/24 lần chạy tạo được bản đầu; 72 lượt gọi, 0 lượt lỗi.
2. Không bản đầu nào dùng được ngay: 24/24 bản phải sửa trước khi ký (theo rà soát của sản phẩm).
3. Lỗi điển hình là chép lại câu có sẵn: 38 lỗi lặp, rơi vào 3 trường; trong 11 trường nhân viên của bản đầu, năm trường trùng với đề xuất tất định của Studio ở mọi lần chạy, sáu trường kia hầu như không bao giờ trùng.
4. Chi phí thấp và ổn định: mỗi brief khoảng 2 505 token vào, 336 token ra, 19,93 giây trên máy lab.
5. Đầu vào đã tái lập được (AD-46), nhưng mô hình không tất định: ở 6/8 brief có vai nhận đúng cùng một đầu vào mà trả về 2 bản khác nhau (8 cặp vai × brief).
6. 2/5 brief holdout chọn đo không vào được quy trình: đơn giá dùng đơn vị bán «service», mà sản phẩm đòi đơn vị bán chính xác.

## 2. Cách đo

- Bộ brief: 5 brief WF-03 của bộ đóng băng `tests/evaluation/c3/qualification-v2.json` và 5 brief WF-03 của bộ holdout `tests/evaluation/c3/holdout-v1.json` (brief đầu tiên của mỗi nhóm người).
- Mỗi brief chạy ba lần, mỗi lần một bản sao riêng của brief dựng qua API nghiệp vụ như hành trình kế hoạch đã duyệt; giữ mọi lần trả về đầu, không chạy lại để lấy kết quả đẹp hơn.
- Đường chạy: director → research → strategy trên model ghim qua loopback; sau đó đọc bản đầu và trang Studio của sản phẩm.
- Công cụ: hành trình đo `tests/browser_strategy_benchmark.py`; bộ chuyển brief `tests/holdout_brief.py` (phép thử `tests/test_holdout_brief.py`); `scripts/strategy_stability.py` (`summarise` cho mỗi brief, `aggregate` cho cả bộ).
- 72 lượt gọi mô hình, trong hạn mức 96 lượt của phiếu AD-35.

## 3. Số theo tiêu chí của phần H

| Tiêu chí | Số đo | Cách đọc |
|---|---|---|
| 20 · tỷ lệ hoàn thành công việc | 24/24 lần chạy có bản đầu; 72 lượt gọi, 0 lỗi | «Có bản đầu» nghĩa là run dừng ở trạng thái chờ QA với một tài liệu; chưa ký, chưa QA, chưa chia sẻ |
| 19 · chất lượng đầu ra (phần máy) | 24/24 bản đầu phải sửa; 38 lỗi lặp; kết quả rà soát: verified 168, editorial 99, unresolved 118, needs_correction 16, contradiction 9 | Chỉ là rà soát của sản phẩm; chưa có điểm của người |
| 21 · chi phí và độ trễ | mỗi brief 2 465 đến 2 587 token vào, 303 đến 395 token ra; mỗi lượt gọi 2,17 đến 9,34 giây (trung bình 4,25); mỗi lần chạy 16,81 đến 25,52 giây | Phí nhà cung cấp 0; chưa có thời gian của người |
| 5 · nghiên cứu thông tin (phần máy) | 118 câu chưa kiểm được trên 24 bản đầu (4,9 câu mỗi bản) | Vai không duyệt web; đo là việc dùng nguồn được cấp |
| 13 · phối hợp giữa các vai (tín hiệu thô) | 5/8 brief có một phiên bản đầu vào ở cả ba vai; 2/8 brief có mô hình trả về y hệt | Sự khác nhau của đầu vào strategy đến từ đầu ra của vai trước, không từ dữ liệu |
| So với baseline tất định của Studio | 123 trường trùng đề xuất của Studio trên 24 lần chạy (5,1 trong 11 trường nhân viên mỗi lần) | Năm trường trùng ở mọi lần chạy; phần còn lại của bản đầu nằm ở sáu trường kia, nơi toàn bộ lỗi lặp và câu chưa giải quyết tập trung |
| Chưa đo | 7 và 12 để trống theo thiết kế; các tiêu chí cần người chấm | Không ghi 0 cho cái chưa đo |

## 4. Mỗi brief một dòng

| Brief | Bộ | Nhóm người | Lần chạy | Bản đầu | Đầu vào (director / research / strategy) | Trả về y hệt | Phải sửa | Token vào / ra mỗi lần | Giây mỗi lần |
|---|---|---|---|---|---|---|---|---|---|
| `agency-01` | holdout | agency | 3 | 3 | 1 / 1 / 2 | không | 3/3 | 2 587 / 319 đến 391 | 19,19 đến 22,97 |
| `materials-01` | holdout | materials | 3 | 3 | 1 / 1 / 1 | có | 3/3 | 2 531 / 306 đến 308 | 16,81 đến 22,58 |
| `seller-01` | holdout | seller | 3 | 3 | 1 / 1 / 2 | không | 3/3 | 2 536 đến 2 538 / 331 đến 360 | 17,64 đến 24,84 |
| `v2-01` | đóng băng | seller | 3 | 3 | 1 / 1 / 1 | không | 3/3 | 2 465 / 329 đến 344 | 17,53 đến 24,59 |
| `v2-03` | đóng băng | materials | 3 | 3 | 1 / 1 / 1 | không | 3/3 | 2 479 / 303 đến 351 | 18,66 đến 22,19 |
| `v2-05` | đóng băng | service | 3 | 3 | 1 / 1 / 1 | không | 3/3 | 2 488 / 312 đến 318 | 17,52 đến 22,52 |
| `v2-07` | đóng băng | inhouse | 3 | 3 | 1 / 1 / 2 | không | 3/3 | 2 477 đến 2 479 / 326 đến 395 | 17,61 đến 25,52 |
| `v2-09` | đóng băng | agency | 3 | 3 | 1 / 1 / 1 | có | 3/3 | 2 478 / 336 | 17,80 đến 23,70 |
| `inhouse-01` | holdout | inhouse | 0 | — | — | — | — | 0 | — |
| `service-01` | holdout | service | 0 | — | — | — | — | 0 | — |

Hai brief bị từ chối: `inhouse-01` và `service-01`. Sản phẩm trả lời: «Approve a price or applicability revision with an exact selling unit, such as machine or participant». Trong holdout, cả 10 brief WF-03 của hai nhóm người `service` và `inhouse` dùng đơn vị bán này, nên không brief nào trong hai nhóm vào được quy trình. Đây là kết quả về bộ đề và hợp đồng dữ kiện, không phải về model.

## 5. Lỗi điển hình có trích dẫn

- Chép một câu giả thuyết vào nhiều trường. `v2-05`, ở cả ba lần chạy: `research.buyer_problem`, `strategy.rationale` và `measurement.test_hypothesis` đều là «Người mua có thể cần đối chiếu điều kiện trước khi chọn khung giờ kiểm tra thiết bị.»
- Chép câu có sẵn của hệ thống. `v2-05`, lần 1: `research.research_question` là «Kiểm chứng nhu cầu với khách hàng trong thị trường đã chọn.», `evidence_needed` là «Xác minh số liệu nền và kết quả bằng dữ liệu đo thực tế.» — hai câu nằm sẵn trong `gaps` của manifest (`app/c3_projection.py`).
- Chép tên KPI vào vị thế. `v2-05`, lần 1: `strategy.positioning` là «Yêu cầu đã xác nhận cho KQ-64».
- Ghi tên các khóa thay cho nội dung. `seller-01`, lần 1: `measurement.measurement_method` là «moq, tax, unit, currency, tier_max, tier_min, conditions, amount_minor, basis_quantity, co…».
- Chép dữ kiện làm vị thế, thêm dấu hỏi làm câu hỏi nghiên cứu. `agency-01`, lần 1: `strategy.positioning` là «Hộp trà AGH-101 có lựa chọn mẫu nắp gập.»; `research.research_question` là «Khách có thể cần xác nhận mẫu nắp gập trước khi quyết định?».
- Director cho cùng một cặp câu ở mọi lần chạy của cả 8 brief: «Compare the approved facts with the buyer hypothesis.» và «Design a bounded test of the positioning and define its metric.»; không đề cập gì tới brief.
- Trường bị gắn nhãn mâu thuẫn: `research.research_question` 4 lần, `strategy.positioning` 3 lần, `strategy.rationale` 2 lần.
- Trường chưa ai giải quyết ở mọi lần chạy: `research.buyer_problem` 24/24, `strategy.rationale` 24/24, `measurement.test_hypothesis` 24/24.

## 6. So với baseline tất định

Studio có sẵn một đề xuất tất định cho từng trường nhân viên. Trường của bản đầu mà đã trùng đề xuất đó thì qua được rà soát mà không cần sửa.

- Trùng ở mọi lần chạy (24/24): `measurement.measurable_action`, `research.evidence`, `research.hypothesis`, `strategy.channel_choice`, `strategy.execution`.
- `measurement.measurement_method` trùng 3/24 lần.
- Sáu trường còn lại (`research.buyer_problem`, `research.research_question`, `strategy.positioning`, `strategy.rationale`, `measurement.test_hypothesis`, và `measurement.measurement_method` ở các lần còn lại) hầu như không trùng: đây là nơi toàn bộ lỗi lặp và câu chưa giải quyết nằm.

## 7. Giới hạn

- Một model, một máy lab, ba lần mỗi brief; 8 brief có số đo, 2 brief không vào được quy trình.
- Tính không tất định chưa truy nguyên nhân: 8 cặp vai × brief có cùng một đầu vào nhưng 2 đầu ra; director không bao giờ đổi. Ở `seller-01` (strategy), `v2-07` (strategy), vai nhận hai phiên bản đầu vào nên ba lần chạy cho ba đầu ra khác nhau. Ghi thành hạng mục AD-48.
- Chất lượng chỉ được rà soát bằng máy của sản phẩm; chưa có người chấm, nên không có điểm cho các tiêu chí cần người.
- Phép đếm «giá trị của mô hình xuất hiện trong bản cho khách» ra 16 lần: 13 lần là tên địa bàn (5 tên: Huế, Hà Nội, Hạ Long, Hải Phòng, Pleiku) và 3 lần chép nguyên văn dữ kiện mô tả của brief (có và không có dấu chấm cuối, theo brief). Phép đếm không phân biệt được chữ mô hình tự viết với chữ chép từ brief, nên con số này không dùng làm bằng chứng.
- Năm brief holdout không có trường hành động mua; hành động được suy ra từ tên kênh theo bảng trong `tests/holdout_brief.py`.
- Trạng thái dừng là chờ QA; hành trình ký, QA và chia sẻ không nằm trong lượt đo này.

## 8. Việc sinh ra từ lượt đo

- AD-48: model ghim không tất định. Đo thẳng trên máy chủ mô hình với cùng một thân yêu cầu; tìm nguyên nhân (lô xử lý, bộ nhớ đệm, hạt giống); quyết định cách báo cho benchmark.
- AD-49: 10/25 brief WF-03 của holdout không vào được quy trình vì đơn vị bán «service». Cần chủ dự án quyết: sửa bộ đề hay nới hợp đồng dữ kiện.

## 9. Thách thức dành cho người phản biện

1. Tám brief thay vì mười có thể hiện thiếu hai nhóm người ở phần holdout. Có nên dừng kết luận ở «ba nhóm người có brief chạy được»?
2. Mỗi brief chỉ ba lần chạy, và mô hình không tất định. Có đủ để nói «24/24 bản phải sửa» cho model, hay chỉ cho 24 lần chạy này?
3. «Phải sửa» lấy theo rà soát của sản phẩm. Nếu rà soát bắt sai thì tỉ lệ này sai theo; chưa ai đối chiếu bằng mắt.
4. Hành động mua của brief holdout do tôi suy ra từ tên kênh. Nếu suy ra khác thì đầu vào của mô hình khác.
5. Đơn vị bán «service» bị từ chối là hạn chế đúng của hợp đồng dữ kiện hay là bộ đề cũ không khớp quy trình mới? Câu trả lời quyết định sửa gì.
6. Có nên cố làm cho model tất định (hạt giống, một luồng) trước khi benchmark tiếp, hay coi sự đổi khác là một phép đo về độ ổn định của model?

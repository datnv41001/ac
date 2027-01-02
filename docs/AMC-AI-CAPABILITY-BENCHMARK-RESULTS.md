# AMC AI Capability Benchmark · kết quả lượt đo WF-03 (AD-35)

## Nói ngắn (cập nhật ngày 02/01/2027)

Câu hỏi: model trình diễn có viết được bản nháp chiến lược dùng ngay không? Trả lời: chưa.

- **Chưa dùng được ngay: 10/10 brief, theo phép rà của sản phẩm.** Brief nào cũng có bản nháp. Một bản phải sửa khi phép rà thấy lỗi trong ô, hoặc còn câu chưa ai xác nhận. Chín bản có lỗi trong ô. Bản thứ mười (lớp đóng khung ảnh) không có lỗi loại đó nhưng còn tám chỗ chưa xác nhận.
- **Lỗi hay gặp: chép một câu vào nhiều ô.** Mỗi brief có năm ô cần năm ý khác nhau: vấn đề của người mua, câu hỏi nghiên cứu, định vị, lý do, giả thuyết thử. 24 trong 50 ô chỉ chép lại câu của ô khác. Ở brief bán túi vải, cả năm ô là một câu. Ở brief bán lớp đóng sách, ô lý do viết bằng tiếng Anh.
- **So với bản soạn sẵn không dùng AI:** phép rà thấy 18 lỗi trong ô ở chín bản của model, 0 lỗi ở bản soạn sẵn. Phép rà và bản soạn sẵn cùng nằm trong Studio, nên con số 0 gần như có sẵn. Tám trong 11 ô của bản soạn sẵn là một câu chung cho cả mười brief, chỉ thay tên. Số này chưa cho biết bản nào là marketing tốt hơn.
- **Giá dịch vụ phải làm rõ trước:** 10 trong 25 brief chiến lược của bộ thử ghi giá theo «dịch vụ». Người làm chọn đúng đơn vị ghi trên thẻ giá, người thứ hai duyệt, rồi brief chạy bình thường. Lượt này chạy hai brief trong số đó.
- **Chưa đo công sửa, và chưa có người làm Marketing nào chấm các bản này.** Mọi số ở đây do máy đếm, trong phòng lab, trên một model nhỏ (0,5 tỷ tham số) dùng để trình diễn.

Nên làm gì: dùng model này để thử đường đi của công việc, không dùng để viết bản giao. Lần đo kế tiếp nên dành cho model ứng viên thật, kèm người chấm.

Mục 11 là số đo mới và cách đọc câu cổng. Mục 1 đến 10 giữ nguyên số của tháng 12/2026 để đối chiếu.

## Nguồn số của mục 1 đến 10

Ngày 11/12/2026. Mức L3: đo trong phòng lab bằng máy, trên model trình diễn Qwen2.5-0.5B đã ghim (`scripts/fetch_workforce_model.py`); không có điểm của người làm Marketing. Mọi số dưới đây do script đọc từ `$W/evidence/AD-35/benchmark.json`, các tệp tóm tắt trong cùng thư mục, `$W/evidence/AD-48/summary.json`, `$W/evidence/AD-35/cold/comparison.json` và `$W/evidence/AD-35/cold/benchmark.json`; không số nào chép tay. Thiết kế ở `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`.

## 1. Kết luận của tháng 12/2026

1. Về kỹ thuật model làm trọn việc: 24/24 lần chạy tạo được bản đầu; 72 lượt gọi, 0 lượt lỗi.
2. Không bản đầu nào dùng được ngay: 24/24 bản phải sửa trước khi ký (theo rà soát của sản phẩm).
3. Lỗi điển hình là chép lại câu có sẵn: 38 lỗi lặp, rơi vào 3 trường; trong 11 trường nhân viên của bản đầu, năm trường trùng với đề xuất tất định của Studio ở mọi lần chạy, sáu trường kia hầu như không bao giờ trùng.
4. Chi phí thấp và ổn định: mỗi brief khoảng 2 505 token vào, 336 token ra, 19,93 giây trên máy lab.
5. Đầu vào đã tái lập được (AD-46), nhưng ở trạng thái mặc định của máy chủ cùng một đầu vào cho 2 bản trả về (8 cặp vai × brief trên 6/8 brief). Đo thẳng ở AD-48 (mục 8): sự đổi khác đến từ việc máy chủ mô hình dùng lại kết quả tính toán prompt đã lưu hay tính lại, không từ lấy mẫu.
6. Ở trạng thái tham chiếu (tắt bộ nhớ đệm prompt) cổng của AD-46 đạt trên 3 brief holdout đo được: mỗi vai một phiên bản đầu vào và mô hình trả về y hệt ở cả ba lần; ở trạng thái mặc định cổng không đạt (1/3 brief có một phiên bản đầu vào ở cả ba vai). Cả 8 brief đo được ở trạng thái tham chiếu: 8/8 brief một phiên bản đầu vào ở cả ba vai và 8/8 brief mô hình trả về y hệt (trạng thái mặc định: 5/8 và 2/8); 24/24 bản đầu phải sửa ở cả hai trạng thái. Bảng ở mục 4.
7. 2/5 brief holdout chọn đo không vào được quy trình: đơn giá dùng đơn vị bán «service», mà sản phẩm đòi đơn vị bán chính xác. Đã giải quyết ngày 02/01/2027 (mục 11).

## 2. Cách đo

- Bộ brief: 5 brief WF-03 của bộ đóng băng `tests/evaluation/c3/qualification-v2.json` và 5 brief WF-03 của bộ holdout `tests/evaluation/c3/holdout-v1.json` (brief đầu tiên của mỗi nhóm người).
- Mỗi brief chạy ba lần, mỗi lần một bản sao riêng của brief dựng qua API nghiệp vụ như hành trình kế hoạch đã duyệt; giữ mọi lần trả về đầu, không chạy lại để lấy kết quả đẹp hơn.
- Đường chạy: director → research → strategy trên model ghim qua loopback; sau đó đọc bản đầu và trang Studio của sản phẩm.
- Công cụ: hành trình đo `tests/browser_strategy_benchmark.py`; bộ chuyển brief `tests/holdout_brief.py` (phép thử `tests/test_holdout_brief.py`); `scripts/strategy_stability.py` (`summarise` cho mỗi brief, `aggregate` cho cả bộ).
- Trạng thái máy chủ: lượt 20:56 đo ở trạng thái mặc định; hành trình khi đó không ghi số token máy chủ dùng lại. Mục 3 đến 6 là số của lượt đó. Lượt 22:15 đo lại ba brief holdout của cổng, mỗi brief ba lần, ở trạng thái tắt bộ nhớ đệm prompt: hành trình tự gửi yêu cầu (cùng thân yêu cầu, thêm `cache_prompt: false`) và ghi trạng thái máy chủ của mỗi lượt (`$W/evidence/AD-35/cold/`); số ở bảng cuối mục 4 và ở mục 8. Lượt 23:01 đo năm brief đóng băng ở cùng trạng thái, mỗi brief ba lần (45 lượt gọi), vào cùng thư mục.
- 72 lượt gọi mô hình ở trạng thái mặc định, trong hạn mức 96 lượt của phiếu AD-35. Lượt 22:15 dùng 27 lượt cho cổng ở trạng thái tắt bộ nhớ đệm, 2 lượt cho phép kiểm ở mục 8 và 1 lượt bị lỗi công cụ sau khi máy chủ đã trả lời (mục 7): đúng hạn mức 30 lượt ghi ở phiếu trước khi gọi. Lượt 23:01 dùng 45 lượt cho năm brief đóng băng ở trạng thái đó, trong hạn mức 48 lượt ghi ở phiếu trước khi gọi.

## 3. Số theo tiêu chí của phần H

| Tiêu chí | Số đo | Cách đọc |
|---|---|---|
| 20 · tỷ lệ hoàn thành công việc | 24/24 lần chạy có bản đầu; 72 lượt gọi, 0 lỗi | «Có bản đầu» nghĩa là run dừng ở trạng thái chờ QA với một tài liệu; chưa ký, chưa QA, chưa chia sẻ |
| 19 · chất lượng đầu ra (phần máy) | 24/24 bản đầu phải sửa; 38 lỗi lặp; kết quả rà soát: verified 168, editorial 99, unresolved 118, needs_correction 16, contradiction 9 | Chỉ là rà soát của sản phẩm; chưa có điểm của người |
| 21 · chi phí và độ trễ | mỗi brief 2 465 đến 2 587 token vào, 303 đến 395 token ra; mỗi lượt gọi 2,17 đến 9,34 giây (trung bình 4,25); mỗi lần chạy 16,81 đến 25,52 giây | Phí nhà cung cấp 0; chưa có thời gian của người |
| 5 · nghiên cứu thông tin (phần máy) | 118 câu chưa kiểm được trên 24 bản đầu (4,9 câu mỗi bản) | Vai không duyệt web; đo là việc dùng nguồn được cấp |
| 13 · phối hợp giữa các vai (tín hiệu thô) | 5/8 brief có một phiên bản đầu vào ở cả ba vai; 2/8 brief có mô hình trả về y hệt | Sự khác nhau của đầu vào strategy đến từ đầu ra của vai trước, không từ dữ liệu. Ở trạng thái tắt bộ nhớ đệm thì 3/3 brief của cổng và 8/8 brief đo được có một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt (bảng cuối mục 4) |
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

**Cổng của AD-46 trên ba brief holdout, ở hai trạng thái của máy chủ mô hình.** Lượt 22:15 chạy lại ba brief này, mỗi brief ba lần, ở trạng thái tắt bộ nhớ đệm prompt. Số do script đọc từ `$W/evidence/AD-35/gate.json`, `$W/evidence/AD-35/cold/gate.json` và `$W/evidence/AD-35/cold/comparison.json`.

| Brief | Đầu vào (director / research / strategy), trạng thái mặc định | Trả về y hệt | Đầu vào (director / research / strategy), tắt bộ nhớ đệm | Trả về y hệt | Nhãn F theo thứ tự brief (mặc định / tắt bộ nhớ đệm) |
|---|---|---|---|---|---|
| `seller-01` | 1 / 1 / 2 | không | 1 / 1 / 1 | có | có / có |
| `materials-01` | 1 / 1 / 1 | có | 1 / 1 / 1 | có | có / có |
| `agency-01` | 1 / 1 / 2 | không | 1 / 1 / 1 | có | có / có |

Đọc bảng: câu cổng của phiếu («ba brief holdout đều cho một phiên bản đầu vào ở cả ba vai và F1 là dữ kiện mô tả, F2 là dữ kiện giá») đạt ở trạng thái tắt bộ nhớ đệm (3/3 brief) và không đạt ở trạng thái mặc định (1/3 brief). Câu cổng giữ nguyên, không viết lại; báo cáo nêu cả hai trạng thái.
Ở trạng thái mặc định, strategy nhận hai phiên bản đầu vào ở `seller-01`, `agency-01` vì research cho hai đầu ra khác nhau cho cùng một đầu vào. Số đầu ra theo vai (director / research / strategy) ở trạng thái mặc định: `seller-01` 1 / 2 / 3; `agency-01` 1 / 2 / 2. Ở trạng thái tắt bộ nhớ đệm mỗi vai cho một đầu ra ở cả 3 brief.
Chi phí của cùng chín lần chạy: trạng thái mặc định 22 966 token vào, 3 059 token ra, mỗi lượt gọi 2,23 đến 8,84 giây (trung bình 4,29); trạng thái tắt bộ nhớ đệm 22 962 token vào, 3 069 token ra, mỗi lượt gọi 3,58 đến 9,39 giây (trung bình 5,73). Máy chủ báo dùng lại 0 token và tính lại toàn bộ prompt ở cả 27 lượt của trạng thái tắt bộ nhớ đệm.
Chất lượng đầu ra cũng đổi theo trạng thái: cùng ba brief, 9/9 bản đầu phải sửa ở cả hai trạng thái, nhưng lỗi lặp ở ba trường là 15 lỗi ở trạng thái mặc định và 21 lỗi ở trạng thái tắt bộ nhớ đệm; kết quả rà dẫn chứng: mâu thuẫn 7 so với 3, chưa giải quyết 41 so với 45. Vì vậy số của mục 3 và mục 4 không đọc thành số của model nói chung.

**Năm brief đóng băng ở hai trạng thái, và cả tám brief cộng lại.** Năm brief đóng băng được đo ở trạng thái tắt bộ nhớ đệm prompt ở lượt 23:01, mỗi brief ba lần. Số do script đọc từ `$W/evidence/AD-35/cold/comparison.json`.

| Brief | Đầu vào (director / research / strategy), trạng thái mặc định | Trả về y hệt | Đầu vào (director / research / strategy), tắt bộ nhớ đệm | Trả về y hệt | Phải sửa (mặc định / tắt bộ nhớ đệm) |
|---|---|---|---|---|---|
| `v2-01` | 1 / 1 / 1 | không | 1 / 1 / 1 | có | 3/3 / 3/3 |
| `v2-03` | 1 / 1 / 1 | không | 1 / 1 / 1 | có | 3/3 / 3/3 |
| `v2-05` | 1 / 1 / 1 | không | 1 / 1 / 1 | có | 3/3 / 3/3 |
| `v2-07` | 1 / 1 / 2 | không | 1 / 1 / 1 | có | 3/3 / 3/3 |
| `v2-09` | 1 / 1 / 1 | có | 1 / 1 / 1 | có | 3/3 / 3/3 |

Cả 8 brief, mỗi trạng thái 24 lần chạy và 72 lượt gọi, 0 lượt lỗi: trạng thái mặc định có 5/8 brief một phiên bản đầu vào ở cả ba vai và 2/8 brief mô hình trả về y hệt; trạng thái tắt bộ nhớ đệm có 8/8 và 8/8. Máy chủ báo dùng lại 0 token ở cả 72 lượt của trạng thái tắt bộ nhớ đệm.
Chất lượng: 24/24 bản đầu phải sửa ở trạng thái mặc định và 24/24 ở trạng thái tắt bộ nhớ đệm; lỗi lặp ở ba trường 38 so với 45. Kết quả rà dẫn chứng (mặc định / tắt bộ nhớ đệm): verified 168 / 171, editorial 99 / 99, chưa giải quyết 118 / 129, needs_correction 16 / 15, mâu thuẫn 9 / 3.
Chi phí (mặc định / tắt bộ nhớ đệm): 60 131 / 60 123 token vào, 8 075 / 8 037 token ra; mỗi lượt gọi trung bình 4,25 / 5,63 giây; mỗi lần chạy trung bình 12,76 / 16,89 giây.
Số của trạng thái tắt bộ nhớ đệm cho cả tám brief nằm ở `$W/evidence/AD-35/cold/benchmark.json`: 8 brief, 24 lần chạy, 24 bản phải sửa, 8 brief trả về y hệt.
So với lần chạy 1 của trạng thái mặc định (cùng digest yêu cầu): ba lần chạy tắt bộ nhớ đệm cho cùng đầu ra ở 20 trên 24 cặp brief × vai; khác ở `materials-01` (vai strategy), `agency-01` (vai strategy), `v2-03` (vai strategy), `v2-07` (vai strategy). Lần chạy 1 của trạng thái mặc định vì thế không dùng được làm mốc cho trạng thái tắt bộ nhớ đệm; chỉ phép đo có kiểm soát mới là mốc.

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
- Hành trình đo của lượt 20:56 (mục 3 đến 6) không ghi số token máy chủ đã dùng lại ở mỗi lượt gọi, nên không biết mỗi lượt ở trạng thái máy chủ nào. Phép đo cho thấy đầu ra và cả số chất lượng phụ thuộc trạng thái đó (bảng cuối mục 4). Ở `seller-01` (strategy), `v2-07` (strategy), vai nhận hai phiên bản đầu vào nên ba lần chạy cho ba đầu ra khác nhau.
- Trạng thái tắt bộ nhớ đệm đo trong hai phiên: ba brief của cổng ở lượt 22:15 (27 lượt gọi) và năm brief đóng băng ở lượt 23:01 (45 lượt gọi). Mục 3 và mục 6 vẫn là số của trạng thái mặc định; số của trạng thái tham chiếu cho cả tám brief ở cuối mục 4.
- Một trong 30 lượt gọi của lượt 22:15 bị lỗi công cụ sau khi máy chủ đã trả lời nên văn bản đầu ra không được lưu; chỉ còn nhật ký máy chủ (888 token prompt phải tính, 101 token sinh ra; `$W/evidence/AD-35/cold/call-28-server-log.txt`). Lượt đó định đối chứng phép đo AD-48 (cùng thân, thứ tự khai báo, tắt bộ nhớ đệm); đối chứng đó vì thế chưa đo lại ở lượt này.
- Chất lượng chỉ được rà soát bằng máy của sản phẩm; chưa có người chấm, nên không có điểm cho các tiêu chí cần người.
- Phép đếm «giá trị của mô hình xuất hiện trong bản cho khách» ra 16 lần: 13 lần là tên địa bàn (5 tên: Huế, Hà Nội, Hạ Long, Hải Phòng, Pleiku) và 3 lần chép nguyên văn dữ kiện mô tả của brief (có và không có dấu chấm cuối, theo brief). Phép đếm không phân biệt được chữ mô hình tự viết với chữ chép từ brief, nên con số này không dùng làm bằng chứng.
- Năm brief holdout không có trường hành động mua; hành động được suy ra từ tên kênh theo bảng trong `tests/holdout_brief.py`.
- Trạng thái dừng là chờ QA; hành trình ký, QA và chia sẻ không nằm trong lượt đo này.

## 8. Vì sao cùng một đầu vào cho nhiều đầu ra (đo thẳng ở AD-48 và ở lượt 22:15)

Số ở mục này do script đọc từ `$W/evidence/AD-48/summary.json`: 30 lượt gọi gửi thẳng tới máy chủ mô hình ghim qua loopback, trong hạn mức 30 của phiếu AD-48. Phép đo gửi lại thân yêu cầu dựng lại từ dữ kiện đã lưu: 72 thân dựng lại được và khớp digest chuẩn đã lưu. Digest chuẩn không phân biệt thứ tự khóa; ở 48 trên 72 thân, thứ tự các thuộc tính trong schema khác thứ tự ứng dụng gửi (cuối mục này). Mọi yêu cầu có nhiệt độ 0 và hạt giống 42 do cổng nối thêm.

- Cùng một thân yêu cầu thì trạng thái của máy chủ quyết định đầu ra. Máy chủ (`llama.cpp` bản `b12648-44d50873`, chạy CPU, một slot) giữ kết quả tính toán prompt trong một bộ nhớ đệm tồn tại lâu hơn yêu cầu: lượt đầu tiên của phép đo gửi lại một prompt đã dùng cách đó 46 phút và máy chủ báo dùng lại 887 trên 888 token. Xen một prompt khác (vai director của cùng brief) vào giữa không đổi kết quả.
- Tắt bộ nhớ đệm cho từng yêu cầu (`cache_prompt: false`) thì máy chủ tính lại toàn bộ prompt, và cùng một yêu cầu cho một đầu ra khác ở hai trong ba yêu cầu được gửi lại.

| Yêu cầu được gửi lại | Dùng lại bộ nhớ đệm | Tắt bộ nhớ đệm | Đầu ra có đổi giữa hai trạng thái | Trường đổi |
|---|---|---|---|---|
| `seller-01`, vai research, 888 token | 6 lượt, 1 đầu ra, 3,22 đến 3,41 giây, thêm 3 lượt xen kẽ cho cùng đầu ra | 6 lượt, 1 đầu ra, 5,08 đến 5,48 giây, thêm 4 lượt, 1 đầu ra, 5,06 đến 5,51 giây sau khi máy chủ đã xử lý các prompt khác | có | `buyer_problem`, `evidence_needed` |
| `v2-05`, vai strategy, 1 036 token | 2 lượt, 1 đầu ra, 5,34 đến 5,41 giây | 2 lượt, 1 đầu ra, 7,55 đến 7,56 giây | có | `measurable_action`, `measurement_method`, `positioning`, `test_hypothesis` |
| `agency-01`, vai research, 900 token | 2 lượt, 1 đầu ra, 3,00 đến 3,12 giây | 2 lượt, 1 đầu ra, 5,12 đến 5,17 giây | không | — |

- Trong một trạng thái, máy chủ tất định: dùng lại bộ nhớ đệm cho cùng một đầu ra ở 9 lượt; tắt bộ nhớ đệm cho cùng một đầu ra ở 10 lượt, kể cả 4 lượt lặp lại sau khi máy chủ đã xử lý các prompt khác.
- Vai director chỉ chọn trong danh sách có sẵn nên không đổi: 3 lượt gửi lại cho đúng kết quả của lượt benchmark.
- Đầu ra của lượt benchmark không trùng với cả hai trạng thái này ở cả ba yêu cầu. Nguyên nhân đo ở lượt 22:15, ở cuối mục này: phép đo AD-48 gửi một thân được tuần tự khác. Hành trình đo của lượt benchmark không ghi số token máy chủ đã dùng lại ở mỗi lượt, nên không tra được trạng thái của các lượt đó.
- Chưa đo: cơ chế số học khiến dùng lại và tính lại cho kết quả khác nhau. Hợp lý là khác biệt dấu phẩy động giữa hai đường tính toán lật một điểm gần hòa ở những trường tự do (các bản khác nhau ở chỗ có dấu chấm hay không, «có thể cần», «cần», «không biết»); đây là suy giải, chưa có số logit.
- Phí nhà cung cấp 0; 26 410 token vào, 3 295 token ra cho 30 lượt gọi. Tắt bộ nhớ đệm làm mỗi lượt chậm hơn: research 3,22 đến 3,41 giây so với 5,08 đến 5,48 giây; strategy 5,34 đến 5,41 giây so với 7,55 đến 7,56 giây.
- Quyết định cho benchmark: độ ổn định của mô hình được đo và báo theo trạng thái máy chủ có tên, lấy trạng thái tắt bộ nhớ đệm làm mốc, và mỗi lượt gọi phải ghi số token máy chủ dùng lại; cổng «một phiên bản đầu vào ở mỗi vai» chỉ là cổng về đầu vào. Công cụ: `scripts/model_replay.py`.

**Vì sao phép đo trực tiếp không cho lại đầu ra của benchmark (đo ở lượt 22:15).**

Máy chủ buộc đầu ra liệt kê các thuộc tính theo đúng thứ tự chúng xuất hiện trong schema của yêu cầu, và đổi thứ tự thì đầu ra đổi. Quan sát: cả 144 đầu ra của hành trình ở hai trạng thái liệt kê trường theo thứ tự ứng dụng gửi. Ứng dụng đọc thân yêu cầu từ PostgreSQL (kiểu `jsonb`, sắp khóa theo độ dài rồi theo byte) nên với research gửi segment`, `source_ids`, `buyer_problem`, `evidence_needed`, `research_question; phép đo AD-48 gửi thân dựng lại giữ thứ tự khai báo của gói kỹ năng, khác ở 48 trên 72 thân (toàn bộ thân research và strategy; thân director trùng thứ tự nên trùng cả đầu ra). Số do script đọc từ `$W/evidence/AD-35/cold/key-order-test.json`.

| Yêu cầu `seller-01`, tắt bộ nhớ đệm | Thứ tự thuộc tính khi gửi | Đầu ra | Xuất hiện ở |
|---|---|---|---|
| research | khai báo (phép đo AD-48) | `c7a6b64f6837` | 10 lượt của phép đo AD-48; không gửi lại ở lượt 22:15 (mục 7) |
| research | của ứng dụng (1 lượt, lượt 22:15) | `177950fa56ec` | ba lần chạy tắt bộ nhớ đệm của hành trình và lần chạy 1 của benchmark |
| strategy | của ứng dụng (1 lượt, lượt 22:15) | `683cf91f8cc5` | ba lần chạy tắt bộ nhớ đệm của hành trình và lần chạy 1 của benchmark |

Hai lượt kiểm tra gửi bằng cùng hàm `send` của phép đo, chỉ khác thứ tự khóa; máy chủ báo dùng lại 0 token. Vậy câu «cùng yêu cầu `seller-01` research đã cho 4 đầu ra khác nhau» của AD-48 đọc đúng thế này: bốn đầu ra tính theo digest chuẩn, nhưng hai trong bốn là trả lời của một thân được tuần tự khác. Tách ra: thân của ứng dụng cho `177950fa56ec` khi tắt bộ nhớ đệm và `a48a33bb7df1` ở hai lần chạy sau của benchmark (trạng thái máy chủ của chúng không được ghi); thân dựng lại cho `c7a6b64f6837` khi tắt bộ nhớ đệm và `ea76da7e2e23` khi dùng lại.
- Hệ quả cho cách đo: digest chuẩn của yêu cầu không cho biết hai thân có được gửi giống nhau không, mà thứ tự thuộc tính đổi đầu ra. Trong đường ứng dụng thứ tự này cố định (do cách nơi lưu trữ sắp khóa) nên các lần chạy của benchmark so được với nhau; một công cụ đo ngoài ứng dụng phải gửi đúng thứ tự của ứng dụng mới so được với các lần chạy. Ghi ở AD-51 (mục 9).

## 9. Việc sinh ra từ lượt đo

- AD-48: đã đo thẳng ở lượt 21:45; kết quả ở mục 8.
- AD-49: 10/25 brief WF-03 của holdout không vào được quy trình vì đơn vị bán «service». Đã quyết ngày 02/01/2027: giữ bộ đề và giữ quy tắc đơn vị; brief đi qua bước làm rõ có sẵn của sản phẩm (`docs/business-profile/C3-UNIT-CLARIFICATION.md`). Hai brief còn thiếu đã đo ở mục 11.
- AD-50: có bắt máy chủ không dùng bộ nhớ đệm prompt ở lần chạy nghiệm thu không. Lợi: cùng một yêu cầu cho cùng một đầu ra bất kể lịch sử máy chủ. Giá: mỗi lượt gọi chậm hơn khoảng hai giây. Đổi `app/workforce_gateway.py` là tệp đóng băng nên thuộc chủ dự án quyết.
- AD-51: thứ tự các thuộc tính trong schema của yêu cầu đổi đầu ra của mô hình (mục 8), mà ứng dụng đang nhận thứ tự đó từ cách PostgreSQL sắp khóa, không từ một quyết định trong mã. Cần: hành trình đo ghi thứ tự trường của mỗi đầu ra và so với thứ tự trong yêu cầu; công cụ gửi lại gửi đúng thứ tự của ứng dụng; chủ dự án quyết có ghim thứ tự này tường minh ở nơi dựng schema hay không.

## 10. Thách thức dành cho người phản biện

1. Tám brief thay vì mười có thể hiện thiếu hai nhóm người ở phần holdout. Có nên dừng kết luận ở «ba nhóm người có brief chạy được»?
2. Mỗi brief chỉ ba lần chạy, và đầu ra đổi theo trạng thái máy chủ. Có đủ để nói «24/24 bản phải sửa» cho model, hay chỉ cho 24 lần chạy này?
3. «Phải sửa» lấy theo rà soát của sản phẩm. Nếu rà soát bắt sai thì tỉ lệ này sai theo; chưa ai đối chiếu bằng mắt.
4. Hành động mua của brief holdout do tôi suy ra từ tên kênh. Nếu suy ra khác thì đầu vào của mô hình khác.
5. Đơn vị bán «service» bị từ chối là hạn chế đúng của hợp đồng dữ kiện hay là bộ đề cũ không khớp quy trình mới? Câu trả lời quyết định sửa gì.
6. Hạt giống và nhiệt độ 0 không đủ cho kết quả tái lập được. Có nên bắt máy chủ không dùng bộ nhớ đệm prompt trong mọi lần chạy nghiệm thu (AD-50), chấp nhận mỗi lượt chậm hơn khoảng hai giây?
7. Phép đo trực tiếp gửi lại ba yêu cầu, mỗi trạng thái tối đa mười lượt, trong một phiên. Có đủ để nói «trong một trạng thái thì tất định»?
8. Phép đo AD-48 so các đầu ra với một thân được tuần tự khác (mục 8), và đối chứng cho thân theo thứ tự khai báo chưa gửi lại được ở lượt 22:15. Phép đo cũng không ghi thời điểm của từng lượt gọi vào tệp bằng chứng (lấy từ thời điểm sửa của log). Có nên làm công cụ đó ghi đúng thứ tự và thời điểm trước khi dùng lại?
9. Đầu ra của mô hình phụ thuộc thứ tự thuộc tính trong schema của yêu cầu, mà ứng dụng đang nhận thứ tự đó từ cách PostgreSQL sắp khóa. Nếu đổi nơi lưu trữ hoặc cách tuần tự thì đầu ra đổi mà không ai đổi trọng số hay lời dẫn. Có nên ghim thứ tự này tường minh (AD-51), và cổng «một phiên bản đầu vào» có phải kể cả thứ tự gửi không?
10. Cổng chỉ đạt ở trạng thái tắt bộ nhớ đệm prompt, mà ứng dụng chạy ở trạng thái mặc định và AD-50 chưa quyết. «Đầu vào tái lập được» có được tính là đã chứng minh cho lần chạy thật của sản phẩm không? Cập nhật ngày 02/01/2027: máy chủ nay mở không dùng bộ nhớ đệm (AD-50), xem mục 11.
11. Ở trạng thái mặc định, 3 brief đóng băng (`v2-01`, `v2-03`, `v2-05`) có đúng một phiên bản đầu vào ở cả ba vai mà strategy vẫn cho hai đầu ra khác nhau trong ba lần chạy. Sản phẩm chạy ở trạng thái này, nên một lần chạy bất kỳ cho một trong nhiều tài liệu khả thi. Tài liệu đến tay người nhận có nên ghi điều đó không? Cập nhật ngày 02/01/2027: máy chủ nay mở không dùng bộ nhớ đệm (AD-50), xem mục 11.

## 11. Lượt đo ngày 02/01/2027: đủ mười brief

Nguồn: `$W/evidence/AD-35/T13/` (`benchmark.json`, `table.json`, `replay-check.json`, `review-check.json`, `template-sameness.json`, các tệp `server-off/run-*.json`; script `combine.py`, `compare_review.py`, `template_sameness.py`). Mã đo: commit `eb46639d`. Mức L3 trong lab.

**Điều kiện.** Cùng model và cùng bản dựng máy chủ với tháng 12. Máy chủ nay mở sẵn ở trạng thái không dùng lại bộ nhớ đệm prompt (AD-50), nên yêu cầu không cần thêm cờ. Lời gọi đi đúng đường của tiến trình làm việc trong sản phẩm (`system_guards.receive`). Mười lăm lần chạy, 45 lượt gọi, 0 lỗi, máy chủ dùng lại 0 token ở cả 45 lượt.

**Vì sao ghép được với số cũ.**

1. Ứng dụng hôm nay vẫn dựng đúng 24/24 yêu cầu của tám brief cũ, cùng digest và cùng thứ tự trường. Thứ tự trường của lượt cũ được suy ra: tệp cũ chỉ lưu câu trả lời, và máy chủ viết các trường theo thứ tự của yêu cầu.
2. Với cùng câu trả lời, phép rà của sản phẩm hôm nay cho cùng kết quả ở 8/8 brief.
3. Nhóm gateway gửi lại 24 yêu cầu đó tới máy chủ mới: 24/24 trả về đúng kết quả đã lưu (`$W/evidence/AD-50/T13/stored-24.json`).
4. Ba brief của cổng được chạy lại hôm nay: 9/9 lần chạy có cùng yêu cầu, cùng văn bản và cùng kết quả rà với lượt tháng 12.

**Mỗi brief một dòng.** Ba lần chạy của một brief cho ba văn bản y hệt ở 10/10 brief. Ba lần đó cho thấy kết quả lặp lại được, không phải ba mẫu độc lập. Vì vậy các số chất lượng tính theo brief, n = 10.

| Brief | Bộ | Nhóm người | Ngày đo và cách tắt bộ nhớ đệm | Đơn vị đã làm rõ | Lỗi rà | Câu chưa giải quyết | Câu khác nhau trong năm ô | Ô trùng bản soạn sẵn | Token vào / ra |
|---|---|---|---|---|---|---|---|---|---|
| `v2-01` | đóng băng | seller | 11/12/2026, cờ trong yêu cầu | — | 1 | 5 | 4/5 | 5/11 | 2465 / 345 |
| `v2-03` | đóng băng | materials | 11/12/2026, cờ trong yêu cầu | — | 3 | 4 | 3/5 | 5/11 | 2479 / 301 |
| `v2-05` | đóng băng | service | 11/12/2026, cờ trong yêu cầu | — | 2 | 5 | 3/5 | 6/11 | 2488 / 312 |
| `v2-07` | đóng băng | inhouse | 11/12/2026, cờ trong yêu cầu | — | 0 | 8 | 4/5 | 5/11 | 2477 / 382 |
| `v2-09` | đóng băng | agency | 11/12/2026, cờ trong yêu cầu | — | 2 | 6 | 2/5 | 5/11 | 2478 / 316 |
| `seller-01` | holdout | seller | 02/01/2027, cờ khi mở máy chủ | — | 3 | 5 | 1/5 | 5/11 | 2536 / 362 |
| `materials-01` | holdout | materials | 02/01/2027, cờ khi mở máy chủ | — | 2 | 6 | 2/5 | 5/11 | 2531 / 334 |
| `service-01` | holdout | service | 02/01/2027, cờ khi mở máy chủ | lượt | 2 | 5 | 2/5 | 6/11 | 2551 / 317 |
| `inhouse-01` | holdout | inhouse | 02/01/2027, cờ khi mở máy chủ | người | 1 | 7 | 3/5 | 5/11 | 2582 / 338 |
| `agency-01` | holdout | agency | 02/01/2027, cờ khi mở máy chủ | — | 2 | 4 | 2/5 | 5/11 | 2587 / 327 |

Cộng mười brief: 18 lỗi rà (9 ở giả thuyết thử, 7 ở lý do, 2 ở định vị). Kết quả rà dẫn chứng: verified 71, editorial 42, chưa giải quyết 55, needs_correction 5, mâu thuẫn 1. Ô trùng bản soạn sẵn: 52/110. Cả 30 lần chạy: 75522 token vào, 10002 token ra, phí nhà cung cấp 0.

Cột «Câu khác nhau trong năm ô» so nguyên văn, bỏ dấu câu cuối. Phép rà của sản phẩm thì tính cả dấu câu cuối, nên bỏ sót một câu chép ở `v2-07`: giả thuyết thử trùng vấn đề của người mua, chỉ thiếu dấu chấm.

**Hai brief mới.**

- `service-01`: cả câu hỏi nghiên cứu, lý do và giả thuyết thử đều là «Khách có thể cần xác nhận thiết bị dân dụng trước khi quyết định».
- `inhouse-01`: định vị là tên chỉ số «Yêu cầu đã xác nhận cho INH-101». Cách đo là một câu chép từ tiêu chí bàn giao: «Bàn giao thông tin đủ để người nhận thực hiện bước tiếp theo.» Lý do viết bằng tiếng Anh. Danh sách lỗi của phép rà không có dòng nào cho ô này; ô chỉ được xếp là «chưa giải quyết».
- Cả hai đi qua bước làm rõ trước khi chạy: «117.000 VND/lượt» thành đơn vị lượt, «137.000 VND/người» thành đơn vị người. Giá, số lượng và điều kiện giữ nguyên. Thời gian của người ở bước này chưa đo.

**Thời gian.** Hai ngày đo không ghép được: máy lab hôm nay chạy nhiều việc cùng lúc. Trung bình mỗi lượt gọi 5,566 giây ở năm brief của tháng 12 và 14,112 giây ở năm brief hôm nay.

### Cách đọc câu cổng của AD-46

Câu cổng giữ nguyên từng chữ: ba brief holdout đều cho một phiên bản đầu vào ở cả ba vai, F1 là dữ kiện mô tả, F2 là dữ kiện giá.

| Trạng thái máy chủ | Kết quả |
|---|---|
| Mặc định, trước AD-50 | Chưa đạt, 1/3 brief |
| Tắt bộ nhớ đệm bằng cờ trong yêu cầu, 11/12/2026 | Đạt, 3/3 brief |
| Mở máy chủ không dùng bộ nhớ đệm (AD-50), đúng đường gọi của sản phẩm, 02/01/2027 | Đạt, 3/3 brief; tính cả `service-01` và `inhouse-01` thì 5/5 |

Cách đọc đề xuất: câu cổng được xét ở trạng thái mà sản phẩm chạy, và kết quả luôn ghi kèm tên trạng thái. Lý do: đầu vào của vai strategy có chứa đầu ra của vai research, nên bộ nhớ đệm của máy chủ cũng làm đầu vào đổi. Trước AD-50, trạng thái của sản phẩm là mặc định, nên lúc đó câu cổng chưa đạt. Sau AD-50, trạng thái của sản phẩm là không dùng bộ nhớ đệm, nên câu cổng đạt. Nếu AD-50 bị hoàn nguyên thì kết quả trở lại chưa đạt.

Câu cổng chỉ nói về đầu vào: cùng một brief thì các vai nhận cùng một yêu cầu. Câu này không nói bản nháp có tốt không. Việc model trả về cùng văn bản được in riêng, không tính vào câu cổng. Công cụ cũ gộp hai điều này; công cụ mới tách ra, và hai kết quả cũ tính lại vẫn như trước.

### Còn thiếu

- Người làm Marketing chấm bản nháp, và thời gian sửa của người.
- Một model ứng viên thật để so.
- Tám brief còn lại có đơn vị `service` chưa chạy. Thẻ giá của chúng ghi cùng hai kiểu đơn vị với hai brief đã chạy.
- Mã đo `eb46639d` chưa có thay đổi của AD-51. Sau khi ghép mã, cần chạy lại phép so yêu cầu, không tốn lượt gọi: `AMC_BENCHMARK_REPLAY=<$W/evidence/AD-35/cold> AMC_BENCHMARK_EVIDENCE=<thư mục mới> pytest tests/browser_strategy_benchmark.py -k recorded_requests`.

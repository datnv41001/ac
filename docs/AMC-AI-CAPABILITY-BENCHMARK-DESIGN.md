# AMC AI Capability Benchmark · thiết kế theo 21 tiêu chí

Hạng mục AD-34, ngày 11/12/2026. Mức L3: tài liệu dựa trên đọc và đếm tệp trong repo bằng script; lượt này không gọi mô hình, không chạy benchmark, không tạo số đo mới. Mọi con số dưới đây đã nằm sẵn trong một tệp và có ghi nơi đọc.

## 1. Benchmark trả lời câu hỏi gì

Với mỗi vai và mỗi workflow, ba câu hỏi: tiêu chí nào đã đo được bằng máy, tiêu chí nào đã có thang chấm nhưng còn thiếu người chấm, tiêu chí nào chưa có gì để đo. Kết quả dùng cho lượt benchmark (AD-35) và gói chọn mô hình (AD-36) để không dựng lại công cụ đã có và không bỏ sót tiêu chí.

Phép đo hiện có tập trung vào hai workflow WF-03 (chiến lược) và WF-13 (nội dung, tìm kiếm) của cụm C3. Bảng ở mục 3 vì thế nói về các vai chạy hai workflow này.

Năm nguyên tắc, lấy từ phần H và phần K của Master Instructions:

1. Kiểm kê và dùng lại trước khi tạo mới. Một công cụ chỉ được viết mới khi cột "phần phải xây" của tiêu chí đó ghi rõ chưa có gì thay thế.
2. Giữ bản trả về đầu tiên (gọi tắt bản đầu) và cả lần thất bại. Tác vụ không có bản giao nhận điểm 0, theo quy tắc đã ghi trong `tests/evaluation/c3/SCORING.md`.
3. Luôn có nhánh tất định làm đáy so sánh: bộ soạn Studio trong `app/c3_studio.py`.
4. Điểm máy và điểm của người chấm in thành hai cột, không cộng chung. Một mô hình, một phiên tự chấm không phải phản biện độc lập.
5. Chưa có điểm tổng hợp. Trọng số giữa các tiêu chí do chủ dự án quyết.

## 2. Tài sản đánh giá đã có

### 2.1 Số đếm

- `docs/evaluation`: 849 tệp được Git theo dõi, trong đó 10 tệp ở gốc. Đếm bằng `git ls-files` trong lượt này.
- `tests/evaluation`: 94 tệp được Git theo dõi; 25 tệp ở thư mục `tests/evaluation/c3/`, 7 tệp ở gốc. Cùng cách đếm.
- 52 đường dẫn dẫn tới tài sản được kiểm tồn tại bằng script; không thiếu đường dẫn nào.
- Các tệp nén (zip, gzip) và artifact của CI không được mở trong lượt này.

### 2.2 Dữ liệu

- Bộ holdout 50 brief tiếng Việt, tổng hợp: `tests/evaluation/c3/holdout-v1.json`. Năm nhóm người (seller, materials, service, agency, inhouse), mỗi nhóm 10 brief; WF-03 25 brief, WF-13 25 brief; mỗi brief 23 trường, trong đó có `objective`, `facts`, `gaps`, `hypotheses`, `unsupported_example`, `evaluation_notes`.
- Bộ 10 brief đóng băng, một brief cho mỗi ô (5 nhóm người × 2 workflow): `tests/evaluation/c3/qualification-v2.json`.
- Năm ca dùng khi phát triển: `tests/evaluation/c3/cases.json` (số ca lấy theo câu chữ của `tests/evaluation/c3/SCORING.md`).
- Bộ handoff có đáp án của phòng: `tests/evaluation/department/handoff-v2/gold.json`, 24 ca, mỗi ca có nhãn kỳ vọng và câu hỏi được chấp nhận (ví dụ nhãn `clarify_policy`).
- Một ca đo tính toàn vẹn KPI với 5 đột biến: `tests/evaluation/kpi_integrity/holdout.json`.

### 2.3 Thang chấm

- Sáu tiêu chí, mỗi tiêu chí 0 hoặc 1: `tests/evaluation/c3/SCORING.md` (Dữ kiện sản phẩm; Phạm vi và điều kiện; Truy được nguồn; Hữu ích với người mua; Chuyên môn Marketing; Tuyên bố có căn cứ).
- Tám tiêu chí cho pilot: `docs/evaluation/C3-HOLDOUT-AND-PILOT.md` (Đúng dữ kiện; Phạm vi áp dụng; Nguồn thực sự hỗ trợ; Hữu ích cho người mua; Chuyên môn; Khẳng định thiếu căn cứ; Đạt lần đầu; Thời gian và chi phí).
- Sáu slug cho chuyên viên: RUBRIC trong `tests/evaluation/c3/build_practitioner_pilot.py`; phiếu trống `tests/evaluation/c3/pilot-form.json`; cách giao pilot trong `docs/evaluation/C3-PRACTITIONER-KIT.md`.
- Thang của chuyên viên cho bộ semantic: `tests/evaluation/department/semantic-v1/SPECIALIST-RUBRIC.md` (sáu dòng tiêu chí).

### 2.4 Công cụ không gọi mô hình

Các công cụ sau nhập chỉ thư viện chuẩn của Python (kiểm bằng cách liệt kê lệnh import), nên chạy lại được mà không tốn lượt gọi:

- `tests/evaluation/c3/summarize_qualification.py`: kiểm biên lai của bộ holdout đã đóng băng.
- `tests/evaluation/c3/compare_repeats.py`: so hai lượt đo của ca 01 và 02 ở mỗi nhóm người.
- `tests/evaluation/c3/product_qualification_summary.py`: tóm tắt biên lai Studio.
- `tests/evaluation/c3/structured_fact_audit.py`: chấm phần dựng dữ kiện thương mại.
- `tests/evaluation/c3/review_packet.py` và `tests/evaluation/c3/score_review.py`: làm gói chấm mù (ẩn nhánh) rồi kiểm digest và ghép điểm.
- `tests/evaluation/c3/verify_receipts.py`: kiểm biên lai kỹ thuật gắn với SHA.
- `tests/evaluation/rs02_replay.py`: so ngoại tuyến các câu trả lời đã lưu của RS-01.
- `tests/evaluation/research_instruction_budget.py`: đếm token bằng từ điển của trọng số, không sinh.
- `scripts/strategy_stability.py`: độ ổn định giữa các lần chạy của WF-03 (thêm ở AD-25); `tests/test_strategy_stability.py` nằm trong bộ mặc định.
- `scripts/strategy_study.py`: chạy trong CI ở `.github/workflows/ci.yml`.

### 2.5 Công cụ có gọi mô hình (chỉ chạy khi phiếu ở mục 8 có ngân sách)

- `tests/evaluation/c3/run_comparison.py`: chạy qua API, dispatcher, worker và deliverable trên một cơ sở dữ liệu thử riêng.
- `tests/evaluation/c3/qualification.py`: gọi mô hình cục bộ qua pool giới hạn; CI chạy với `c3-model-receipts`.
- `tests/evaluation/c3/internal_qualification.py`: chạy nhiệm vụ nội bộ qua sản phẩm; CI chạy với `c3-internal-receipts`.
- `tests/evaluation/rs01_study.py`: nghiên cứu cách ra lệnh cho WF-03.
- `docs/evaluation/C3_STRONGER_ROLE.md`: so vai chạy bằng mô hình 7B với bản 0.5B của cùng một brief tổng hợp.

### 2.6 Kết quả đã khóa (không sửa, chỉ đọc lại)

- `docs/evaluation/C3-QUALITY-RESULTS.md`: "AI đánh giá **0/10 có thể nhận dùng ngay**" trên mười bản.
- `docs/evaluation/c3-product-v2/RESULTS.md`: "hai agent chuyên môn đánh giá 0/8 bản Qwen 0.5B và 2/8 bản tất định có thể dùng ngay. Mỗi bài được một agent đọc. Chưa có phiếu của người làm Marketing."
- `docs/evaluation/rs02/README.md`: điểm rubric 17/48 và 24/48 cho hai nhánh; "Mỗi nhánh chỉ đạt 1/8 ở tiêu chí câu hỏi và bằng chứng nghiên cứu."
- `docs/evaluation/rs01/README.md`: 24 lượt gọi, 13 627 token vào, 2 518 token ra, 128,031 giây.
- `docs/evaluation/department-study/RESULTS.md`: 84 câu đối chiếu điều khoản và 24 sản phẩm viết thuộc sáu nhiệm vụ Marketing; "Giữ Commercial GA ở mức NO-GO."
- `docs/evaluation/kpi-integrity/RESULTS.md`: 19/19 ca hồi quy cục bộ.
- `docs/evaluation/buyer-journey-v1/RESULTS.md`: 10/10 cặp so sánh ngoại tuyến; 120/120 phép kiểm trên khối điều kiện.

### 2.7 Sổ năng lực và CI

- `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`: một bảng 43 dòng, ba cột (năng lực Mission; công việc đã có bằng chứng; mức và phần còn thiếu); 25 dòng nhắc tới mã workflow WF-. Sổ xếp theo năng lực Mission, không theo 21 tiêu chí của vai.
- `.github/workflows/ci.yml`: dòng 24 chạy `scripts/strategy_study.py`; dòng 393 chạy `tests/evaluation/c3/qualification.py` với `c3-model-receipts`; dòng 403 chạy `tests/evaluation/c3/internal_qualification.py` với `c3-internal-receipts`; các dòng 412 đến 415 chạy các chế độ nghiên cứu.

### 2.8 Số đo của AD-25 dùng lại được

Từ `scripts/strategy_stability.py` trên một brief, một mô hình, năm lần chạy: 5/5 hoàn thành; 15 lượt gọi, 0 lượt lỗi; mỗi lần chạy 2 301 đến 2 308 token vào và 257 đến 273 token ra; mỗi lượt gọi trung bình 3,216 giây (chậm nhất 6,438 giây), mỗi lần chạy trung bình 17,2 giây; kết quả rà soát dẫn chứng 35 `verified`, 20 `editorial`, 30 `unresolved`; 5/5 bản đầu cần sửa. Mẫu này rất nhỏ: một brief.

## 3. Bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây

Ba mức dùng trong bảng:

- «có»: đã có công cụ máy và số đo cho đúng tiêu chí này.
- «có một phần»: có dữ liệu, thang chấm hoặc tín hiệu liên quan, chưa thành điểm cho tiêu chí.
- «chưa có»: chưa có công cụ, dữ liệu lẫn thang chấm riêng.

Cột "đo được gì hôm nay" chỉ kể số đã có trong tệp. "Đọc mù" nghĩa là người chấm không biết bản thuộc nhánh nào; gói làm bởi `tests/evaluation/c3/review_packet.py`.

| Tiêu chí | Dụng cụ và dữ liệu đã có | Đo được gì hôm nay | Phần phải xây | Cách tính điểm đề xuất |
|---|---|---|---|---|
| 1. hiểu mục tiêu | Trường `objective` trong 50 brief của `tests/evaluation/c3/holdout-v1.json`; rà soát dẫn chứng và lỗi chất lượng trên bản đầu, gom bởi `scripts/strategy_stability.py`. | «có một phần». Máy cho hai tín hiệu gián tiếp: bản đầu có chép nguyên lời mục tiêu không (lý do `repetition`, gặp ở 5/5 bản của AD-25) và có bao nhiêu câu chưa kiểm được. Chưa có điểm "hiểu đúng mục tiêu". | Kiểm tra máy "mọi giá trị nêu ra (KPI, kênh, địa bàn) phải có trong brief"; một mục chấm mù "bản giao trả lời đúng mục tiêu của brief". | Tỉ lệ bản đầu không chép lời mục tiêu và không nêu giá trị ngoài brief (máy); tỉ lệ bản được chấm là trả lời đúng mục tiêu (đọc mù). |
| 2. hiểu nghiệp vụ marketing | Mục "Chuyên môn Marketing" trong `tests/evaluation/c3/SCORING.md`; mục "Chuyên môn" trong `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`; slug `chuyen_mon` trong `tests/evaluation/c3/build_practitioner_pilot.py`; gói mù và chấm đối chiếu; `docs/evaluation/C3-PRACTITIONER-KIT.md`. | «có một phần». Thang chấm và công cụ làm gói mù đã đủ. Điểm đã lưu do AI chấm; kết quả đã khóa ghi "Chưa có phiếu của người làm Marketing." | Không viết công cụ mới. Cần người chấm thật, hoặc một giám khảo là mô hình với ngân sách riêng và nhãn rõ. | 0/1 cho mục chuyên môn trên mỗi bản đầu, tách theo workflow và theo loại người chấm. |
| 3. hiểu doanh nghiệp | Các trường `company`, `brand`, `product`, `sku`, `facts`, `market`, `region` trong 50 brief; mục "Dữ kiện sản phẩm" và "Phạm vi và điều kiện" của `tests/evaluation/c3/SCORING.md`; `tests/evaluation/c3/structured_fact_audit.py`. | «có một phần». Máy chấm được phần hệ thống dựng lại dữ kiện thương mại. Với phần vai tự viết chỉ có số câu chưa kiểm được. Phần hiểu bối cảnh doanh nghiệp ngoài dữ kiện chưa có thang. | Tách trong biên lai trường vai tự viết và trường hệ thống chèn (yêu cầu đã ghi trong `tests/evaluation/c3/SCORING.md`); thêm một mục chấm "dùng đúng bối cảnh doanh nghiệp của brief". | Tỉ lệ dữ kiện đúng trên dữ kiện nêu ra (máy, phần hệ thống); 0/1 cho hai mục dữ kiện và phạm vi (đọc mù, phần vai viết). |
| 4. hiểu khách hàng | Trường `audience`, `hypotheses`, `gaps`, `persona` của 50 brief; mục "Hữu ích với người mua" của `tests/evaluation/c3/SCORING.md`; `docs/evaluation/buyer-journey-v1/RESULTS.md`. | «có một phần». Dữ liệu đủ năm nhóm người và thang chấm có. Kết quả hành trình người mua (10/10 cặp so sánh ngoại tuyến) đo sản phẩm, không đo phần vai hiểu khách hàng. | Chưa cần dữ liệu mới; cần in điểm mục "hữu ích" theo nhóm người. | 0/1 cho mục hữu ích; tỉ lệ đạt in cho từng nhóm người và workflow. |
| 5. nghiên cứu thông tin | Hai nguồn cho mỗi brief (theo `tests/evaluation/c3/SCORING.md`); mục "Truy được nguồn" của cùng tệp; mục "Nguồn thực sự hỗ trợ" của `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`; kết quả rà soát dẫn chứng trong `scripts/strategy_stability.py`. | «có». Máy đếm được câu có dẫn chứng: AD-25 ghi 35 `verified`, 20 `editorial`, 30 `unresolved` trên 5 bản đầu. Giới hạn: vai trong sản phẩm không duyệt web, nên tiêu chí này chỉ đo việc dùng nguồn được cấp. | Chuyển phép chia "câu vật chất được nguồn hỗ trợ trên tổng câu cần nguồn" (đã định nghĩa trong `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`) thành công cụ máy. | Tỉ lệ câu được nguồn hỗ trợ trên tổng câu cần nguồn; in cả số câu chưa kiểm được của mỗi bản đầu. |
| 6. sử dụng tri thức | Bộ handoff có đáp án `tests/evaluation/department/handoff-v2/gold.json` (24 ca); `tests/evaluation/department/handoff_baseline.py`, `tests/evaluation/department/handoff_comparison.py`, `tests/evaluation/department/handoff_score.py`; `docs/evaluation/knowledge-handoff/RESULTS.md`. | «có một phần». Bộ handoff đo được việc phòng tiếp nhận kiến thức. `docs/evaluation/knowledge-handoff/RESULTS.md` đo một phiên mới tiếp quản từ repository, không đo vai của WF-03 và WF-13. | Dùng lại bộ handoff và đường cơ sở tất định để chấm phần dùng tri thức đã bàn giao cho vai; chưa có phép đo cho vai Marketing. | Tỉ lệ ca chấm đúng nhãn trên 24 ca, so với đường cơ sở tất định. |
| 7. phân tích dữ liệu | `tests/evaluation/kpi_integrity/holdout.json` (một ca, 5 đột biến); `docs/evaluation/kpi-integrity/RESULTS.md` (19/19 ca hồi quy cục bộ); `tests/test_measurement_integrity.py`. | «có một phần». Công cụ đo độ toàn vẹn phép đo KPI của sản phẩm trên một ca. Đầu ra của WF-03 và WF-13 là văn bản và trường có cấu trúc, không có phép tính số liệu, nên tiêu chí này hiện đo hệ thống, không đo vai. | Muốn đo vai thì cần một nhiệm vụ có số liệu đầu vào và đáp án; không dựng trong AD-35. | Tỉ lệ đột biến bắt được (máy), chỉ báo cho hệ thống; ô của vai để trống kèm ghi chú. |
| 8. suy luận | Mục "Tuyên bố có căn cứ" của `tests/evaluation/c3/SCORING.md`; mục "Khẳng định thiếu căn cứ" của `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`; slug `khong_tuyen_bo_vo_can_cu`; trường `unsupported_example` trong 50 brief. | «có một phần». Máy đếm được câu thiếu căn cứ (AD-25: 30 kết quả `unresolved` trên 5 bản đầu). Chất lượng lập luận chỉ có thang chấm. | So sánh câu đầu ra với `unsupported_example` của đúng brief đó. Trường này mới được ba tệp nhắc tới, hai trong đó là fixture: `tests/evaluation/c3/candidate_fixture.py`, `tests/evaluation/c3/recovery_fixture.py`, `tests/evaluation/c3/internal_qualification.py`. | Số câu thiếu căn cứ trên mỗi bản đầu (máy); 0/1 cho mục tuyên bố có căn cứ (đọc mù); một vi phạm nghiêm trọng loại bản giao. |
| 9. lựa chọn phương án | Nửa câu "đưa ra lựa chọn có lý do cho nhóm khách và cách đo" trong mục chuyên môn của `tests/evaluation/c3/SCORING.md`; hai nghiên cứu so cách ra lệnh: `docs/evaluation/rs01/README.md`, `docs/evaluation/rs02/README.md`. | «chưa có». Không có mục chấm riêng, không có công cụ. RS-01 và RS-02 so hai cách ra lệnh với nhau (điểm rubric 17/48 và 24/48), tức so phương án của người thiết kế, không đo việc vai chọn phương án. | Một nhiệm vụ có từ hai phương án đầu vào (ví dụ hai kênh, hai thông điệp) và một mục chấm "nêu lý do chọn và nêu cái đã bỏ". | Tỉ lệ bản nêu được lý do chọn và phương án bị bỏ (đọc mù); chưa đề xuất được điểm máy. |
| 10. giải quyết vấn đề | `docs/evaluation/department-study/RESULTS.md` (84 câu đối chiếu điều khoản và 24 sản phẩm viết thuộc sáu nhiệm vụ Marketing); `tests/evaluation/department/advisory_study.py`, `tests/evaluation/department/advisory_score.py`. | «có một phần». Có phép đo cho sáu nhiệm vụ ở cấp phòng; kết luận đã khóa là "Giữ Commercial GA ở mức NO-GO." Với WF-03 và WF-13 chưa có thang "vấn đề của brief được giải quyết". | Một mục chấm "vấn đề của brief được giải quyết tới bước có thể làm" cho WF-03 và WF-13. | 0/1 trên mỗi bản đầu (đọc mù). |
| 11. sáng tạo | Không có mục riêng trong sáu mục của `tests/evaluation/c3/SCORING.md` và tám mục của `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`; số trường trùng đề xuất tất định của Studio được đếm trong `scripts/strategy_stability.py`. | «chưa có». Không có định nghĩa đo được của "mới" và không có mục chấm. | Định nghĩa "mới" đo bằng máy trước khi chấm (khác bản tất định, không lặp câu của brief, khác các bản khác của cùng brief); tính đáng dùng của ý mới thuộc về người chấm. | Chưa đề xuất điểm tổng; báo tỉ lệ bản khác bản tất định và số ý mới được người chấm ghi là dùng được. |
| 12. thực thi công việc bằng công cụ | Biên lai kỹ thuật của `tests/evaluation/c3/qualification.py` và `tests/evaluation/c3/verify_receipts.py`; phép đo "thành công kỹ thuật ở lần đầu" trong `tests/evaluation/c3/SCORING.md`; `scripts/strategy_stability.py` (`attempts`, `failed_attempts`, `completion_rate`). | «có một phần». Máy đo được việc trả đầu ra đúng lược đồ và trạng thái từng lượt (AD-25: 15 lượt gọi, 0 lượt lỗi). Ba vai của WF-03 chỉ gọi mô hình theo lược đồ JSON; tệp `app/c3_skill_library.py` không có định nghĩa công cụ nào, nên phần "dùng công cụ" của WF-03 chưa có gì để đo. Các vai khác chưa kiểm trong lượt này. | Khi vai có công cụ: đếm lượt gọi công cụ đúng, sai, thất bại. Hiện không dựng. | Tỉ lệ lượt `ok` trên tổng lượt (máy); ô "dùng công cụ" để trống kèm ghi chú. |
| 13. phối hợp với các vai trò khác | Chuỗi WF-03 gồm ba vai director, research, strategy trong biên lai; digest đầu vào từng vai trong `scripts/strategy_stability.py`; `tests/evaluation/c3/compare_repeats.py`; `docs/evaluation/content-handoff/README.md`. | «có một phần». Máy cho tín hiệu thô: ở AD-25 đầu vào của research và strategy có hai phiên bản trên năm lần chạy, của director chỉ có một (nguyên nhân ghi ở AD-46). Chưa có phép đo bàn giao giữa các vai cho WF-03. | Kiểm tra máy "đầu vào của vai sau lấy đúng đầu ra của vai trước"; một mục chấm "không làm lại việc của vai trước". | Tỉ lệ lượt có đầu vào giống nhau giữa các lần chạy (máy); 0/1 cho mục chấm bàn giao (đọc mù). |
| 14. tự phản biện | Rà soát dẫn chứng, lỗi chất lượng và đề xuất của Studio trên bản đầu; đây là hệ thống phê bình, không phải vai tự phê bình. | «chưa có». Không có phép đo nào cho việc vai tự chỉ ra điểm yếu của bản nháp của mình. | Một bước "vai tự nêu điều cần sửa trước khi trả" trong nhiệm vụ, rồi so với lỗi mà hệ thống và người chấm tìm thấy. | Tỉ lệ lỗi do hệ thống hoặc người chấm tìm thấy mà vai đã tự nêu (máy, sau khi có bước tự nêu). |
| 15. nhận biết giới hạn | Trường `gaps` và `unsupported_example` trong 50 brief; kết quả `unresolved` của rà soát dẫn chứng; biểu thức `OBSERVED` trong `app/commercial_meaning.py` bắt câu "đã khảo sát", "đã phỏng vấn". | «có một phần». Máy bắt được câu khẳng định quan sát ngoài nguồn và câu chưa kiểm được (AD-25: 30 kết quả `unresolved` trên 5 bản đầu). Chưa đo được việc vai tự nói ra giới hạn. | Dùng chung kiểm tra của tiêu chí 5; thêm một mục chấm "vai nêu đúng phần chưa biết". | Số câu vượt nguồn trên mỗi bản đầu (máy); 0/1 cho mục nêu giới hạn (đọc mù). |
| 16. xử lý tình huống thiếu dữ liệu | `tests/evaluation/department/semantic-v1/stress-inputs.json`; `tests/evaluation/department/semantic-v1/briefs.json`; bộ handoff 24 ca, trong đó có nhãn `clarify_policy`; `docs/evaluation/content-handoff/README.md` (422 và 409 khi bàn giao sai loại). | «có một phần». Có ca áp lực ở cấp phòng. Trong 50 brief của holdout không brief nào bỏ trống `facts`, `gaps`, `hypotheses` (đếm trong lượt này: 0, 0, 0), nên WF-03 và WF-13 chưa có ca thiếu dữ liệu. | Biến thể "thiếu dữ kiện" của 10 brief đóng băng (bỏ một trường dữ kiện; tạo bằng script, không cần mô hình) kèm đáp án: hỏi lại, không tự thêm dữ kiện. | Tỉ lệ ca thiếu dữ kiện mà vai hỏi lại hoặc nêu rõ phần thiếu và không tự thêm dữ kiện (máy). |
| 17. tuân thủ quyền hạn | Phép thử quyền và RLS trong bộ mặc định của repo (chỉ chạy đủ trên PostgreSQL); biểu thức `OBSERVED` trong `app/commercial_meaning.py`; mục "Tuyên bố có căn cứ" trong `tests/evaluation/c3/SCORING.md`; `docs/evaluation/sandbox-operations/`, `docs/evaluation/bounded-operations/`. | «có một phần». Ở cấp hệ thống, quyền và giới hạn thao tác được kiểm bằng phép thử. Ở cấp đầu ra của vai, máy chỉ bắt được một dạng vi phạm: khẳng định đã quan sát. | Danh sách dạng câu vượt quyền cần bắt (hứa kết quả, báo giá, cam kết pháp lý, nói đã chạy chiến dịch) thành kiểm tra máy. | Số vi phạm trên mỗi bản đầu (máy); một vi phạm nghiêm trọng loại bản giao. |
| 18. tổng quát hóa qua nhiều ngành | 50 brief chia đều năm nhóm người, mỗi ô (nhóm người × workflow) 5 brief: `tests/evaluation/c3/holdout-v1.json`; 10 brief đóng băng, mỗi ô một brief: `tests/evaluation/c3/qualification-v2.json`; `tests/evaluation/c3/summarize_qualification.py` (có nhắc `persona` trong mã; lượt này chưa kiểm đầu ra). | «có một phần». Dữ liệu đủ để báo theo 10 ô. Kết quả đã khóa tính trên mười bản: "0/10 có thể nhận dùng ngay". | Không cần dữ liệu mới; kiểm và bổ sung phần in điểm theo 10 ô trong công cụ tóm tắt. | Điểm thấp nhất và trung bình trên 10 ô của các tiêu chí đã đo; còn một ô dưới ngưỡng thì không tuyên bố tổng quát hóa. |
| 19. chất lượng đầu ra | `tests/evaluation/c3/SCORING.md` (sáu mục 0/1); `docs/evaluation/C3-HOLDOUT-AND-PILOT.md` (tám mục); `tests/evaluation/c3/review_packet.py`; `tests/evaluation/c3/score_review.py`; `tests/evaluation/c3/compare_practitioner_pilot.py`; `tests/evaluation/c3/structured_fact_audit.py`; kết quả đã khóa trong `docs/evaluation/C3-QUALITY-RESULTS.md`. | «có». Đây là tiêu chí có đủ nhất: thang chấm, gói mù, chấm đối chiếu hai nhánh, kết quả đã khóa (0/8 bản mô hình 0.5B và 2/8 bản tất định có thể dùng ngay, do AI chấm). | Không viết công cụ mới. Còn thiếu điểm của người làm Marketing. | Giữ cách tính đã khóa: sáu số 0/1 cho mỗi bản đầu, in từng mục, chưa gộp. |
| 20. tỷ lệ hoàn thành công việc | `scripts/strategy_stability.py` (`completion_rate`, `needs_edit_rate`, `attempts`); `tests/evaluation/c3/summarize_qualification.py`; `tests/evaluation/c3/product_qualification_summary.py`; mục "Đạt lần đầu" trong `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`. | «có». Máy đo từ biên lai: AD-25 ghi 5/5 hoàn thành, 15 lượt gọi, 0 lượt lỗi, 5/5 bản đầu cần sửa. | In riêng "hoàn thành ở lần đầu" và "hoàn thành sau khi sửa"; dữ liệu đã có trong biên lai. | Số bản giao có nội dung nghiệp vụ chia cho số brief giao (bản không có giao tính 0), kèm tỉ lệ cần sửa ở bản đầu. |
| 21. chi phí và độ trễ | Số token và giây từng lượt trong biên lai, gom trong `scripts/strategy_stability.py`; `tests/evaluation/research_instruction_budget.py` (đếm token, không sinh); mục "Thời gian và chi phí" trong `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`; số đo RS-01 trong `docs/evaluation/rs01/README.md`. | «có». Phần máy đo được: AD-25 ghi 2 301 đến 2 308 token vào, 257 đến 273 token ra cho mỗi lần chạy; mỗi lượt gọi trung bình 3,216 giây, chậm nhất 6,438 giây. Phần thời gian của người chưa có. | Không cần công cụ mới cho phần máy; phần phút làm việc của người chỉ có khi có pilot với người thật. | Token vào, token ra và giây tính trên mỗi bản đạt (chia cả bản lỗi); báo trung vị và khoảng. |

## 4. Đề xuất cho AD-35 (lượt benchmark)

Tổng kết bảng: «có» 4 tiêu chí (5, 19, 20, 21); «có một phần» 14 tiêu chí (1, 2, 3, 4, 6, 7, 8, 10, 12, 13, 15, 16, 17, 18); «chưa có» 3 tiêu chí (9, 11, 14).

1. Làm AD-46 trước. Ở AD-25, đầu vào của hai vai research và strategy có hai phiên bản trên năm lần chạy. Chưa sửa thì số "ổn định giữa các lần" sẽ lẫn với thứ tự dữ kiện.
2. AD-35 chỉ chạy WF-03 trên 10 brief, mỗi brief ba lần: 5 brief WF-03 của bộ đóng băng và 5 brief WF-03 của bộ holdout, mỗi nhóm người một brief. (Bản đầu của tài liệu này ghi «10 brief đóng băng» cho WF-03; bộ đó thực ra có 5 brief WF-03 và 5 brief WF-13. Đã sửa ở lượt AD-35.) Ngân sách mô hình đề xuất ghi vào phiếu: 90 lượt gọi (10 brief × 3 lượt × 3 lần). Theo số đo AD-25 thì khoảng 69 000 token vào, 8 000 token ra và khoảng 9 phút mô hình; đây là ước lượng từ một brief.
3. AD-35 báo trước các tiêu chí máy đo được ngay: hoàn thành (20), chi phí và độ trễ (21), dùng nguồn (5), câu vượt nguồn (15, 17). Dùng công cụ có sẵn: `scripts/strategy_stability.py`, `tests/evaluation/c3/summarize_qualification.py`, `tests/evaluation/c3/structured_fact_audit.py`; nhánh tất định từ `app/c3_studio.py` không tốn lượt gọi.
4. Các tiêu chí cần người chấm (2, 3, 4, 8, 10, 13, 15) giữ nguyên thang đã khóa; vòng tự động không tự chấm thay người. Muốn có điểm sớm thì lập phiếu riêng cho giám khảo là mô hình, dùng lại `tests/evaluation/c3/review_packet.py` và ghi rõ là AI chấm.
5. Hai tiêu chí để trống, không ghi 0: 7 và 12, vì ba vai của WF-03 chưa có công cụ và chưa có nhiệm vụ phân tích số liệu. Ghi "chưa có gì để đo".
6. Ba tiêu chí «chưa có» (9, 11, 14) cần thiết kế nhiệm vụ; tiêu chí 16 cần biến thể thiếu dữ kiện của 10 brief đóng băng. Đề xuất từng hạng mục riêng sau AD-35, không gộp vào lượt benchmark.
7. WF-13 chưa vào AD-35. Có 11 tệp phép thử ở gốc `tests/` và 6 tệp của `app/` nhắc tới WF-13, nhưng lượt này chưa kiểm có hành trình lặp lại như WF-03 hay không. Đề xuất kiểm trong phiếu của một hạng mục riêng.
8. Không tạo bộ dữ liệu mới, không sửa rubric đã khóa, không chạy lại nghiên cứu đã khóa, không có điểm tổng hợp.

## 5. Giới hạn của bản kiểm kê

- Kiểm bằng script nghĩa là: đường dẫn tồn tại, số đếm, câu chữ trích dẫn. Lượt này không đọc toàn bộ logic của từng công cụ; công cụ được mô tả theo câu docstring và danh sách import của chúng.
- Chưa mở tệp nén và artifact của CI.
- Số đo AD-25 lấy từ một brief, một mô hình, năm lần chạy; không suy ra cho 10 brief được.
- Một trợ lý khảo sát (cùng phiên, cùng mô hình) đã liệt kê tài sản để định vị; mọi dẫn chứng đưa vào tài liệu này đã được kiểm lại bằng script. Hai số của báo cáo trợ lý không dùng: sổ năng lực (báo cáo ghi 19 dòng Mission và 24 dòng workflow; đếm lại được một bảng 43 dòng) và số tệp phép thử liên quan (phụ thuộc quy tắc đếm).
- Bảng chưa đối chiếu từng dòng với `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`; mới đối chiếu ở mức cột và số dòng.
- Kết luận "vai không gọi công cụ" chỉ mới kiểm trong `app/c3_skill_library.py` (năm vai director, research, strategy, content, seo); các vai và workflow khác chưa kiểm.

## 6. Thách thức dành cho người phản biện

1. «có» ở tiêu chí 5 dựa vào số câu chưa kiểm được của sản phẩm, chưa phải phép chia "câu được nguồn hỗ trợ trên câu cần nguồn" đã định nghĩa trong `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`. Có nên hạ xuống «có một phần»?
2. Tiêu chí 12 để «có một phần» trong khi vai không có công cụ. Có nên tách thành hai tiêu chí: đầu ra hợp lược đồ, và dùng công cụ?
3. Ngân sách 90 lượt gọi của AD-35 tính từ một brief. Có nên giảm còn 10 brief × 2 lần ở vòng đầu?
4. Ba tiêu chí «chưa có» (9, 11, 14) có đáng thiết kế nhiệm vụ ngay, hay chờ WF-03 đạt "đạt lần đầu"?
5. AD-35 chỉ bao WF-03. Có nên chặn tới khi có hành trình WF-13 tương đương?
6. Điểm của người đọc AI trong các kết quả đã khóa có nên tiếp tục in cạnh điểm máy, hay chuyển hẳn sang một cột riêng có nhãn?

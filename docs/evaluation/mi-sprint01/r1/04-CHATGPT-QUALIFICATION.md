# Phiếu ChatGPT review · AI Business Qualification v0.1 (đề xuất)

**Câu hỏi chấm:** Nếu là editor nhận brief này, tôi có thể quyết định làm tài sản nào, dựa vào bằng chứng nào, giữ điều kiện thương mại nào và chuyển cho ai? Chấm độc lập với tác giả của bản giao trong phiên review của ChatGPT. Các góc nhìn Research, Strategy, Sales và Content trong cùng phiên có chung một reviewer AI.

| Loại | Đối tượng và căn cứ | Quyết định / tác động |
|---|---|---|
| Technical Qualification | SHA runtime, entry point, input/expected/actual, scope, revision/replay, receipt và giới hạn môi trường | ChatGPT duyệt đúng lát cắt có bằng chứng. Đợt này có kiểm gói static; chưa có test runtime trên candidate WF-03 mới. |
| Marketing Professional Qualification | Từng claim, quyết định, CTA, phép đo trong bản editor đọc được; dùng 6 mục dưới và ghi vị trí lỗi | ChatGPT PASS, CHANGES_REQUIRED, HOLD hoặc NOT_VERIFIABLE trên đúng case/digest; giữ ý kiến phản biện. |
| AI-qualified Marketing Work Unit | ID ổn định + brief nguồn được phép + đầu ra dùng được + đúng revision + professional PASS + bằng chứng kỹ thuật phù hợp với loại đầu ra + receipt quyết định của ChatGPT | Đếm 1 cho một việc và mục đích, lưu supersedes khi sửa. Nếu mục tiêu là nghiệm thu output do runtime tạo, bắt buộc runtime lineage; mẫu biên tập tĩnh chỉ có thể được xét như bản giao biên tập tĩnh. |
| Business-accepted Marketing Work Unit | Ngoài bản giao, cần mandate, người sử dụng thật, người tiếp nhận có quyền, bằng chứng dùng thực tế, chi phí và quyết định đúng bản | PO giữ quyền dữ liệu/ngân sách/release. Trong hồ sơ hiện tại số đã xác minh bằng 0. Không chuyển tự động từ sổ AI. |

### Thang cho bốn workpaper (khác với rubric quan sát 10 mục của Guide)

Mỗi mục 0/1/2. 0 = sai hoặc thiếu thành phần làm thay đổi quyết định; 1 = có căn cứ nhưng editor phải làm rõ; 2 = dùng được ngay trong phạm vi brief. Ghi một trích đoạn output, source ID và lý do cho **từng điểm**. Không có điểm khi chưa có review. Thang v0.1 dùng cho vòng thiết kế này; so với điểm lịch sử phải tái chấm cùng thang hoặc báo riêng.

| Mục | Bằng chứng để cho 2 điểm |
|---|---|
| 1. ICP và tình huống mua | Đúng vai trò, nhiệm vụ, bối cảnh ra quyết định; không thay segment bằng địa điểm. |
| 2. Dữ kiện và điều kiện | Claim có excerpt đúng case/revision; giữ nguyên điều kiện thương mại, thẩm quyền và giới hạn mẫu. |
| 3. Customer/market insight | Phân biệt quan sát và giả thuyết; có câu hỏi trung lập, hai cách lý giải và thông tin phân biệt chúng. |
| 4. Strategy/positioning | So sánh ít nhất hai hành động có thể thực hiện, có trigger chuyển, lý do tin và giới hạn cạnh tranh. |
| 5. Content/handoff | Bản copy đúng ngôn ngữ, đủ cụ thể để dùng, CTA phù hợp mục đích; rõ người chịu trách nhiệm và điều kiện HOLD. |
| 6. KPI và diễn giải | Đúng event, unit, eligibility, window và dedup; phân biệt số đếm, tỷ lệ, kết quả sử dụng và doanh thu. |

**Ngưỡng đề xuất khóa trước lần chấm đầu:** tối thiểu 10/12, không mục nào 0, mục 2 và 6 phải đạt 2; mọi lỗi chặn ưu tiên hơn tổng. Lỗi chặn gồm bịa nguồn, hứa thay chủ thể khác, làm mất qualifier ảnh hưởng quyết định, sai tenant/quyền/revision, dùng click giả làm RFQ, hoặc bịa tác động kinh doanh. Nguồn mâu thuẫn mà bản giao chủ động giữ việc đúng → đánh giá chất lượng quyết định HOLD, giữ riêng trạng thái giao thực tế. Nếu reviewer muốn đổi rubric, ghi phiên bản mới và chấm lại cả hai phía.

### Trình tự review

Đọc packet S1/S2 trước; kiểm locale và hợp đồng đo. Chấm từng candidate trước khi đọc thảo luận lịch sử để hạn chế neo điểm. Đây là bộ công khai, chấm mở. Muốn đánh giá tổng quát: dùng brief mới, cân bằng thứ tự, giữ reviewer mù nhánh khi khả thi và ghi mọi lượt bỏ dở. So A/B theo số field khác nhau phải sửa trên **cùng schema và cùng reviewer rule**. Bốn workpaper r1 khác dạng JSON gốc; chưa đủ để tuyên bố vượt RS-01. Giữ gate gốc cho release thay thế.

### Ca phản biện để reviewer kiểm

- TILE: thay “before waste” bằng “final order quantity” → HOLD dù số học đúng.
- DELIVERY: thay “requires written confirmation” bằng lời hứa đến trước trưa → HOLD. Khôi phục đúng qualifier → xét revision mới.
- COUNTER: 2/4 ghi chú không chứng minh đa số quản lý chọn theo tốc độ. Đề nghị kiểm tương thích phải được giữ dưới dạng câu hỏi.
- CHECK: trial có thể hợp lệ khi host đã được kiểm; receipt đọc một nhãn không chứng minh ít lỗi hơn hoặc đã có đơn hàng.
- Studio: đổi scope/nguồn sau khi khóa hoặc mở lại tab cũ → dừng quyết định cũ. Cần test thực qua API/UI khi có implementation; đọc tài liệu chưa hoàn tất ca kỹ thuật.

**Phiếu trả về (sao một bản cho từng case):** unit ID ___; mục đích ___; case / revision / digest trong MANIFEST ___; baseline hoặc candidate ___; reviewer ChatGPT, phiên và model/version nếu biết ___; ngày ___; điểm 1–6 kèm excerpt, source và lý do ___; số field cần sửa và danh sách ___; lỗi chặn / giới hạn / dissent ___; verdict kỹ thuật và phạm vi ___; verdict chuyên môn ___; quyết định unit AI và lý do ___; thay đổi tối thiểu và regression ___; business count 0 cho đến khi có bằng chứng riêng ___. Thiếu bằng chứng nhận xét thì giữ pending, không ký thay reviewer.

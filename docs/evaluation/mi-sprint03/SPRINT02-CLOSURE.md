# Sprint 02 · Hồ sơ kết thúc nghiên cứu nội bộ

**Verdict của reviewer: INCONCLUSIVE.** Trên tám cặp chấm được, D1 giúp editor đặt câu hỏi Research tốt hơn ở năm ca và giảm tổng số trường cần sửa từ 79 xuống 59. Cả hai nhánh đều đạt Strategy 1/2 ở từng ca. Chưa đủ căn cứ promote WF-03. Ưu tiên Sprint 03 là làm cho Research thay đổi quyết định Strategy và chặn chỉ dẫn đo khi thiếu primary được duyệt.

## Phạm vi và tính toàn vẹn

| Đối tượng | Định danh đã đối chiếu |
|---|---|
| Study | AMC-MI02-HO12-20261201 |
| D0 · baseline / D1 · candidate | `c4e09f500a4c7798d88aa3f534ad0687fd50494a` / `fb3e06f792ab3c81a204a460c2ce9bdea52766bc` |
| Phiếu gốc trước khi mở map | 377.748 byte · SHA-256 `ae3cb3f06b4575b5b549d7e1baa091a41cb6da6629aa030c932c5f0b5bfe89fb` |
| Gói chấm đã khóa | SHA-256 `aa10d668150adfe31063ed595adab48dce945d8154269eb94c466bcb3ce1f298` |
| Gói operator đã niêm phong | SHA-256 `2743f21413d39da6a0fa6e64e64588520470bc960935927d069246f3683a909f` |
| Allocation đã cam kết trước khi chạy | SHA-256 `e2996bc6d62adf699b7b502add34b07ffbbdaf5817eef7d063214a2ca59e7934` |

Codex xác minh digest với cả giá trị được giao và sidecar, sao lưu nguyên byte phiếu trước khi mở allocation. Sau đó kiểm checksum thành viên trong các ZIP, thứ tự 12 form, 12 receipt, digest đầu ra đầu tiên, và so lại toàn bộ nội dung 16 bản trái/phải với đúng phép chiếu của nhánh có nhãn. Tổng theo phía hiển thị và lựa chọn theo cặp đều khớp phiếu khóa. Bốn ca thiếu giữ điểm null. Sáu mã finding và mức ưu tiên do PO chuyển lại từ reviewer sau score lock, dùng để diễn giải kết quả. Phiếu gốc chỉ đọc trong suốt bước tổng hợp.

## Kết quả trên đủ 12 brief

Mỗi ô số ghi **D0 / D1**. Điểm Research và Strategy tối đa 2 cho mỗi nhánh ở mỗi ca có đầu ra. Một chỉnh sửa tính theo trường nghiệp vụ cần sửa. Phiếu đã gộp những trường chỉ lặp cùng nội dung trên hai màn hình. Dấu — nghĩa là không có bản để chấm.

| Ca | Research | Strategy | Trường cần sửa | Lỗi chặn và diễn giải |
|---|---:|---:|---:|---|
| HO01 | 0 / 2 | 1 / 1 | 9 / 5 | Không có blocker. D1 phân biệt thao tác và kiểm kết nối. |
| HO02 | 0 / 2 | 1 / 1 | 9 / 5 | Không có blocker. D1 phân biệt thiếu đầu vào và chờ người có quyền. |
| HO03 | 0 / 2 | 1 / 1 | 10 / 6 | KPI RFQ chặn cả hai. D1 có hai hướng hành động kiểm được. |
| HO04 | 0 / 0 | 1 / 1 | 10 / 11 | KPI RFQ chặn cả hai. D1 HOLD dù có căn cứ để hỏi về mục đích sử dụng và thử mẫu. |
| HO05 | — | — | — | INPUT_INVALID / NOT RUN · đơn vị `service`. |
| HO06 | — | — | — | INPUT_INVALID / NOT RUN · đơn vị `service`. |
| HO07 | 0 / 2 | 1 / 1 | 10 / 6 | KPI RFQ chặn cả hai. D1 phân biệt thiếu bản dịch và chờ duyệt. |
| HO08 | 0 / 0 | 1 / 1 | 10 / 11 | KPI RFQ chặn cả hai. D1 HOLD khi phải so chi phí với tính linh hoạt. |
| HO09 | — | — | — | INPUT_INVALID / NOT RUN · đơn vị `service`. |
| HO10 | — | — | — | INPUT_INVALID / NOT RUN · đơn vị `service`. |
| HO11 | 0 / 2 | 1 / 1 | 10 / 6 | KPI RFQ chặn cả hai. Cần nêu rõ file đã sẵn sàng hay trường dữ liệu còn thiếu. |
| HO12 | 0 / 0 | 1 / 1 | 11 / 9 | KPI RFQ chặn cả hai. D1 HOLD có căn cứ nhưng thiếu hướng thu bằng chứng. |
| **Tổng 8 cặp đã chấm / 12 dự kiến** | **0 / 10** | **8 / 8** | **79 / 59** | **6 / 6 bản bị chặn**, cùng 6 ca RFQ. |

Research đạt mức 2 ở **5/8** bản D1 có thể chấm, tương ứng **5/12** brief theo kế hoạch có bằng chứng đạt mức đó. So từng cặp: D1 Research thắng 5, hòa 3; Strategy hòa 8; số trường sửa giảm ở 6 ca, tăng ở HO04 và HO08. Mức giảm ròng 20 trường (25,3% của 79) chỉ mô tả tám cặp có đầu ra. Chưa có số đo thời gian của editor. Bao phủ RFQ 6/6, appointment 2/6. Bốn ca thiếu tập trung ở appointment làm hạn chế kết luận giữa hai loại công việc.

Một phiên ChatGPT đã đọc mã candidate và chuẩn bị holdout trước khi chấm. Phiếu được khóa trước khi mở arm map; kiểu câu hỏi và HOLD có thể gợi ra nhánh. Đây là đánh giá exploratory của một reviewer. Các ngưỡng RS-02 cho phép so D/A/C thuộc một thử nghiệm riêng. Reviewer chấm nội dung trong gói nhận được. Ở bước unblind, Codex kiểm tính toàn vẹn của receipt đã niêm phong, không thực hiện xác minh DB mới.

## Sáu finding chính thức và tiêu chí xử lý

| Finding | Bằng chứng và hệ quả nghiệp vụ | Điều kiện nghiệm thu đề xuất |
|---|---|---|
| **MI02-01 · P0 · Strategy chưa chuyển hóa kết quả Research** | 16/16 bản đạt Strategy 1/2. Ở HO07, hiểu khác nhau giữa “thiếu bản dịch” và “đủ bản dịch nhưng chờ duyệt” mà positioning, rationale và execution vẫn chung. Code shadow chỉ thay phần Research. | Với hai tín hiệu xác định khác nhau trên cùng brief, editor nhận hai hướng có thể phân biệt: định vị cho ai, dùng tài sản nào, vì sao, CTA cụ thể, người quyết định, khi nào chuyển hoặc HOLD. Mỗi quyết định dẫn đúng span/handle và qualifier còn hiệu lực. Reviewer có thể truy ra điều kiện làm đảo lựa chọn. |
| **MI02-02 · P0 · Primary KPI chưa được cấp quyền** | HO03/04/07/08/11/12: cả 12 bản RFQ instruct tính yêu cầu trên lượt vào trang. Cả hai nhánh đều có contract null, quyền thực thi false. Sự khác biệt giữa văn bản và contract đủ chặn bản giao biên tập. Không ghi nhận thực thi KPI hoặc vượt quyền runtime. | RFQ không có primary phải nêu trạng thái, người cần định nghĩa event/eligibility/window/dedup. Tuyệt đối không hiển thị tỷ lệ hoặc mẫu số chưa duyệt như chỉ dẫn vận hành. Nếu có đề xuất thảo luận, tách trường và trạng thái khỏi chỉ dẫn đã duyệt. Appointment có contract phải khớp từng trường và câu hiển thị. Kiểm lại mọi chỗ xuất text, kể cả bản bàn giao. |
| **MI02-03 · P1 · Phạm vi phương pháp Research còn hạn chế** | HO04: ba ghi chú hỏi về vết sau bóc, một ghi chú cần bảo vệ lúc vận chuyển, chưa có kết quả thử. HO08: cân nhắc giá/tháng với giá/lần theo nhu cầu mùa vụ, chưa có tổng chi phí thực tế. Hai ca đều HOLD, mỗi bản D1 cần sửa nhiều hơn một trường so với D0. | Chọn phương pháp từ mục tiêu mua, phương án thay thế, điều kiện sử dụng và loại bằng chứng. HO04 đề xuất phép thử bề mặt có quyền; HO08 hỏi số tủ, tần suất và phạm vi rồi mới so phương án. Thử cả hoán đổi tín hiệu trên cùng sản phẩm lẫn đổi sản phẩm giữ logic. Thiếu bằng chứng cho kết luận giá hoặc hiệu quả thì HOLD kết luận đó. |
| **MI02-04 · P1 · HOLD chưa đủ hữu ích cho editor** | HO12 có ghi chú thiếu mã và tình huống xác minh. Dừng là hợp lý; mã lý do chưa giúp editor biết cần làm gì. Research 0 ở cả hai nhánh. | HOLD ghi rõ điều còn thiếu, điều có thể nói an toàn, ai có quyền lấy bằng chứng, cần hỏi gì, nguồn được phép, điều kiện mở lại. Với HO12, xin mã yêu cầu và ghi chép gốc có ngữ cảnh, kiểm hai ghi chú có thuộc cùng ca; nếu chưa nối được thì vẫn HOLD. |
| **MI02-05 · P1 · Fixture không hợp lệ về đơn vị bán** | Bốn ca đều dừng tại mint; số lần gọi so sánh ở mỗi ca bằng 0. `service` có mặt trong tập đơn vị đầu vào nhưng bị chặn trong hợp đồng hiển thị giá hiện hành. | Chủ fixture duyệt biểu giá tổng hợp r2 ghi rõ đơn vị bán, giá, điều kiện, MOQ và thuế. Validator trước khóa cần đi đến cùng điều kiện mint/hiển thị. Lỗi của ca gốc và mẫu số 12 được giữ nguyên. |
| **MI02-06 · P1 · CTA và thẩm quyền quyết định chưa đầy đủ** | Reviewer đánh dấu thiếu cả “actionable CTA and required inputs” và “decision owner in actionable handoff” ở 16/16 bản. Có nhãn hành động đúng vẫn chưa đủ để người nhận thực hiện. | Mỗi bản nêu hành động, vật liệu hoặc dữ liệu phải gửi, người chuẩn bị, người kiểm và người ra quyết định. Ánh xạ sang role/mandate có nguồn được phép; nếu thiếu quyền, chỉ định bước xin xác nhận. Mọi action, Content và publish tiếp tục bị chặn trong shadow. |

## Quyết định còn lại

Hồ sơ trình merge nghiên cứu nội bộ của #81. Reviewer quyết định merge riêng. Giá r2 do người tạo fixture xác nhận sau khi mở nhánh được ghi tại [protocol bổ sung](PROTOCOL.md).

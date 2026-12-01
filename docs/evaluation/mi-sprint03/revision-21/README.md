# D2.1 · Bàn giao phản biện 20 trường

**Bắt đầu ở HO04.** D2 từng cho phép lập RFQ theo mục đích khác với giả định người mua có thể miễn thử mẫu. D2.1 giữ yêu cầu thử ở cả hai nhánh. Người mua cho biết mục đích; bên kỹ thuật xác nhận phép thử. Để thay đổi phạm vi thử, editor phải có nguồn kỹ thuật mới được duyệt. Kết quả thử còn trống.

[Đối chiếu nguyên văn cả 20 trường trước và sau](FIELD-DELTA.json) · [Phiếu điểm ChatGPT gốc](MI03-REVIEW-SCORES.json) · [Protocol A/B/C](CODING-STUDY.md) · [Manifest và bằng chứng test](MANIFEST.json)

| Ca | Trường reviewer yêu cầu sửa | Thay đổi để chấm lại |
|---|---:|---|
| HO01 | 2 | Walkthrough vướng thao tác và phiếu kiểm cấu hình dùng đúng CTA, vai trò và giới hạn thiết bị. Giả thuyết phân biệt hai trở ngại. |
| HO02 | 2 | Mẫu phiếu thu đầu mối mở cửa và bước chuyển duyệt quyền vào. Hợp đồng lịch hẹn giữ cửa sổ đã duyệt. |
| HO03 | 2 | Mẫu RFQ nhận số kiện và thời gian lưu kho; khi đủ dữ liệu, chuyển xác nhận mục tiêu. |
| HO04 | 4 | Chỉnh question, hypotheses, switch và test_hypothesis. Cả hai nhánh giữ nguyên điều kiện thử trên mẫu bề mặt. |
| HO07 | 2 | Phiếu thiếu bản dịch và bước chuyển duyệt nội dung khi đã có file, dùng các trường và vai trò từ nguồn. |
| HO08 | 4 | Chuẩn hóa số lượng, phạm vi, đơn vị, kỳ và loại trừ trước khi so. Khi tần suất thay đổi, xin cả hai báo giá theo từng kịch bản và điều kiện đổi/hủy. Chưa so được thì giữ HOLD kết luận chi phí. |
| HO11 | 2 | Phiếu nhận số bộ, mã revision và thời điểm cần nhận; tách bổ sung đầu vào và xin xác nhận bản cuối. |
| HO12 | 2 | Xin mã và ghi chú gốc được phép đọc để đối chiếu hai dòng. Giữ HOLD quyết định và giả thuyết đo đến khi xác minh được yêu cầu. |

Các trường hiển thị lại cùng nội dung được liệt kê dưới `mirror_paths`. Chỉ tính một lần theo phiếu reviewer. Điểm đã khóa cho D2 là Research 13/16, Strategy 13/16, 20 trường cần sửa, 0 blocker KPI và một blocker biên tập. Việc 20 trường thay đổi chưa xác lập điểm D2.1 hoặc số trường reviewer sẽ tiếp tục yêu cầu sửa.

**Cách kiểm tra.** Checkout freeze `8b79a8f9d195989f9a3644d81dcdbad7eec75298` để đọc candidate và test; dùng head bàn giao để chạy thêm công cụ `python -m scripts.mi03_review_delta`. Công cụ kiểm digest phiếu chấm và tám first return rồi kết xuất trước/sau trên cùng manifest lịch sử. Bản chiếu dùng để đánh giá nội dung. Entry point `compare_manifest` đọc lại scope, revision và quyền qua D2 khi dùng manifest sống. Test SQLite đã so hai đường và thử A/B/C1 trên một manifest. Điểm chuyên môn, C2 trên tập mới và hiệu quả dùng thực tế chờ reviewer.

**Hồ sơ đóng #81.** Merge nghiên cứu nội bộ `2a93705f836064ab53579a1379397164cfe1f380`, tree `ba293c0cb804a69b4af82b90bdb5bfb09d6fe080`. Sprint 02 INCONCLUSIVE. D2 và bộ đầu ra đầu tiên giữ nguyên tại [head đã chấm](https://github.com/datnv41001/ac/tree/d74865365164736cf69107fcb8adf7de842ebfa8/docs/evaluation/mi-sprint03). #82 dành cho review nội bộ. WF-03 tiếp tục dùng baseline. Sổ nghiệm thu 4 static editorial, 0 runtime, 0 business-accepted. Renderer phase 1 PASS. Restore BLOCKED. Production và Commercial GA NO-GO.

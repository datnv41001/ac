# AMC-EDITOR-CLAIM-02 · Đối chiếu quy cách thùng

| Trường | Quyết định trước khi triển khai |
|---|---|
| 1. ID | AMC-EDITOR-CLAIM-02 |
| 2. Bối cảnh | Ở bản DEV trước, link đối chiếu mở form báo giá. Catalog nhận đúng việc nhưng phải tìm lại nguồn xác định SKU thành phần. |
| 3. Mục tiêu | Khách kiểm nhãn đúng mã/lô. Chủ danh mục mở được đúng phiếu và tìm dòng số lượng còn thiếu. |
| 4. Căn cứ | Yêu cầu PO sau khi đối chiếu [bản editor trước](EDITOR-CLAIM.md); contract Sales v1, nguồn current và QA đúng revision. |
| 5. Baseline | datnv41001/ac, research/amc-editor-claim-01, dbda7ae2b600441a5db555c2f597fc837502699b. |
| 6. Phạm vi | Adapter Landing thùng hỗn hợp và nội dung việc giao Catalog trong nghiên cứu Sales Advice. |
| 7. Ngoài phạm vi | 12 ca kín, workflow đã phát hành, form báo giá thật, CRM và production. |
| 8. Chức năng | Link tới hướng dẫn tại trang theo mã/lô, phần chưa biết và bước xác minh. Tham chiếu phiếu thành phần có phiên bản và vị trí ngay trong giao việc nội bộ. |
| 9. Ràng buộc | Python 3.12.14 stdlib, HTML tĩnh; giữ schema Sales và cơ chế ràng buộc nguồn khi QA và giao Sales. |
| 10. Nghiệm thu DEV | Bản có duyệt đi hết bốn khâu. Thiếu phiếu số lượng vẫn PARTIAL. Suy ra phần dư hoặc chia đều bị từ chối. |
| 11. Test | Baseline, RED/GREEN, luồng Catalog → Content → Landing → Sales; đổi mã/lô, đổi revision, thu hồi, phiếu mâu thuẫn, nguồn đủ và HOLD. |
| 12. Bảo mật | Fixture tổng hợp, tiến trình test bỏ credential và chặn socket/subprocess. Escape HTML. Tham chiếu nội bộ chỉ vào phiếu Catalog. |
| 13. Tài liệu | Cập nhật HANDOFF và điểm tiếp tục trên roadmap. |
| 14. Bằng chứng | Receipt DEV, trang HTML, nguồn, bản Sales, mã băm và log test của revision mới. |
| 15. Dừng và bàn giao | Dừng nếu cần đổi baseline hoặc truy cập dịch vụ thật. Dùng SHA mục 5 để xem bản trước. Independent Reviewer đối chiếu hai hành trình và quyết định việc chạy holdout riêng. |

## Kết quả maintainer bàn giao

Với SET-47 lô xanh, bản editor đã được QA DEV duyệt giữ tổng 12 món và VA-2 có 5 món. Liên kết “Đối chiếu nhãn và bảng kê” đưa khách đến mục đối chiếu ngay trên trang. Khách đọc mã thùng, so lô rồi tìm dòng số lượng của từng SKU. Phần cần xác minh gọi tên VB-7. Khi thiếu dòng hoặc nhãn khác bảng kê, khách có thể đưa mã thùng và mã lô cho Sales để xin xác minh. Không có biểu mẫu thu thông tin ở trang DEV này.

Chủ danh mục nhận việc xác minh số món của VB-7 cùng tham chiếu “R · Tổng hợp R · v3 · §2”. Phiếu đó xác nhận thành phần. Chỉ khi có dòng B ghi số món thì Sales mới trả 7 món/thùng cho VB-7. Tham chiếu nội bộ nằm trong next_actions của Sales. HTML phía khách không chứa tên tài liệu nội bộ.

| Đối chứng DEV | Kết quả |
|---|---|
| Bản editor đã duyệt, thiếu dòng B | PARTIAL; chỉ T và A ràng buộc hai claim định lượng |
| Editor thêm “VB-7 có 7 món” hoặc chia đều “mỗi mã có 6 món” | Cả hai bị từ chối tại QA, Sales không nhận |
| Đổi danh sách sang VC-8 và phiếu mới | Landing gọi đúng VC-8; phiếu nội bộ chuyển theo ID, tài liệu, revision và vị trí mới |
| Thu hồi danh sách, lấy danh sách lô khác hoặc hai danh sách mâu thuẫn | Không dùng danh sách đó để xác nhận thành phần. Không gán số món cho SKU thiếu bằng chứng |
| Bổ sung phiếu số lượng B cùng scope / thiếu toàn bộ nguồn | ANSWER có dòng 7 món / HOLD và hướng dẫn lấy mã lô |
| Sửa riêng HTML hoặc metadata đã duyệt | Sales từ chối tại thời điểm nhận |

79 unit test Sales DEV đạt bằng CPython 3.12.14 stdlib. Trong đó test tích hợp bao phủ 27 tình huống và 10 đối chứng chặn; không cộng lặp lần xuất evidence. Đợt đầu RED ghi nhận nút đi tới form và thiếu nguồn trong phiếu Catalog. Regression còn phát hiện cần giữ đoạn benefit được duyệt trong HTML và kiểm câu cảnh báo ngay ở phần đầu trang khi mục đối chiếu lặp lại cảnh báo.

Để chạy lại các ca công khai trong môi trường DEV được phép, dùng `python -I -S -B -X utf8 research/sales_advice/test_carton_verification.py`, `test_editor_claim.py` và `test_mixed_handoff.py` tại cùng thư mục. Launcher trong gói reviewer ghi đủ sáu tệp test, mã thoát và output riêng từng tệp. Pytest toàn repo chưa chạy do thiếu pytest trong interpreter stdlib. Đối chiếu href, section, nội dung và tính toàn vẹn theo HTMLParser đã đạt. Chrome cục bộ dừng khi khởi tạo GPU, trước thao tác Tab/Enter. Ảnh giao diện, focus bàn phím và thời gian hiển thị thực tế còn chờ kiểm bằng trình duyệt. [Receipt](CARTON-VERIFY-RECEIPT.json)

**Câu hỏi cho Independent Reviewer.** Từ trang được duyệt, khách có tìm được đúng dòng còn thiếu và biết cần đưa thông tin gì cho Sales? Từ riêng phiếu giao, Catalog có tìm được bằng chứng về thành phần và nhận ra vẫn cần chứng từ số lượng? Bằng chứng tổng hợp chưa đo thời gian làm việc hoặc kết quả bán hàng.

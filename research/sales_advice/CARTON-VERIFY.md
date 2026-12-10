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

Mục này ghi kết quả trước khi reviewer mở preview HTTPS. Kết luận cuối và điều kiện trình PO nằm ở [phần chốt review](#amc-se-12-r1).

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

## AMC-SE-12-R1

### Chốt review tại candidate

**PASS — AMC-EDITOR-CLAIM-02, trong phạm vi ca DEV thùng hỗn hợp.** ChatGPT thực hiện review kỹ thuật và nội dung. Candidate là `96edee286a1480ce7f0d8271c6677998e3679eae`, tree `460dfe88a2ca21763b6eba64b6e09af7a3583af8`. Commit tài liệu sau lượt review chỉ ghi nhận kết quả. [Candidate](https://github.com/datnv41001/ac/commit/96edee286a1480ce7f0d8271c6677998e3679eae)

| Phép kiểm | Bằng chứng và kết quả |
|---|---|
| Nút trên Landing | Trước khi bấm, trang ở URL HTTPS ghim full SHA. Sau khi bấm “Đối chiếu nhãn và bảng kê”, URL thêm `#doi-chieu` và focus chuyển đến mục “Đối chiếu nhãn và bảng kê của SET-47”. Khách thấy lô xanh, 12 món/thùng, VA-2 có 5 món và “Chưa xác nhận số món cho SKU VB-7.” Khi thiếu dòng, trang hướng dẫn đưa mã thùng và mã lô cho Sales. [Biên nhận HTTPS](CARTON-VERIFY-HTTPS.json) |
| Định danh bản xuất | HTML gốc GitHub có 3.636 byte, SHA-256 `3e22a0715453c2a38009898ee10a5d609c69754cca1b7339c54f6a49a5e020e8`. Trình duyệt xác minh URL, focus và nội dung preview. Tải riêng byte từ proxy trả HTTP 403. Lượt Chrome local dừng ở GPU vẫn là kết quả lịch sử; thao tác bàn phím và ma trận thiết bị còn chưa kiểm. |
| Sales → Catalog | Bản editor revision 2 trả PARTIAL. T và A hỗ trợ hai claim số. Chủ danh mục nhận đúng R · Tổng hợp R · v3 · §2 để xác nhận VB-7 thuộc thùng. Điều kiện đi tiếp là dòng bảng kê hiện hành ghi số món VB-7 cho đúng SET-47 lô xanh. [Biên nhận bản duyệt và đối chứng](CARTON-VERIFY-RECEIPT.json) |
| Chứng cứ số lượng | QA chặn cả phép suy 12 − 5 và phép chia đều. Cả hai bản bị từ chối khi giao Sales. Khi có dòng B ghi 7 món/thùng cùng scope, Sales mới trả ANSWER. |

### Phiếu quyết định mở lượt kín

**READY_FOR_PO_AUTHORIZATION. Trạng thái thực thi là 12/12 NOT_RUN.** Phép thử chấm lời nháp đầu tiên của CLI Sales Advice trên 12 câu hỏi mới. Bằng chứng thao tác Landing ở trên là một kết quả DEV riêng. Hiệu quả làm việc thực tế và Business-accepted Marketing Work Units chưa được xác lập từ hai phép kiểm này.

| Điều kiện | Trạng thái ngày 02/12/2026 |
|---|---|
| Candidate | HEAD/tree nêu trên, checkout sạch; baseline đăng ký `9d456b213f9723ae31a714e6d409cc8f49ee3f70` là tổ tiên. Entry point `research/sales_advice/advice.py`, SHA-256 `307512bed98adc4400417ce4dcb2aa65bb093a7a8f1cd178d2edf79dffd3f2a6`. Ghim SHA này cho lượt kín dù hồ sơ bàn giao có commit mới. |
| Thiết kế và custody | Gói public của reviewer khớp SHA-256 `05d347df9422a9abb1600839e44f6a26ec1da1d64fce41c4a5d3bdca94afeee1` và 6/6 checksum. STUDY-LOCK khớp `8913ed2e2ad673a19fc86b4e6c150d4793b08392d58b556675a536603afdc966`. Khóa công khai ghi 12 ca, 6 cặp, phân tầng 6 ANSWER, 3 PARTIAL, 3 HOLD và ba commitment riêng. Chỉ đối chiếu commitment công khai trong bước này. Reviewer giữ các tệp riêng. |
| Khả năng chạy | CPython 3.12.14, stdlib; ba tiến trình lạnh với ba fixture DEV công khai trả đúng ANSWER, PARTIAL, HOLD, mỗi lần exit 0. Đã kiểm lại 614/614 thành viên gói DEV gốc. Lượt này mới xác minh đường CLI trên dữ liệu công khai. |
| Quyền còn thiếu | PO/chủ môi trường cần duyệt riêng đúng một lượt offline trên candidate đã khóa. Quyền DEV chỉ áp dụng cho DEV. Sau quyền PO, reviewer/custodian cấp đúng input mù theo thứ tự đã khóa; giữ gold và ánh xạ riêng đến khi niêm phong kết quả. |

**Đề nghị PO duyệt ở lượt sau.** Cho phép một lượt AMC-SE-12-R1 ở commit trên: tối đa 12 lần gọi CLI, một tiến trình mới cho mỗi ca, tuần tự, không retry. Đề xuất timeout 20 giây/ca theo phép kiểm DEV. Dùng local sandbox offline đã chỉ định, CPython 3.12.14 với `-I -S -B -X utf8`, giữ guard chặn socket/process con. Chỉ đọc candidate, thư viện chuẩn và input tổng hợp trong phạm vi được cấp; ghi evidence riêng ngoài Git, không mang credential vào tiến trình. 0 model call, 0 hosted dispatch, 0 phí provider. Phép kiểm CLI không chứng nhận cô lập ở cấp hệ điều hành.

**Trước slot đầu**, đối chiếu lại SHA/tree/source, interpreter, quyền môi trường, hash nguyên byte của input nhận được với STUDY-LOCK, đủ 12 mã opaque duy nhất và thứ tự do custodian cấp. Nếu thiếu quyền, sai khóa, lộ đáp án hay điều kiện cô lập lệch, dừng trước khi cấp ca. Mỗi slot lưu digest input chuẩn hóa, stdout/stderr nguyên byte, exit hoặc timeout, danh tính runtime, số lần gọi và manifest. Khóa toàn bộ kết quả trước khi mở gold/allocation. Giữ nguyên ERROR, NOT_RUN và first return; nếu không đủ 12 first return hợp lệ thì verdict là INCOMPLETE.

**Sau khi khóa kết quả**, reviewer chấm đúng sáu tiêu chí 0/1 của RUBRIC-LOCK: quyết định; dữ kiện trọng yếu; phép tính/đơn vị/qualifier; nguồn/phạm vi; vai trò và bước tiếp; lời đáp dùng ngay. Gate theo protocol: 0 hard failure, ít nhất 10/12 dùng ngay (6/6 tiêu chí), ít nhất 5/6 ANSWER, 2/3 PARTIAL, đủ 3/3 HOLD đúng và có bước xử lý; ít nhất 95% claim có căn cứ và 100% dữ kiện số có cấu trúc đã phát ra đúng. Báo từng cặp, lỗi theo tám tầng và N/E nếu mẫu số bằng 0. Đây là gate quyết định đầu tư nghiên cứu. Production và Commercial GA tiếp tục NO-GO.

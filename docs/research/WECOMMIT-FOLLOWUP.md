# Wecommit · Từ câu hỏi ở ba kênh đến một phiếu Catalog

## Phiếu công việc

| Trường | Quyết định trước khi làm |
|---|---|
| 1. ID | AMC-WECOMMIT-FOLLOWUP-02 |
| 2. Bối cảnh | Sổ nguồn còn bốn video, tám Shorts. Sales nhận từng bản tư vấn đã qua QA. Nếu cùng câu hỏi xuất hiện ở ba điểm tiếp xúc, mỗi bản có thể sinh lại cùng việc xác minh. |
| 3. Người dùng và mục tiêu | Sales giữ phần trả được cho từng câu hỏi. Catalog nhìn một lần vào cùng một dòng cần xác minh và biết các nơi phải nhận kết quả. |
| 4. Căn cứ | Yêu cầu PO, [sổ nguồn](WECOMMIT-SOURCES.md), [mẫu DEV hiện có](../../research/sales_advice/CARTON-VERIFY.md), [quy trình giao việc](../AMC-WORK-ORDER.md). |
| 5. Baseline | datnv41001/ac, research/amc-wecommit-business-journey, 373780d046c9fc0c3e5521333ac78af5c9b03b66. |
| 6. Phạm vi | Nghiên cứu 12 nguồn. Tạo danh sách việc nội bộ từ cùng lô các bản nhận hợp lệ trong DEV. |
| 7. Ngoài phạm vi | Gửi bình luận, tạo lead, cập nhật ERP, chạy Ads, đổi DB/model, phát hành runtime. |
| 8. Hành vi | Kiểm quyền ở từng lần nhận, bảo toàn lời đã duyệt, nguồn, phiếu và điều kiện báo lại. Chỉ gom phần xác minh Catalog có căn cứ nhận diện trùng. |
| 9. Kỹ thuật | Python 3.12.14 stdlib, dùng lại ReviewDesk và Sales Advice. Một lượt tổng hợp trong bộ nhớ. |
| 10. Tiêu chí | Cùng câu hỏi, SKU, lô, chính sách và hồ sơ hiện hành tạo một việc cho Catalog, vẫn truy ngược ba bản giao. Khác hồ sơ hoặc điều kiện phải tách. |
| 11. Kiểm thử | Đối chiếu đầu ra cũ và mới trên cùng ba yêu cầu DEV. Đối chứng đủ nguồn, HOLD, sai scope, mất quyền, đổi nguồn và sửa nội dung sau duyệt. |
| 12. Quyền | Chỉ dùng dữ liệu công khai/tổng hợp. Kết quả nội bộ do Sales có quyền đọc trong scope của fixture. |
| 13. Tài liệu | Cập nhật sổ nguồn, hướng dẫn sử dụng và HANDOFF. |
| 14. Bằng chứng | Mốc lời thoại từng video, output trước/sau, test hồi quy và checksum. |
| 15. Dừng, rollback, bàn giao | Dừng nếu cần dữ liệu thật hoặc quyền ghi. Có thể bỏ bước tổng hợp để dùng từng phiếu Sales như cũ. Reviewer kiểm có mất việc hoặc gom nhầm không. |

## 12 mục đã kiểm trực tiếp ngày 06/12/2026

Mở bản chép lời có mốc trên trang YouTube của từng ID, rà các đoạn liên quan và đoạn kết. Các liên kết dẫn đến đúng thời điểm có thể kiểm lại. Phụ đề tiếng Việt có lỗi nhận dạng. Phần ghi dưới đây là diễn giải của AMC. Các con số và trải nghiệm của tác giả chưa được kiểm chứng độc lập. Có thể truy cập lời thoại cho toàn bộ 46 video và 11 Shorts thuộc danh sách chọn đọc sâu qua hai lượt.

| Nguồn và mốc | Điều thực sự có trong lời thoại | Phòng, quyết định và cách nhận biết có ích |
|---|---|---|
| [Vòng cải tiến AI, 05:28–10:50](https://www.youtube.com/watch?v=eAqR-ptRBkk&t=328s) | Demo trợ lý tổng hợp email, lịch và tài liệu công việc buổi sáng. Sau đó tác giả đưa vòng cải tiến lên quy mô nghiên cứu và hạ tầng. | **Điều hành, Account.** Phần dùng được là một bản tổng hợp có thể quay về từng đầu việc. DEV giữ cả ba nơi cần nhận kết quả khi gộp một việc xác minh. Kết nối hộp thư doanh nghiệp cần mục đích và quyền riêng. |
| [Model nhỏ, 12:50–17:42](https://www.youtube.com/watch?v=ipdnadayIHk&t=770s) | Tác giả so năng lực và chi phí cho các nhiệm vụ hẹp trong một hệ có nhiều lần gọi model. | **AI Ops, Finance.** Nhận diện cùng một edition và điều kiện báo lại là phép so khớp xác định. Dùng Python hiện có. Nếu đề xuất model cho câu hỏi diễn đạt khác nhau, phải đo cả tỷ lệ gom nhầm và công sửa trên đầu vào mới. |
| [Thiết kế Search, 08:00–08:58](https://www.youtube.com/watch?v=ihp2twFPfG4&t=480s) | Tác giả dùng dấu vân tay nội dung để nhận bản trùng trong quá trình thu thập trang. | **Knowledge, Catalog.** Hai nơi có thể dẫn cùng một phiếu. AMC dùng dấu vân tay của bản đã duyệt và toàn bộ việc cần xác minh, giữ nơi sử dụng ở danh sách riêng. Kiểm âm khi đổi revision hoặc đổi lô. |
| [Chọn database, 01:43, 07:22, 09:29–11:36](https://www.youtube.com/watch?v=f-G8M_Ko4KI&t=103s) | Ví dụ sàn bán nhiều ngành hàng làm rõ sự khác nhau của trường dữ liệu. Tác giả tiếp tục xét bản quyền, đào tạo, giới hạn vận hành và cộng đồng hỗ trợ. | **Platform, Finance.** Việc đang cần chỉ là tổng hợp một đợt bàn giao. Bảng tra trong bộ nhớ đủ cho DEV. Đề xuất kho bền vững chỉ đáng xét khi có nhu cầu điều phối nhiều đợt, phục hồi và người sở hữu dữ liệu. |
| [Ba phần của hệ thống, 01:15–02:30](https://www.youtube.com/watch?v=6mVRt0wQvj8&t=75s) | Ví dụ tách nhận đăng ký và chuyển dữ liệu vào CRM khỏi đọc lời tư vấn để hiểu vấn đề của khách. Dashboard là nơi nhiều người làm chung. | **CRM, Sales Ops.** Tách đầu việc Catalog dùng chung khỏi từng bản trả cho Sales. Lượt nhắc tới FAQ hay Landing chưa xác lập một khách mới hoặc consent. DEV có ba bản giao, không phát sinh lead. |
| [Rủi ro khi cấp quyền AI, 01:35–02:28](https://www.youtube.com/watch?v=sOuSUr_bjpM&t=95s) | Từ câu chuyện xóa nhầm DB, tác giả chỉ ra sự khác biệt giữa dặn bằng prompt và cấp quyền đọc, duyệt quyền thay đổi ở môi trường. | **QA, Security.** Mỗi lần nhận bản tư vấn đều đi lại qua kiểm quyền Sales/QA. Một lượt hợp lệ trước đó không cho phép lấy lượt sau đã sửa nội dung hoặc bị thu hồi quyền. Có đối chứng DEV. |
| [Retention đối thủ, 00:14–00:44 và 00:58–01:31](https://www.youtube.com/watch?v=dpe8RbANtuo&t=58s) | Tác giả chọn mốc 30 giây trên video của mình, rồi so dự đoán về logo và vị trí webcam với thời điểm chúng xuất hiện trong video khác. | **Content, Creative, Analytics.** Editor có thể ghi “logo xuất hiện ở 01:41” và đề xuất thử câu mở. Chỉ Analytics có dữ liệu kênh được phép mới điền retention. Với video DEV, retention và lift đều N/E. [Định nghĩa Intro của YouTube](https://support.google.com/youtube/answer/9314415?hl=en) |
| [Vì sao giao việc chi tiết vẫn sai, 00:58–01:55](https://www.youtube.com/watch?v=qf1VjDqrP50&t=58s) | Tác giả đi ngược từ đích, hỏi rõ đầu vào/đầu ra mỗi bước và kiểm các bước có lắp vào nhau được không. | **PM, Editor, QA.** Điều kiện hoàn thành nằm trên chính phiếu Catalog. Khi đọc riêng, người nhận biết tài liệu hiện có chứng minh gì, trường nào còn thiếu, khi nào trả lại cả ba nơi. |
| [AI trong hành trình bán hàng, 00:24–00:56 và 01:35–02:08](https://www.youtube.com/watch?v=kCcs1_TBhKQ&t=95s) | Tác giả dùng câu hỏi và bình luận để chọn đoạn nội dung, sau đó dùng AI hỗ trợ tư vấn viên chịu trách nhiệm với khách. | **Research, Sales Enablement.** Một thắc mắc lặp là ứng viên để sửa FAQ. Bản tư vấn phải giữ phần trả được ngay và người quyết định phần còn thiếu. Sau khi có người dùng thật mới đo liệu FAQ đã giảm hỏi lại. |
| [Trả lời bình luận, 00:00–00:30 và 02:07–02:46](https://www.youtube.com/watch?v=RIdUF9WMnnw) | Tác giả mô tả đưa người hỏi tới nội dung đã giải đáp và cá nhân hóa phản hồi theo câu hỏi trên nhiều nền tảng. | **Community, Landing, Sales.** Dùng lại đúng hướng dẫn đã duyệt ở ba điểm tiếp xúc. Mỗi nơi vẫn có lời trả và tham chiếu riêng. Dùng lại cùng nguồn không đồng nghĩa cho phép tự gửi bình luận. |
| [Trước khi làm Second Brain, 00:15–00:47 và 01:14–02:17](https://www.youtube.com/watch?v=E9WYFZHRUjo&t=74s) | Tác giả lần ngược từ doanh thu, chỉ ra phần lên ý tưởng và dàn ý tốn công trong công việc của mình, rồi chọn phân tích bình luận làm bước đầu. | **Strategy, Research, Product Marketing.** Chọn một nút thắt có thể đếm ngay trên dữ liệu đang có. Với AMC, đo số dòng việc Catalog và số bản trả còn đủ nguồn. Giờ nhân viên và tác động doanh thu cần quan sát riêng. |
| [Thử ngân sách quảng cáo, 00:28–00:55 và 01:12–01:59](https://www.youtube.com/watch?v=ZiyIokf2CpY&t=28s) | Tác giả kể đã chi gần 7 triệu cho bốn lead trong giai đoạn đầu, sau đó đề xuất đổi sang các đoạn tư vấn ngắn và thử nhiều nội dung. | **Performance, Commercial, Finance.** Lập giả thuyết đổi creative, ghi chi, nghĩa lead và cửa sổ chuyển đổi; chủ ngân sách quyết định việc thử. Một lead chưa cho biết có đơn hay lợi nhuận. AMC chưa có số kinh doanh cho ca này. |

## Kết quả DEV

Ba điểm tiếp xúc tổng hợp cùng dùng một bản Guide đã duyệt cho **SET-47, lô xanh**. Cách đối chiếu cũ là gọi trực tiếp `ReviewDesk.receive` từng lần. Cách mới gọi lại cùng hàm cho từng bản rồi tạo danh sách riêng cho Catalog. Cả hai cách dùng chính các đầu vào và quyền DEV ấy.

| Đầu ra quan sát | Từng lần nhận | Danh sách điều phối |
|---|---:|---:|
| Việc xác minh VB-7 cần đọc nếu làm theo danh sách | 3 mục giống nhau trong 3 bản | 1 mục, trỏ về cả 3 nơi |
| Bản tư vấn đủ quyết định, lời khách, claim, nguồn và điều kiện tiếp tục | 3 | 3, khớp nội dung theo từng bản |
| Khi bổ sung bảng kê hiện hành có số VB-7 | Trả được 7 món theo fixture | 3 bản trả được, 0 phiếu Catalog |
| Giờ công, tỷ lệ bán, retention và lợi nhuận thực tế | N/E | N/E |

**Lời Sales do thành phần hiện hữu trả về:** “Mỗi thùng SET-47 (lô xanh) có 12 món. Trong đó, mã VA-2 có 5 món. Chưa xác nhận số món cho SKU VB-7. Cần đối chiếu bảng kê đóng gói của đúng lô.” Catalog nhận phiếu dẫn **R · Tổng hợp R · v3 · §2** về thành phần và phải tìm dòng định lượng đúng VB-7. Sales vẫn phụ trách câu hỏi giá đi kèm. Hai lần cùng hỏi nhưng hồ sơ ở trạng thái HOLD được giữ riêng.

**Đối chứng sản phẩm khác.** Bốn lượt DEV dùng hai mã BOX-86/BOX-96, hai lô và câu hỏi về CF-3/MC-6. Chỉ hai lượt BOX-86 lô tím dùng cùng edition được gom. BOX-86 lô vàng và BOX-96 lô tím mỗi lượt giữ một phiếu. Tên gần giống hoặc cùng lời cần xác minh không cấp quyền gộp.

**Cách chạy trong DEV.** Từ gốc nhánh nghiên cứu, chạy `python -I -S -B -X utf8 research/sales_advice/test_catalog_queue.py --demo` để xem JSON trước/sau, bỏ `--demo` để chạy 11 test mới. Bản cuối có thêm 28 test hồi quy ở bốn tệp về CTA, biên tập, handoff và work order. Tất cả 39 test đạt. Pytest toàn repo chưa chạy được do interpreter DEV stdlib thiếu pytest. Không cài thêm gói. Một test RED phát hiện việc sửa điều kiện trên phiếu Catalog còn làm đổi theo bản Sales trong bộ nhớ. Sau khi tách hai bản, test này đạt. [Đầu ra trước và sau](../evaluation/work-order-context/catalog-queue-dev.json).

**Phạm vi.** Đây là bản tổng hợp nội bộ theo một lô đầu vào trong bộ nhớ. Người gọi gắn từng điểm tiếp xúc với đúng Guide đã duyệt. Công cụ chưa nhận diện câu hỏi tự do, chưa đánh giá hai đoạn văn gần nghĩa và chưa đóng phiếu qua nhiều ngày. Khi chủ nghiệp vụ xác nhận việc và ca sử dụng, đo số lần thực sự phải tra nguồn, thời gian đối soát và số bản giao được người bán chấp nhận. Chỉ khi đó mới quy được thay đổi thành công lao động hay giá trị kinh doanh.

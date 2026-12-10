# AMC-EDITOR-CLAIM-01 · Bàn giao bản biên tập thùng hỗn hợp

**Kết quả DEV cục bộ** · Catalog tổng hợp → Content thật → HTML và SEO Landing thật → Sales research. Luồng cho phép editor viết lại lời tư vấn bằng các mệnh đề số lượng nguyên vẹn từ nguồn, sắp xếp lại thứ tự, chọn lời dẫn và giữ việc cần đối chiếu. QA tổng hợp duyệt một bản cụ thể. Sales nhận đúng lời editor, cùng decision, claim và việc cần xác minh của bộ tư vấn nguồn. [Mã kiểm](test_editor_claim.py) · [Biên nhận DEV](EDITOR-CLAIM-RECEIPT.json)

| Cùng thùng SET-47, lô xanh | Điều đã quan sát |
|---|---|
| Bảng kê có tổng 12, VA-2 có 5, thiếu số lượng VB-7 | Phiên bản 1 giữ lời Sales gốc. Phiên bản 2 ghi riêng hai dữ kiện có nguồn, VB-7 chưa xác nhận và việc đối chiếu đúng lô. Sau khi QA duyệt, Content preview, HTML, meta description và Sales đều giữ nội dung của bản 2. Sales trả PARTIAL. |
| Editor thêm “Mã VB-7 có 7 món.” hoặc “Mỗi mã có 6 món.” | Hai bản đều bị từ chối tại QA với `copy_not_grounded`. Ở cửa nhận của Sales, cả hai trả `approval_missing`. Giữ bản nháp bị chặn trong evidence. |
| Sửa riêng HTML hoặc metadata sau khi QA duyệt | Hai trang đều bị chặn tại Sales với `delivery_changed`. Biên nhận lưu digest đã duyệt và digest byte thực nộp. |
| Bảng kê thực sự ghi VB-7 có 7 món | Sales trả ANSWER. Claim số lượng theo mã dẫn đến nguồn B. Khi chưa có dữ kiện, Sales trả HOLD và yêu cầu đối chiếu mã trên nhãn. |
| Ca biên | Test kiểm bản cũ, nguồn lên revision mới, nguồn bị rút, sai tenant/client/brand, SKU hoặc lô, bỏ qualifier, thêm lời hứa thương mại, tự duyệt, mất quyền QA, hồ sơ khác và nội dung bị native Content lọc. |

### Thiết kế và biên bằng chứng

`ReviewDesk` chỉ giữ **một work order DEV trong bộ nhớ**. Bên điều phối truyền scope, danh tính và grant tổng hợp. Mỗi bản lưu parent digest, revision, người biên tập, SKU, snapshot Catalog, source bindings và digest của text/Content/HTML. Chấp nhận submit mới làm hết hiệu lực quyết định QA trước. Gửi vào và nhận ra đều phải đúng scope. Tại Sales, đọc lại snapshot, từng nguồn và quyền QA hiện tại. Copy đã thay lén hoặc trang cũ bị chặn dù hai bản cùng nói đúng tổng 12.

Bản rewrite dùng câu có nguồn nguyên vẹn và lời dẫn/kết đã định nghĩa. Đây là giới hạn chủ động của DEV. Chấm tương đương ngữ nghĩa cho câu tự do, lưu trữ qua restart, kiểm danh tính thật và phê duyệt nhiều editor đồng thời thuộc bước đánh giá riêng. Cấu trúc gắn tác giả, revision, digest và reviewer tham khảo [signoff hiện hữu của Studio](../../app/c3_studio_routes.py). Ranh giới ở đây chỉ là test local. Chưa gọi Catalog API/Studio/PostgreSQL/CRM, chưa dùng ca kín hoặc dữ liệu doanh nghiệp.

### Tái kiểm

Dùng CPython 3.12.14 với môi trường con tối thiểu, tắt site/bytecode và guard socket/process của hồ sơ DEV. Chạy các entry point `test_advice.py`, `test_mixed.py`, `test_mixed_handoff.py`, `test_carton_reply.py` và `test_editor_claim.py` trong thư mục này. Thêm `--evidence <thư-mục-mới>` vào test biên tập để xuất Catalog, editor text, Content, HTML, quyết định QA và kết quả Sales của từng ca chính. Gói evidence ngoài Git có launcher, transcript, commit/tree và manifest.

Mốc so là Sales `ef7932bf363fc13f3aef5da87895015c4ec5bf34`, nhánh triển khai tách từ commit tài liệu `54cb977a913acab5d7286c7ea04fea9bb67ca742`. Phép thử RED ghi bản cũ từ chối cả bản sửa giữ đúng dữ kiện. Toàn bộ 27 ca handoff cũ được so lại từng byte ở năm file mỗi ca. Bảng tổng hợp 27 ca và 10 đối chứng âm cũng khớp. Suite DEV gồm 73 unit test, trong đó 9 test mới. Các lượt xuất evidence lặp cùng ca không cộng lần hai. Full pytest của ứng dụng chưa chạy vì môi trường standard library đã duyệt thiếu pytest.

**Việc reviewer cần quyết định** · Cách trình bày theo dòng có giúp Sales giải thích đủ phần đã biết và giao đúng việc cho Catalog hay còn phải chỉnh? Chỉ xin quyền chạy bộ 12 ca kín sau review candidate. WORK_ORDER_PENDING và số Business-accepted Marketing Work Units bằng 0.

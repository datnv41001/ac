# Tư vấn thùng hỗn hợp khi bảng kê chưa đầy đủ

Sales cần giải quyết hai việc trong một cuộc trao đổi: trả lời ngay số lượng có căn cứ và yêu cầu đúng phiếu cho phần còn thiếu. Trong ví dụ DEV, nhãn của thùng SET-47 lô xanh ghi 12 món/thùng. Nếu bảng kê chỉ xác nhận 5 món VA-2 thì có thể nói cả hai con số. Số món của VB-7 vẫn chờ phiếu thành phần đúng lô. Khi khách chỉ hỏi số món của từng mã và hồ sơ chỉ ghi tổng, kết quả là HOLD.

## Quy tắc và nguồn

| Hướng dẫn đã đọc ngày 02/12/2026 | Áp dụng trong candidate | Giới hạn |
|---|---|---|
| [GS1 Global Data Model, 1.16, mục 2.4](https://ref.gs1.org/guidelines/gdm-implementation/1.16.0/#page=22) | Tách tổng số đơn vị trong kiện, danh tính từng thành phần và số lượng của thành phần đó. Chỉ cộng các dòng thành tổng khi có danh sách thành phần đầy đủ cùng quy cách. | SKU nội bộ của fixture; chưa thiết lập ánh xạ GTIN. |
| [GS1 General Specifications, 25.0, dynamic assortment](https://ref.gs1.org/standards/genspecs/25.0.0/?v=1#page=26) | Tổng cố định có thể đi cùng cơ cấu thay đổi. Với kiểu thùng này, Sales cần bảng kê cho thùng cụ thể trước khi hứa số món từng mã. | Nguyên tắc mô hình hóa; hồ sơ nguồn xác định quy cách của từng mặt hàng. |
| [Shopify, Fixed bundles bằng product variant](https://shopify.dev/docs/apps/build/product-merchandising/bundles/add-variant-fixed-bundle) | Dùng quan hệ cha–thành phần và số lượng theo mã làm đối chứng cho thùng cố định. | Tài liệu nền tảng, chỉ đọc. Chưa tích hợp Shopify hoặc đo kết quả bán hàng. |

Phiếu DEV dùng trường tổng số món, số món của một SKU, danh sách SKU cố định đầy đủ và kiểu thành phần. Mỗi phiếu gắn SKU cha, phạm vi, revision, trạng thái và digest. Chỉ dùng số nguyên dương theo đơn vị món/thùng. Trích đoạn mang điều kiện chưa xử lý chuyển cho người giữ danh mục. Khi nguồn xung đột, chỉ giữ các kết luận còn căn cứ độc lập. Bản kê khai có hai mã và tổng 12 chưa đủ để kết luận mỗi mã 6 món. Phép trừ phần còn lại cũng cần bằng chứng về thành phần, phạm vi và quy cách; candidate chuyển việc đó về Catalog.

## Đường bàn giao giữa các vai trò

Các tên vai trò lấy từ `catalog/agent_roles.json`. Đây là phân công nghiệp vụ áp dụng vào kiểm thử cục bộ. Mỗi bước có một đầu ra và một người có trách nhiệm xử lý ngoại lệ.

| Bước | Trách nhiệm | Đầu ra và điều kiện chuyển tiếp |
|---|---|---|
| Catalog · Digital Asset Librarian và người phụ trách danh mục | Thu nhãn và bảng kê, kiểm SKU cha, lô, cấp bao gói, phiên bản, đơn vị và quyền sử dụng. Người phụ trách danh mục xác nhận sự đầy đủ của bảng kê. | Snapshot JSON tổng hợp đã kiểm schema và digest. Đổi phạm vi hoặc thu hồi nguồn làm mất hiệu lực bàn giao. |
| Brief · Product Marketing GTM | Ghi câu hỏi của khách theo từng phần. Chọn thùng/đơn vị khách thực sự hỏi. | Phần đã biết, phần thiếu và việc cần xác minh; cùng snapshot cho Content và Sales. |
| Content · Copywriter/Content Strategist | Biên tập phần được phép nói, giữ qualifier và đề nghị kiểm nhãn/bảng kê. | Fixture chuyển claim, giới hạn và brief vào hàm đóng gói Content `app.c3_assets.artifacts`. Hàm trả buyer copy, SEO, preview và bản đối chiếu nguồn. |
| Landing · Website/CRO Specialist và Content QA | Đối chiếu phần khách nhìn thấy và meta description, kiểm bản HTML được giao đúng phiên bản đã duyệt. | HTML từ `app.production_landing.produce`. QA DEV đối chiếu bản nội dung và trang với cùng snapshot. Sửa thêm một câu hoặc xóa cảnh báo cần duyệt lại. |
| Sales · Solutions Consultant | Kiểm lại phiên bản và phạm vi khi tiếp nhận. Trả lời phần khách hỏi, chuyển Catalog xác minh nếu còn thiếu. | JSON Sales có decision, claim, nguồn, việc được giao và điều kiện trả lời tiếp. Quyền giao dịch và xuất bản vẫn cần cấp riêng. |

Cả bốn khâu dùng chung nguồn. Bản đồ claim → source ID/revision/digest nằm trong receipt đi kèm HTML. HTML khách xem chỉ mang nội dung. Trong đối chứng, hàm dựng Landing vẫn chấp nhận câu “Mỗi mã có 6 món.”; lớp QA thử nghiệm chặn bản đó trước khi Sales nhận. Kiểm tra toàn văn ở đây dựa trên bản duyệt tất định, nên một thay đổi câu chữ hợp lệ cũng cần review lại. Checkpoint Content trong phép thử được chuẩn bị từ claim của candidate; đây chưa phải phép đo chất lượng biên tập tự động.

## Phạm vi kiểm định

Lượt sau đã kiểm [vòng editor sửa, QA duyệt và Sales nhận lại đúng revision](EDITOR-CLAIM.md). Đối chứng bao gồm phần dư 7 món chưa có nguồn và trang SEO bị thay sau duyệt.

Dùng `test_mixed.py` kiểm logic Sales và `test_mixed_handoff.py` kiểm bản bàn giao, preview Content, HTML, metadata và nguồn. Hai entry point Content/Landing là mã gốc của AMC. Snapshot Catalog và phân công vai trò là dữ liệu DEV. Catalog API, ACL PostgreSQL, Studio, publish, CRM và thao tác của nhân viên chưa được kiểm chứng trong lượt này. Thiếu kết nối API không làm mất giá trị của việc kiểm claim trên HTML; nó giới hạn kết luận về sự liền mạch của quy trình triển khai. Nguồn gốc rubric và ba DEV dùng chung với đợt Sales Advice trước. Mẫu số độc lập 12 ca chưa mở.

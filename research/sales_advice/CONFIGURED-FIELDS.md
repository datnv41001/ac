# AMC-SALES-CONFIGURED-FIELDS-01

1. **Task ID** · AMC-SALES-CONFIGURED-FIELDS-01.
2. **Bối cảnh** · Trên DN-87, cả 24 first return của `a3046d6e` đều hỏi lại nhãn, bỏ 52 dữ kiện đủ căn cứ và tám phiếu Catalog cần có.
3. **Mục tiêu nghiệp vụ** · Khách nhận được phần Sales có thể xác nhận ngay. Catalog chỉ nhận trường còn thiếu hoặc tranh chấp.
4. **Căn cứ** · SALES-ADVICE/1, chỉ đạo PO và REVIEW-RECEIPT.json SHA-256 `86088b0a318e4ba85f4af94a90d4abd3c1e876066b1a62dc9d2ca7a886680900`.
5. **Baseline** · datnv41001/ac, research/amc-sales-measure-dispute tại `5598d2a64fc879f66f4d0a486cb92a3f1017a127`. Entry giống candidate đã thử `a3046d6e`.
6. **Phạm vi** · Phân giải một SKU và biến thể, sau đó chọn nguồn theo từng trường, cấu hình sử dụng và bộ phận. Tư vấn dung tích, màu bộ phận, khối lượng linh kiện đi kèm.
7. **Ngoài phạm vi** · Chạy lại holdout, thay đổi schema, baseline phát hành và production.
8. **Yêu cầu** · Giữ nguyên đơn vị, qualifier, thao tác lắp/tháo, vị trí và tài liệu. Giao Catalog giá trị, revision, vị trí cho từng phiếu tranh chấp, hoặc đúng phép đo cần bổ sung.
9. **Kỹ thuật** · CLI và standard library hiện có, Decimal cho quy đổi, dữ liệu tổng hợp.
10. **Tiêu chí** · Không chọn phiếu sai cấu hình hoặc bản cũ. Thiếu một thuộc tính vẫn trả phần độc lập. Chỉ xin khách làm rõ cấu hình nếu câu hỏi thực sự chưa xác định.
11. **Phép kiểm** · RED/GREEN, DEV trên dòng sản phẩm khác, so CLI parent/candidate cùng input, đảo thứ tự nguồn, đối chứng về phạm vi, cơ sở đo và quyền, hồi quy Sales.
12. **An toàn** · Kiểm quyền và digest trước khi sử dụng nguồn. Worker DEV không credential, chặn socket và tiến trình con.
13. **Tài liệu** · Phiếu này, HANDOFF và lộ trình nghiên cứu Sales.
14. **Bằng chứng** · Chẩn đoán đối chiếu mã parent với receipt, raw DEV, kiểm thử, bundle, manifest và checksum khóa candidate.
15. **Dừng/bàn giao** · Giữ lịch sử; rollback về parent. Reviewer đánh giá độc lập candidate mới, báo ca dùng ngay/cần sửa và việc giao sai.

## Vì sao Sales hỏi lại nhãn

Đối chiếu 24 first return đã niêm phong với ba hàm chọn nguồn của parent cho thấy `identity` đã chọn đúng DN-87 bản nắp liền. Tiếp đó `scoped_rows` yêu cầu khớp một chuỗi phạm vi cho cả câu. Phiếu dung tích quy định vị trí khay, phiếu màu áp dụng cho hai trạng thái và phiếu cân áp dụng cho khay rời. Không dòng nào tới bước xét từng trường. Ngoài ra, bộ tách câu cắt mất cụm “và không có nắp khay” khỏi điều kiện cân. SHA-256 archive lịch sử là `843ac89b16f1652698c680df148266d346e4ff660bbd5e745c4457e0106c3c12`.

## Điều Sales và Catalog nhận được

Với câu DEV mới dùng đúng bốn dòng nguồn đã chấm, Sales trả màu xanh chàm cho lớp bọc vải của quai (LD L3) và 380 g cho vỏ khay rỗng, khô, không có nắp (PH P6). Khách được báo dung tích tới vạch chứa khi gắn khay ở rãnh trên còn tranh chấp. Phiếu Catalog ghi 18,6 L tại VT V4 bảng 2 hàng D và 19200 mL tại NK N8 trang 6 ô C3. Chỉ xác nhận dung tích sau khi Catalog chỉ ra phiếu và giá trị áp dụng. [First return nguyên văn](CONFIGURED-FIELDS-DN.json).

## Đối chứng DEV

24 ca CLI trên bình ủ trà tổng hợp mới UT-53 kết hợp sáu bộ nguồn với bốn cách hỏi. Trên cùng input, parent đạt 0/24, candidate đạt 24/24 theo assertion DEV. Có 16 ANSWER và 8 PARTIAL. Bốn ca PARTIAL chuyển hai phiếu dung tích mâu thuẫn cho Catalog; bốn ca còn lại xin đúng phép đo thiếu. Ba fixture DEV công khai cũ giữ stdout giống nguyên byte. Ma trận 24 ca độc lập với ví dụ DN-87 sử dụng nguồn đã biết. Lượt DN-87 trước vẫn là 0/24 dùng ngay tại `a3046d6e`.

193 unittest Sales đạt, gồm 15 test trong mô-đun mới. Các đối chứng kiểm đổi thứ tự nguồn, nguồn hết hiệu lực, sai digest, quyền hết hạn, đổi vị trí, sai bộ phận, sai vạch đo, sai điều kiện cân, phần nhắc lại và hai câu đổi cấu hình. Test phát hiện và khóa lỗi lấy màu từ phần khác và lỗi dùng cấu hình của câu sau để trả câu trước. Toàn bộ chạy bằng Python 3.12.14 standard library. Bộ pytest toàn ứng dụng chưa chạy do interpreter cô lập không có pytest.

Phạm vi đã thử là nguồn có SKU, biến thể và điều kiện ghi tường minh. Cách diễn đạt khác của tài liệu, câu hỏi và mức dùng ngay của lời tư vấn cần reviewer đánh giá riêng. Bước kế là kiểm trường nào trả được, trường nào cần Catalog, và Sales có buộc khách xác nhận lại điều đã nêu hay không. GT-82 giữ 40/40 tại parent; R2 giữ 0/12 dùng ngay và R1 giữ 12/12 NOT_RUN.

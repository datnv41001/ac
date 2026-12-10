# AMC-SALES-MEASURE-DISPUTE-01

1. **Task ID** · AMC-SALES-MEASURE-DISPUTE-01.
2. **Bối cảnh** · Reviewer dùng ngay 29/36 lời đáp của parent. Năm ca chưa diễn đạt đúng tranh chấp số đo và hai ca phát sinh việc Sales từ lời nhắc lại.
3. **Mục tiêu** · Sales trả ngay phần đã có nguồn. Catalog có đủ chứng từ để quyết định số đo áp dụng mà không phải tra lại từ đầu.
4. **Căn cứ** · SALES-ADVICE/1, yêu cầu PO về QL và PD, [vòng trước](QUALIFIED-READING.md), receipt reviewer SHA-256 `6428629cb81e56b7ece80abd7d08ab63b3f3e91d65589abf3a3b9411c1a1a734`.
5. **Baseline** · datnv41001/ac, research/amc-sales-qualified-reading, `317796ddbac5561020bd23847448c238621efa68`.
6. **Phạm vi** · Chiều cao toàn sản phẩm theo cấu hình và tư thế, phân luồng lời nhắc có SKU cuối câu.
7. **Ngoài phạm vi** · R1, R2, thay đổi baseline phát hành và triển khai.
8. **Yêu cầu** · Khách biết phiếu đang bất nhất. Catalog nhận đúng giá trị, đơn vị, source ID, tài liệu, revision và vị trí. Lời nhắc giữ nguyên việc thật sự còn mở.
9. **Kỹ thuật** · CLI Sales tất định hiện có, Python 3.12.14 standard library.
10. **Nghiệm thu** · Bảo toàn điều kiện đo, trả lời phần đủ nguồn, phân biệt tranh chấp với thiếu số đo và với hai tư thế khác nhau. Một quy đổi tương đương không tạo tranh chấp.
11. **Phép thử** · DEV RED/GREEN với sản phẩm và phiếu mới, hoán vị nguồn và thứ tự điều kiện, đối chứng thay đổi biến thể/tư thế, so sánh lời nhắc với câu gốc, hỏi thêm, kiểm qua CLI và hồi quy Sales.
12. **An toàn** · Dữ liệu tổng hợp cục bộ, bỏ credential của worker, chặn network và process launch trong Python.
13. **Tài liệu** · Cập nhật HANDOFF, roadmap và ví dụ lời đáp kèm hai phiếu QL/PD.
14. **Bằng chứng** · Khóa commit/tree, source digest, stdin/stdout/stderr, kết quả đối chứng parent/candidate, manifest và ZIP.
15. **Dừng và bàn giao** · Bảo toàn first return. Rollback về parent. Reviewer quyết định tính hữu ích trên ca mới sau khi khóa candidate.

## Kết quả qua CLI

Trên câu hỏi mới về BD-71 bản gọn, Sales dẫn NT và trả ngay màu vàng nghệ chỉ áp dụng cho gờ chặn mép dưới. Sales báo hai phiếu hiện hành chưa thống nhất về chiều cao sau khi tháo cả bốn chân, mặt bàn nằm ngang. Chỉ Catalog nhận hai số đo cần phân xử. QL ghi 267 mm, revision Q3, Bảng H dòng 7. PD ghi 279 mm, revision P9, Trang 2 ô H4. Catalog cần chỉ ra giá trị áp dụng, phiếu có hiệu lực và vị trí trước khi Sales trả số cho khách. [First return QL/PD](MEASURE-DISPUTE-QL-PD.json).

24 ca DEV mới dùng bàn cân nhãn CN-58. Cùng bộ nguồn được hỏi theo bốn cách, ở hai trạng thái mã tấm kê và ba trạng thái đo. Với cùng bộ tiêu chí cho lời khách và phiếu nội bộ, parent đạt 12/24, candidate đạt 24/24. Phép kiểm riêng đối chiếu toàn bộ phản hồi có và không có câu nhắc ở cả hai trạng thái mã. Khi khách hỏi thêm giá hoặc chiều cao, phần hỏi thêm vẫn được xử lý. Hai số đo ở đơn vị khác nhau nhưng quy đổi bằng nhau được nhận diện là cùng giá trị.

178/178 unittest Sales đạt. Hai phép hồi quy cũ nay kiểm theo trường cần phân xử và ràng buộc từng giá trị với đúng phiếu, revision, vị trí. Ba ca DEV công khai giữ nguyên stdout theo byte. Bộ pytest toàn ứng dụng chưa chạy do interpreter stdlib thiếu pytest. Các lỗi độc lập cũ ở 08, 13, 20, 33, 35 (phân xử), 11 và 34 (nhắc lại) giữ kết quả gốc của parent `317796dd`.

<a id="review-doc-lap"></a>
## Kết quả reviewer trên GT-82

Reviewer khóa tiêu chí và đầu vào trước khi chạy đúng candidate `a3046d6e294250572643aa636517e86280013f93` (tree `f0fae6a4c0f12c25aef64af459c883c25075abc3`). Trên 40 lần trả lời đầu tiên cho bàn ghép tranh GT-82, cả lời gửi khách và việc giao nội bộ dùng ngay ở **40/40**, đúng 12 ANSWER và 28 PARTIAL. Có 80/80 khẳng định về sản phẩm truy được đúng nguồn. Mỗi ca chạy CLI một lần, exit 0, stderr rỗng. QL/PD và 24 ca DEV được tính riêng.

| Reviewer kiểm điều gì | Quan sát độc lập |
|---|---|
| Hai phiếu trái số đo ở cùng cấu hình và tư thế | 12/12 báo khách chưa thống nhất, giữ phần đủ nguồn, giao Catalog đủ từng số đo, đơn vị gốc, source ID, tài liệu, revision và vị trí. Các ca 09, 16, 29, 34, 38, 40 chỉ tranh chấp chiều cao. Các ca 10, 13, 15, 31, 32, 35 tách thêm một việc phân xử mã khay. |
| Đổi đơn vị, đổi tư thế hoặc thiếu số đo | 8/8 nhận ra 254 mm và 25,4 cm bằng nhau. 8/8 chọn đúng số đo theo tư thế. Chỉ 4/4 ca thực sự thiếu số đo mới yêu cầu Catalog đo. |
| Câu nhắc có SKU cuối | Ca 05 giữ đúng việc phân xử mã khay như ca nền 28. Ca 08 trả đủ hai trường như ca nền 20. Cả 20/20 câu nhắc có hỏi thêm chiều cao đều xử lý phần hỏi thêm. Số việc làm rõ thừa cho Sales bằng 0. |

Ví dụ ở ca 13, Sales trả ngay màu đỏ son chỉ áp dụng cho núm của ngăn trên. Với chiều cao sau khi tháo cả bốn chân, mặt bàn nằm ngang, Catalog nhận 254 mm từ MZ (Sổ kiểm bàn ghép tranh, M8, Bảng H dòng 14) và 26,1 cm từ BX (Biên bản đo khung bàn, B5, Trang 9 ô H2). Sales chờ Catalog xác nhận giá trị áp dụng trước khi báo số cho khách.

| Bằng chứng đã khóa | SHA-256 |
|---|---|
| Khóa tiêu chí và đầu vào trước lượt chạy | `8d624a471d4cf117e21a04089cb17f841b301f82f491693bd1b1da7398db0c90` |
| Khóa 40 first return | `6d128b61722edf56c132667c208d66b6e049176e968debff3a188bdbd26256d6` |
| FIRST-RETURN-EVIDENCE.zip | `8f62fe8da55ca53670ac1d3c649f41a2c7406ed0bebb13aa92f00240eabf86b7` |
| INDEPENDENT-REVIEW-RECEIPT.json | `fde937e8faddd2427986df082ca28f292e4b6029538025461b4cbce964c67d1b` |

Kết quả 40/40 chỉ bao phủ bộ tổng hợp GT-82 của reviewer. Mức dùng ngay ở dòng sản phẩm khác và thời gian tiết kiệm cho nhân viên thực tế còn chưa đo. R2 giữ NO-GO, 0/12 dùng ngay tại `96edee28`. R1 giữ 12/12 NOT_RUN. [Phép thử kế tiếp](../../docs/AMC-ROADMAP.md#thu-san-pham-moi).

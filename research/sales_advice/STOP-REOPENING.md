# AMC-SALES-STOP-REOPENING-01

1. **Mã việc** AMC-SALES-STOP-REOPENING-01.
2. **Bối cảnh** Reviewer thấy cả bốn ca LX-85 extra_stop giữ số đúng nhưng phiếu giao Catalog xác nhận nhầm quyền từ GP ngày 6/8 sau khi KC đã dừng ngày 17/8.
3. **Mục tiêu** Sales biết lúc nào có thể báo số và Catalog biết cần lấy chứng từ nào, kể cả khi chỉ đọc một dòng giao việc.
4. **Căn cứ** Yêu cầu PO, review LX-85 và hợp đồng Sales hiện hành.
5. **Bản gốc** datnv41001/ac, research/amc-sales-signed-reading, 6e272bcb6116f4265e64acc12c906b76abda4223.
6. **Phạm vi** Đối chiếu ngày lệnh dừng trong biên bản ký với ngày hiệu lực của quyền mở lại và ngày hỏi.
7. **Ngoài phạm vi** Các finding biên tập khác, dữ liệu kín và workflow đã phát hành.
8. **Chức năng** Giữ số cho tới khi có văn bản hiện hành cho đúng vạch và phạm vi sau lệnh dừng. Tiếp tục trả dữ kiện độc lập có nguồn.
9. **Ràng buộc** Python 3.12.14 standard library, CLI và schema hiện có.
10. **Nghiệm thu** Lời khách, phiếu Catalog và điều kiện đọc riêng đều thể hiện thứ tự hiệu lực. Phải có cả phiếu đo hiện hành và quyền đúng phạm vi mới được phát số.
11. **Kiểm thử** Parent/candidate cùng input DEV, bốn cách hỏi LX-85, đổi ngày/vạch/đợt của quyền, lệnh dừng tiếp theo, xung đột phép đo, hồi quy Sales.
12. **Bảo mật** Chỉ dùng hồ sơ tổng hợp cục bộ trong tiến trình con có môi trường rút gọn và chặn socket, tiến trình con.
13. **Tài liệu** Cập nhật HANDOFF, lộ trình và hồ sơ DEV.
14. **Bằng chứng** stdout CLI, input, receipt, RED/GREEN, commit/tree, checksum gói.
15. **Dừng, quay lui và bàn giao** Dừng bàn giao nếu có lộ số sớm hoặc mất dữ kiện độc lập. Có thể quay lại bản cha trên nhánh nghiên cứu. Reviewer kiểm độc lập các lời khách và hai trường giao việc. RV-63 giữ kết quả gốc.

## Kết quả DEV

Biên bản ký trên LX-85 có bốn câu. Bản cha chỉ tiếp nhận biên bản ba câu. Bộ kiểm phép đo đọc được lệnh ngừng ở câu bổ sung, còn bộ kiểm quyền chỉ thấy TB ngày 2/8 và GP ngày 6/8. Hai bước này dẫn tới chỉ dẫn trái nhau trên cùng phiếu.

Candidate đưa lệnh dừng cả hai vạch trong biên bản đã xác minh vào danh sách lệnh có ngày hiệu lực. Bộ kiểm quyền so với lệnh muộn nhất. Ngày của lệnh trong biên bản lấy từ quyết định Catalog ký cho đúng sản phẩm, cấu hình và đợt. Bản chốt có thể chứng minh số đo, còn quyền sử dụng lại đến từ văn bản riêng. Ngày hiệu lực của văn bản phải sau lệnh và nằm trong thời gian áp dụng lúc khách hỏi. Cùng ngày với lệnh dừng chưa chứng minh mở lại sau lệnh.

| CLI DEV | Quan sát |
| --- | --- |
| 4 ca extra_stop | 2 HOLD khi chỉ hỏi dung tích, 2 PARTIAL khi hỏi thêm màu và khối lượng. Phiếu Catalog dẫn GP, KC, ngày và đúng vạch. |
| 98 ca LX-85 còn lại | stdout khớp byte với bản đã khóa. |
| 30 ca mới với biên bản QS và phép đo 614 mL | 4 ANSWER có quyền mở lại sau lệnh mới nhất và phép đo hiện hành. Trong 26 ca giữ dung tích, 13 câu ghép vẫn nhận đủ màu và khối lượng. |

Phép thử thay riêng ngày, đợt, vạch, cấu hình, hiệu lực, vị trí nguồn, lệnh dừng mới hơn và phép đo xung đột. 34 kiểm tra con thất bại trên parent ở hai test mới. 276 unittest Sales đạt trên candidate bằng Python 3.12.14. Môi trường standard library thiếu pytest nên chưa chạy suite toàn ứng dụng.

**Reviewer cần quyết định:** Sales có thể đọc riêng điều kiện để biết khi nào báo số, Catalog có thể đọc riêng phiếu để lấy đúng văn bản và có bị giao đo lại thừa không? Gói bằng chứng chứa stdin, stdout của parent và candidate, receipt và manifest theo từng tệp. Phạm vi đã kiểm là cấu trúc biên bản ký và lệnh dừng độc lập nêu trên. Mức dùng được ở doanh nghiệp và thời gian tiết kiệm chưa đo.

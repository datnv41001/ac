# AMC-SALES-NOTICE-SCOPE-01

1. **Task ID** · AMC-SALES-NOTICE-SCOPE-01.
2. **Bối cảnh** · Reviewer BC-64 ghi nhận 16 câu chưa giải thích lý do chờ và 8 phiếu thiếu việc cụ thể.
3. **Mục tiêu** · Sales nói đúng lý do giữ số. Catalog nhận được câu hỏi mà người có quyền tra hồ sơ có thể giải quyết.
4. **Căn cứ** · SALES-ADVICE/1, quyết định PO và báo cáo reviewer SHA-256 `4c67f010b9c8af8b7378ee50218241140a9a6b9d3cdce4d92ec3e6930a223cba`.
5. **Baseline** · datnv41001/ac, research/amc-sales-mark-explanation, `21c3f555a24e2de60e62b46942b195e331310be8`.
6. **Phạm vi** · Quy chiếu tài liệu, tên vạch chưa xác định và lệnh dùng chung hai vạch của số đo dung tích.
7. **Ngoài phạm vi** · Phát hành, sửa workflow, sửa hoặc chạy lại bằng chứng bộ kín.
8. **Yêu cầu** · Nêu hai phiên bản khi có căn cứ, chỉ rõ phiên bản bỏ trống, ghi đúng hai vạch cần so tên, phân biệt tham chiếu tài liệu với lệnh ngừng.
9. **Kỹ thuật** · CLI JSON và Python 3.12.14 standard library. Tên phiên bản nhiều từ cần ranh giới chứng minh được.
10. **Nghiệm thu DEV** · Trên BC-64, 16 lời khách và 8 phiếu được sửa có lý do từ nguồn. Các trường độc lập và số chưa đủ quyền phải được giữ đúng.
11. **Phép thử** · RED/GREEN, đổi chiều hỏi trên sản phẩm DEV mới, kiểm tên phiên bản nhiều từ, phiếu độc lập, lệnh ghép và dẫn chiếu chưa rõ. Đối chiếu byte các DEV công khai BC-64 và TR-46.
12. **Bảo mật** · Dữ liệu tổng hợp, môi trường con cục bộ giới hạn, kiểm digest, trạng thái nguồn và phạm vi.
13. **Tài liệu** · HANDOFF, lộ trình, hồ sơ này và ví dụ thực từ CLI.
14. **Bằng chứng** · Input, stdout, digest, đối chứng parent, log test, bundle và manifest.
15. **Dừng và bàn giao** · Dừng khi sai pin hoặc sai phạm vi. Parent là điểm rollback. Reviewer nhận bản khóa để chấm độc lập.

## BC-64 sau khi sửa

| Hồ sơ | Lời Sales | Phiếu Catalog |
|---|---|---|
| Thông báo về vạch hỏi dẫn D3, hồ sơ có D4 (4 ca) | Nêu cả hai phiên bản và việc phải xác nhận thông báo có áp dụng cho phiếu hiện có hay không. | Giữ phiếu đã được reviewer chấp nhận. |
| Thông báo thiếu phiên bản (4 ca) | Nêu vạch khách hỏi và việc thông báo chưa ghi phiên bản của Sổ chia độ. | Giữ phiếu đã được reviewer chấp nhận. |
| Thông báo ghi “vạch đệm” (4 ca) | Nêu tên chưa xác định và vạch khách đang hỏi. | Đối chiếu hai tên vạch, kiểm xem thông báo trên PN dẫn Sổ chia độ D3 có ảnh hưởng số đo trên MS D4. [Lời khách và phiếu thực tế](NOTICE-SCOPE-ALIAS.json) |
| Lệnh ngừng cả hai vạch (4 ca) | Báo rằng phiếu yêu cầu ngừng dùng cả hai số. | Ghi riêng tài liệu Sổ chia độ D3, xác minh hiệu lực của lệnh trên PN D4 và căn cứ được dùng để báo lại. [Lời khách và phiếu thực tế](NOTICE-SCOPE-BOTH.json) |

Đối chiếu trên cùng byte input với first return đã khóa của parent. Đúng 16 lời khách và 8 hành động Catalog thay đổi. Cả 32 quyết định và tập claim khớp parent. Trong tám phiếu sửa, vai trò và điều kiện chuyển tiếp khớp parent. 16 stdout BC-64 còn lại và toàn bộ 32 stdout TR-46 khớp nguyên byte.

## Kiểm thử trước khi gửi review

Trên bình lọc mẫu BL-52, mỗi bộ nguồn được thử theo hai chiều hỏi vạch hứng và hứng sâu, có hoặc không có câu hỏi thêm về khối lượng ống. 40 ca DEV qua CLI cho kết quả 8 ANSWER, 32 PARTIAL. Theo tiêu chí DEV, parent đạt 4/40 và candidate đạt 40/40. Ba đối chứng công khai trước đây có stdout giống nguyên byte. Đây là ghi nhận kỹ thuật trên dữ liệu tổng hợp. Việc Sales có thể gửi nguyên văn do reviewer chấm riêng.

Sổ định mức mang phiên bản “Đợt bàn giao 08”. Bản “Đợt bàn giao 07” không có trong hồ sơ; dạng đánh số được đối chiếu với tên có thật. Một nhóm khác dùng tên phiên bản mới “Mùa nước lên” đặt trong ngoặc kép. Tám ca mà hai dạng dẫn chiếu chỉ thuộc vạch kia đều trả số theo phiếu hiện hành. Tám ca đối xứng ở đúng vạch hỏi đều giữ số và nêu phiên bản phải đối chiếu. Bốn ca dẫn đúng bản hiện hành trong ngoặc kép cũng giữ số khi phiếu đó bị đình chỉ.

Tên mới không đặt trong ngoặc chỉ được nhận khi có đủ căn cứ về ranh giới của tên. Các đối chứng unit bao gồm họ tên bản nhiều từ có nhãn phiên bản, chỉ thị trong tên được trích dẫn, ngoặc mở chưa đóng, phần văn bản nối thêm chưa rõ và lệnh chung dù có thêm phiếu đo độc lập. Văn bản không tách được tham chiếu khỏi điều kiện tiếp theo vẫn chuyển Catalog. Chưa đo trên sản phẩm thực hoặc tính thời gian tiết kiệm.

Chạy bằng Python 3.12.14 với `-I -S -B -X utf8`. Trong gói bàn giao, `run_dev.py green-final` chạy 234 unittest Sales, gồm 9 test mới; `demo.py` lưu đối chứng BL-52; `recheck_public_dev.py` đối chiếu BC-64 và TR-46. Bộ pytest toàn ứng dụng chưa chạy vì interpreter DEV thiếu pytest. Có log RED và GREEN cho reviewer truy vết.

Reviewer kiểm riêng 16 lời sửa có giải thích đủ nguyên nhân, tám phiếu Catalog có nêu đúng việc phải xác minh, và tình huống nào còn giữ thừa số khi gặp tên phiên bản mới. Đối chiếu cả phạm vi ghi chú và khả năng bỏ sót chỉ thị ngừng cả hai vạch.

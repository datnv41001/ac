# Phục hồi dữ liệu · một trang cho người vận hành

**Hiện nay phục hồi để dùng thật đang bị khóa (BLOCKED).** Trang này là bản đề xuất để chủ dự án sửa và duyệt. Các bước chưa được diễn tập trên hạ tầng thật. Hiện chưa có lịch sao lưu cơ sở dữ liệu của sản phẩm, nên chưa nói được sẽ mất tối đa bao nhiêu việc. [Gói quyết định XD-10](../../AMC-DECISION-PACKAGES.md)

**Vì sao không mở lại ngay.** Bản sao chỉ biết những gì có lúc sao lưu. Giá đã rút, quyền dùng ảnh đã thu hồi và người đã từ chối nhận tin sau lúc đó sẽ trông như còn hiệu lực. Việc AI đang xếp hàng trong bản sao cũng tự chạy lại và có thể dùng ngân sách nếu bật bộ điều phối và worker.

## 1. Dừng và giữ kín

- [ ] Ghi giờ xảy ra sự cố và giờ của bản sao. Khoảng giữa hai giờ này là phần phải đối chiếu.
- [ ] Báo cho nhóm và các khách đang chờ trả lời: AMC tạm đóng, liên hệ tạm thời qua đường nào.
- [ ] Dừng API, bộ điều phối và mọi worker. Giữ chúng dừng tới mục 3.
- [ ] Phục hồi vào một cơ sở dữ liệu riêng. Chỉ người phục hồi nối vào. Không đưa địa chỉ cho dịch vụ nào.
- [ ] Giữ nguyên máy và dữ liệu cũ nếu còn. Đó là nguồn duy nhất có các thay đổi sau bản sao.

## 2. Đối chiếu phần sau bản sao

| Cái gì | Lấy từ đâu | Ai làm | Thiếu thì sao |
|---|---|---|---|
| Nguồn, giá và lời hứa đã rút hoặc đổi | Nguồn tri thức còn sống, độc lập với bản sao | Người phụ trách tri thức | Giữ khóa |
| Quyền dùng ảnh, nội dung, KOL đã thu hồi | Hợp đồng, thư của chủ quyền | Người phụ trách tri thức | Giữ khóa |
| Duyệt và trả lời của khách, duyệt nội bộ sau bản sao | Thư, chat, bản khách đang giữ | Người phụ trách khách đó | Coi như chưa duyệt. Hỏi lại khách, không đăng |
| Người đã từ chối nhận tin | Hộp thư, chat, biểu mẫu, ghi chép điện thoại | Một người được nêu tên trước | Không gửi tin nào |
| Thành viên và khách đã bị gỡ quyền | Trưởng bộ phận, danh sách nhân sự | Người phục hồi ghi, trưởng bộ phận kiểm | Giữ khóa |
| Chi phí AI, khoản thu, khoản hoàn | Chứng từ và cổng thanh toán | Người giữ sổ | Giữ nguyên khoản tạm giữ, không tự bù |

Nhập lại mọi lời từ chối nhận tin trước khi có bất kỳ tin nào ra ngoài. Nghị định 330/2026/NĐ-CP có mức phạt riêng cho việc không ngừng xử lý dữ liệu khi người ta đã rút đồng ý (Điều 45 khoản 1) và cho việc thực hiện yêu cầu rút chậm hạn (Điều 44 khoản 3). Nguồn: [toàn văn trên trang một công ty luật](https://yplawfirm.vn/van-ban/nghi-dinh-330-2026-nd-cp/), do đội nghiên cứu đọc ngày 02/01/2027. Cần luật sư xác nhận.

## 3. Mở lại theo ba bậc, mỗi bậc một chữ ký

| Bậc | Mở cái gì | Điều kiện |
|---|---|---|
| 1 | Đọc tài liệu cũ | Xong đối chiếu quyền và thành viên. Mọi phiên đăng nhập cũ đã hết hiệu lực |
| 2 | Soạn, duyệt, chạy việc AI | Xong đối chiếu giá, nguồn, chi phí và các lần duyệt. Lúc này mới bật bộ điều phối và worker |
| 3 | Gửi tin cho người liên hệ | Danh sách từ chối đã nhập lại và có người nói rõ là đủ |

- **Người ký:** trưởng bộ phận. Nhóm hai người thì là người chủ.
- **Người thay:** một người nêu tên trước bằng văn bản, biết khách hàng. Không chọn vào ngày sự cố.
- **Người phục hồi không tự ký.**
- **Không gặp được cả hai:** giữ khóa. Nhóm làm tay từ tài liệu đã gửi gần nhất.
- **Không ai nói được danh sách từ chối đã đủ:** không gửi tin. Bậc 1 và 2 vẫn có thể mở nếu đã đủ điều kiện của bậc đó.

Hiện sản phẩm chưa gửi tin thật, nên bậc 3 là một dòng trong danh sách này. Khi nối kênh gửi thật đầu tiên, phải có chốt chặn trong mã trước khi bật kênh.

Ghi lại: giờ sự cố, giờ bản sao, từng dòng đã đối chiếu, người ký, giờ mở từng bậc. [Điều kiện kỹ thuật đầy đủ](mailbox-b/RESTORE-AUTHORITY.md) · [Số đo thời hạn giữ](RETENTION.md)

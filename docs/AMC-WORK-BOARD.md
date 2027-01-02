# AMC · Bảng việc chung

Tệp do `scripts/work_board.py` sinh, không sửa tay. Mọi AI đọc bảng này trước khi chọn việc.

**2 xong · 0 chờ kiểm · 3 đang làm · 60 chưa làm · 0 bị chặn · 1 để sau**, trên 66 việc. Phần cần cho đợt dùng thử F6: 2/25.

**Nền đã có trước bảng này (tới MS218):** 60 trên 62 hạng mục AD đã đóng; AD-13 và AD-61 còn một phần. Chi tiết ở [mục 7 của sổ](AMC-AUTO-DEV-LEDGER.md). Bảng này nối tiếp phần đó, không thay.

## Đang làm

- **A1a** Duyệt được yêu cầu nhập tay · **Codex** · 02/01/2027 17:56 · Còn: Đã giao trên codex/F1, ba691378. Kiểm cả hai CSDL và Chromium. Đã tích hợp C14. Chờ ghép và kiểm chéo. · Tệp: `app/campaign_operations_crm.py`, `app/rfq_aftercare.py`, `app/rfq_quotes.py`, `app/static/campaign-role-desk.js`, `tests/browser_rfq_quotes.py`, `tests/test_rfq_coordination.py`, `tests/test_rfq_quotes.py`
- **D4** Một nơi nhận việc cho từng người · **Claude** · 02/01/2027 17:36 · Còn: – · Tệp: `app/my_work.py`, `app/static/my-work.js`, `app/main.py`, `app/static/index.html`, `app/static/app.js`, `tests/test_my_work.py`, `tests/browser_my_work.py`
- **A8** Mở và in căn cứ sản phẩm cho khách · **Claude** · 02/01/2027 17:36 · Còn: – · Tệp: `app/claim_sheets.py`, `app/static/claim-sheets.js`, `app/static/reviews.js`, `tests/test_claim_sheets.py`, `tests/browser_claim_sheets.py`

## Đã vào main, chờ bên khác kiểm

Chưa có.

## Bị chặn

Chưa có.

## Làm được tiếp ngay

- **E8a** Xem cấu thành thùng và phần lẻ · ai rảnh thì nhận
- **C8a** Nghiên cứu có đoạn nguồn kiểm tra được · ai rảnh thì nhận
- **E3** Xem thay đổi và duyệt từng phần · ai rảnh thì nhận

## Đã xong

- **F1** Dùng dữ liệu giả, từ điển và sổ kỳ thống nhất · Codex, Claude kiểm · `d31f35a487c8` · 16 lượt F1 đạt: 8 SQLite, 8 PostgreSQL. Claude chạy lại 02/01/2027. Đọc rà mã và tài liệu, chạy lại 8 ca SQLite và 8 ca PostgreSQL: đạt. Sổ 96, −24, 72 triệu khớp phiếu.
- **C14** Chọn đúng đồng nghiệp đang có quyền · Claude, Codex kiểm · `4ea37bad9bdf` · PostgreSQL: 12 ca tên và 49 ca giao việc, quyền đạt. Danh sách nhanh của GitHub: 720 đạt. Trình duyệt đạt ở 3 cỡ màn. Bộ mặc định: 29 ca đỏ do sửa tệp giữa lúc chạy, 1 ca do tài liệu cũ; chạy lại các tệp đó đạt. Kiểm chéo trên codex/F1 sau khi ghép 366ec0b7. tests/test_staff_directory.py đạt 12 trên SQLite và PostgreSQL, tests/browser_staff_names.py đạt 1 trên Chromium.

## Hai AI cùng làm một kho

1. **Claude điều phối, là bên duy nhất** giữ `RUN.lock`, ghi bảng này và sổ, ghép, đẩy lên main. **Codex xây** ở nhánh riêng rồi giao commit, không đẩy main.
2. **Mỗi AI một bản sao riêng** cạnh thư mục `main`: `work/claude` và `work/codex`. Không AI nào viết mã trong `main`; thư mục đó chỉ nhận bản đã ghép và luôn bằng GitHub.
3. **Kéo về trước:** `git fetch origin`, mở nhánh `codex/<mã>` hoặc `claude/<mã>` từ `origin/main` mới nhất. Nguồn `origin` của hai bản sao là thư mục `main`.
4. **Nhận việc:** chỉ làm việc đang ghi tên mình ở mục «Đang làm», trong các tệp ghi ở đó. Tệp mới hoàn toàn, tệp thử và tài liệu mà phiếu nêu tên thì được thêm luôn, ghi lại khi giao. Muốn sửa tệp đã có mà chưa ghi ở đó thì hỏi bên điều phối trước. Bảng là nơi đăng ký giữa các lượt; `team-reserve` dùng trong một lượt đang mở khóa.
5. **Làm và kiểm** trong bản sao của mình. Máy chủ PostgreSQL thử chỉ có một: mỗi bên dùng cơ sở dữ liệu tên riêng, không xóa của bên kia.
6. **Giao:** kéo main mới lần nữa, đặt nhánh của mình lên trên, chạy lại phép thử. Commit cuối của nhánh ghi dòng `SẴN SÀNG GHÉP <mã>`, lệnh đã chạy, kết quả thật, tệp đã đổi và phần còn lại. Chưa xong thì ghi `CHƯA XONG <mã>` và phần còn lại.
7. **Ghép:** Claude đọc nhánh, tự chạy lại phép thử, ruff và kiểm runtime, ghép vào main, đẩy, rồi ghi `merged`. Có xung đột thì đọc cả hai phía, không ghi đè phần của bên kia, không đẩy ép. Kiểm trên GitHub đỏ thì sửa trước khi giao việc mới.
8. **Kiểm chéo:** việc của Codex do Claude kiểm, việc của Claude do Codex kiểm bằng cách tự chạy lại phép thử. Có kết quả đó mới ghi `done`. Việc kế tiếp được giao ngay khi việc nó cần đã vào main.

## Luật dùng bảng

1. Đọc bảng, phiếu chi tiết và [sổ](AMC-AUTO-DEV-LEDGER.md) trên bản mới nhất của main. Phiếu chi tiết nằm ngoài kho: tệp `PHIEU-VIEC-AMC.md` cạnh thư mục `main`. Không đưa phiếu đó lên Git.
2. Dừng giữa chừng thì báo phần đã có và phần còn lại để ghi `note`. Bỏ việc thì `release`. Vướng thì `block` và ghi vướng gì.
3. «Chờ kiểm» là mã đã vào main. «Xong» là bên khác đã kiểm lại trong phòng thử, chưa phải nghiệm thu với người dùng thật.
4. Phiếu là điểm bắt đầu: kiểm lại tên tệp, dòng và phần đã có trên HEAD trước khi sửa. Giữ mọi luật ở [AGENTS.md](../AGENTS.md), sổ và [hướng dẫn giao diện](AMC-STYLE-GUIDE.md).
5. Kho đang công khai: không ghi tên công ty, tên người, tên sản phẩm khác, đường dẫn riêng, dữ liệu khách hay khóa vào bảng và commit.
6. Việc ở cột «Cần người quyết» vẫn làm khung được bằng dữ liệu giả. Không quyết thay chủ dự án, kế toán hay luật sư.
7. Việc có dấu ● làm trước. F6 chưa đạt thì sửa, không mở rộng.

## Toàn bộ việc, theo thứ tự làm

Cột «F6» có dấu ● là việc phải xong trước đợt dùng thử.

| Việc | Đợt | F6 | Giao | Cần trước | Trạng thái | Còn lại | Cần người quyết |
|---|---|---|---|---|---|---|---|
| **F1** Dùng dữ liệu giả, từ điển và sổ kỳ thống nhất | 1 | ● | Codex | – | Xong | – | – |
| **C14** Chọn đúng đồng nghiệp đang có quyền | 1 | ● | Claude | – | Xong | Codex chạy lại rồi mới ghi Xong. Ngoài danh sách tệp còn sửa support_ops, campaign-operations.js, quarter-strategy.js | – |
| **A1a** Duyệt được yêu cầu nhập tay | 1 | ● | Codex | F1 | Đang làm | Đã giao trên codex/F1, ba691378. Kiểm cả hai CSDL và Chromium. Đã tích hợp C14. Chờ ghép và kiểm chéo. | – |
| **D4** Một nơi nhận việc cho từng người | 1 | ● | Claude | F1 | Đang làm | – | Chỉ khi gửi nhắc ra ngoài |
| **A1b** Đóng đường ghi nhận không có báo giá | 1 | ● | Codex | A1a | Chưa làm | Đã giao trên codex/F1, ba691378. Chặn ghi thiếu báo giá, giữ biên nhận. PostgreSQL v10 bảo toàn 387 bản ghi. Chờ ghép cùng A1a. | – |
| **A2** In đúng bản giá đã duyệt | 1 | ● | Codex | A1a, A1b | Chưa làm | Đã giao trên codex/F1, 169aa890. Đạt 21 phép kiểm. Kiểm tra riêng quyền in và hết hạn. Chờ ghép sau A1b. | – |
| **B1** Phân biệt nơi nhận, kênh và mã giới thiệu | 1 | ● | Claude | F1, A1b, D4 | Chưa làm | – | – |
| **B4** Chặn sai mục đích trước khi mở liên hệ | 1 | ● | Codex | F1, B1, A2 | Chưa làm | Chờ B1 và kiểm chéo A2 để nối quyền liên hệ theo đúng nơi nhận yêu cầu. | Luật sư, trước khi dùng với khách thật |
| **C1** Lịch biên tập và thẻ theo từng bài | 1 | ● | Claude | C14, B1 | Chưa làm | Đội Claude đang dựng app/post_board.py và app/static/post-board.js, không đụng campaign-engine.js; ghép sau C14 | – |
| **A11** Ghi nhanh yêu cầu từ điện thoại, tin nhắn, cửa hàng | 2 | ● | Codex | A1b, B1, B4, C1 | Chưa làm | – | – |
| **C5** Chặn bài sai điều kiện trước khi đăng | 2 | ● | Claude | C1 | Chưa làm | – | – |
| **A5** Biết ai cần trả lời và khi nào | 2 | ● | Codex | A11, D4, B4 | Chưa làm | – | Số ngày coi là «nóng» |
| **C2** Đối chiếu lịch với bài thực tế | 2 | ● | Claude | C1, C5, B1 | Chưa làm | – | – |
| **B9** Xóa đúng phạm vi và giữ khả năng ngăn liên hệ lại | 2 | ● | Codex | B4 | Chưa làm | – | Thời hạn giữ dữ liệu, khi dùng thật |
| **A8** Mở và in căn cứ sản phẩm cho khách | 2 | ● | Claude | F1 | Đang làm | – | – |
| **A3a** Một báo giá nhiều dòng có căn cứ riêng | 3 | ● | Codex | A1b, A2 | Chưa làm | Đã giao trên codex/F1, 4dadb18b. Ba dòng qua SQLite, PostgreSQL và Chromium. Đã kiểm tách tổ chức và thu hồi nguồn. Chờ ghép sau A2. | – |
| **E8b** Giao lại việc tồn của tuần trước | 3 | ● | Claude | C14, D4 | Chưa làm | Đội Claude đang dựng app/static/weekly-handover.js ở bản sao riêng; ghép sau C14 và D4 | – |
| **A3c** Thống nhất cách tính và làm tròn thuế | 3 | ● | Codex | A3a | Chưa làm | Đang làm trên codex/F1, ea149306. Đạt 13 phép kiểm tính thử. Còn phân quyền, lưu phiên bản, duyệt, tích hợp bảng giá và in. Cần bộ số đối chiếu từ kế toán. | Kế toán: thuế suất, cách làm tròn |
| **B8** Nhận tệp đơn, phát hiện trùng, giữ dòng chưa khớp | 3 | ● | Claude | B1, F1 | Chưa làm | – | Tên phần mềm bán hàng, một tệp mẫu |
| **A3d** Phí giao hàng và hạn giữ giá minh bạch | 3 | ● | Codex | A3c | Chưa làm | – | Phí chở, số ngày giữ giá |
| **B7** Biết tiền về từ đâu và khoản nào chưa xác định | 4 | ● | Codex | B8, A11, C2, A3d | Chưa làm | – | – |
| **F3** Biết Sales dùng bản nào và vì sao mất đơn | 4 | ● | Codex | A8, A5, B7, C1 | Chưa làm | – | – |
| **F4** Sếp mở bất thường, xem chứng cứ, giao việc | 4 | ● | Claude | B7, D4, E8b, A5 | Chưa làm | – | – |
| **F5** Chạy trọn vòng từ bài tới hoàn tiền và giao việc | 4 | ● | Codex | F4, A1b, A3d, C2, B4, B9 | Chưa làm | – | – |
| **C11** Báo cáo cho khách và nội bộ theo quyền | 4 | ● | Claude | C2, B7, F4 | Chưa làm | – | – |
| **F6** Đo kết quả người dùng trên cùng 20 tình huống | 4 |  | Claude | F5, F3, C11 | Chưa làm | Ghi thời gian báo giá theo cách cũ từ bây giờ | Bốn người thử, 20 tình huống hoàn toàn giả. Không dùng thông tin khách thật. |
| **E5** Tra nhật ký theo người, đối tượng và thời gian | 5 |  | – | C14, B4 | Chưa làm | – | – |
| **E6** Người mới tự làm được việc đầu tiên | 5 |  | – | D4, A11 | Chưa làm | – | Một người mới thử thật |
| **E4** Làm việc tại hiện trường trên điện thoại | 5 |  | – | D4, A5 | Chưa làm | – | Địa chỉ HTTPS khi dùng máy thật |
| **E8a** Xem cấu thành thùng và phần lẻ | 5 |  | – | F1 | Chưa làm | – | – |
| **A3b** Quy đổi nhu cầu sang lượng thực giao | 5 |  | – | A3a, E8a | Chưa làm | – | Hao hụt mặc định |
| **C13** Nhập kế hoạch có xem trước và hoàn nguyên | 5 |  | – | C1 | Chưa làm | – | – |
| **D5** Nhắc đăng tay và ghi đường dẫn thực tế | 5 |  | – | C2, D4 | Chưa làm | – | – |
| **C6** Xử lý hội thoại và bàn giao cho người | 5 |  | – | C14, B4 | Chưa làm | – | – |
| **C10a** Diễn tập chuỗi chăm sóc đúng quyền | 5 |  | – | B4, D4 | Chưa làm | – | – |
| **C8a** Nghiên cứu có đoạn nguồn kiểm tra được | 5 |  | – | F1 | Chưa làm | – | – |
| **C4a** Đo chất lượng bản nháp trước khi đổi mô hình | 5 |  | – | C1, C5 | Chưa làm | – | Hai người chấm độc lập trước khi kết luận |
| **A10** Phân biệt doanh nghiệp, chi nhánh, công trình và người mua | 6 |  | – | B9 | Chưa làm | – | Ai được thấy hồ sơ |
| **B5** Nhập danh sách có nguồn và quyền sử dụng | 6 |  | – | A10, B9, B4 | Chưa làm | – | – |
| **F2** Đưa khách từ biểu mẫu quảng cáo về đúng người | 6 |  | – | B5, B1, A5 | Chưa làm | – | Một tệp mẫu đã xóa tên |
| **B3** Xếp ưu tiên với lý do và mức đủ dữ liệu | 6 |  | – | A5, B4 | Chưa làm | – | Chỉ phần AI |
| **A4** Giá đại lý và ngưỡng chiết khấu | 6 |  | – | A10, A3d | Chưa làm | – | Số cấp đại lý, trần chiết khấu |
| **A7** Cảnh báo nợ cần đối chiếu | 6 |  | – | A10, B8 | Chưa làm | – | Bạn và kế toán: ai xem, định nghĩa quá hạn |
| **A9** Biên đóng góp của đơn khi có đủ chi phí | 6 |  | – | A3d, B7 | Chưa làm | – | Kế toán: cách tính giá vốn |
| **A6** Theo cơ hội dài ngày theo công trình | 6 |  | – | A10, A5 | Chưa làm | – | Các bước của một công trình |
| **E3** Xem thay đổi và duyệt từng phần | 7 |  | – | F1 | Chưa làm | – | – |
| **E2** Khôi phục tài khoản và kiểm soát dữ liệu cá nhân | 7 |  | – | B9, E5 | Chưa làm | – | Nhà cung cấp email, luật sư |
| **E9** Phục hồi thử và kiểm lại quyền sau sự cố | 7 |  | – | B9 | Chưa làm | – | XD-10: người ký, số ngày giữ |
| **D6** Quản lý quyền đọc, ghi và ngắt kết nối | 7 |  | – | E5 | Chưa làm | – | Nơi giữ khóa |
| **B6** Khảo sát kênh từ dữ liệu được phép | 7 |  | – | C8a | Chưa làm | – | – |
| **C7a** Kiểm trang sản phẩm và số yêu cầu có nguồn | 7 |  | – | B7 | Chưa làm | – | – |
| **C7b** Biên tập bài có nguồn và lời mời hành động | 7 |  | – | C7a, C8a, C1 | Chưa làm | – | – |
| **C3a** Kho ảnh có quyền sử dụng theo nhãn | 7 |  | – | E3 | Chưa làm | – | Gói vá XD-06; ảnh thật |
| **C3b** Dùng đúng ảnh thật và phiên bản của sản phẩm | 7 |  | – | C3a, C5 | Chưa làm | – | Ảnh thật |
| **C9** Biên bản họp trở thành việc đã xác nhận | 7 |  | – | C14, C1, D4 | Chưa làm | – | – |
| **F7** Giữ nội dung có liên quan đến khiếu nại | 7 |  | – | C5, C6, D4 | Chưa làm | – | – |
| **E7** Trợ lý bên ngoài chỉ đọc phần được cho phép | 7 |  | – | D6, E3 | Chưa làm | – | Dữ liệu nào được ra khỏi máy |
| **E1** Quyết định mở từng phạm vi sử dụng | 8 |  | – | E2, E9, F6 | Chưa làm | – | Nơi đặt máy, luật sư, các gói XD |
| **D3** Đồng bộ chỉ đọc một nguồn trước | 8 |  | – | D6, B7 | Chưa làm | – | Quyền đọc Google, Meta |
| **B2** Form và QR công khai có thể thu hồi | 8 |  | – | B1, B4, B9, A11, D6 | Chưa làm | – | Tên miền, máy chủ, câu đồng ý |
| **D1** Đăng bài đã duyệt có biên nhận | 8 |  | – | D6, C2, C5 | Chưa làm | – | Quyền nền tảng, ứng dụng Meta |
| **D2** Đưa hội thoại về đúng nhãn và đúng người | 8 |  | – | D6, B9, C6, B4 | Chưa làm | – | Quyền nền tảng, máy chủ công khai |
| **C10b** Gửi có đồng ý, hạn mức và dừng được | 8 |  | – | C10a, D6, B4, B9 | Chưa làm | – | Nhà cung cấp, tiền, dữ liệu thật |
| **C4b** Đánh giá mô hình viết bằng cùng bộ đề | 8 |  | – | C4a, E3 | Chưa làm | – | XD-02: mô hình AI mạnh hơn |
| **C8b** AI đề xuất ý có thể truy nguyên | 8 |  | – | C8a, E3 | Chưa làm | – | XD-02 |
| **C12** Hoãn công cụ livestream riêng | – |  | – | C1 | Để sau | Chỉ xem lại khi phòng livestream đều hằng tuần | – |

## Để sau, và khi nào mở lại

| Việc | Mở khi |
|---|---|
| Hợp đồng, công nợ dịch vụ và gói cước | Nhận tổ chức ngoài đầu tiên |
| Dự báo ba kịch bản | Đủ sáu tháng số thật |
| Người ảnh hưởng, hoa hồng đối tác | Có đối tác thật và B7 chạy ổn |
| Xuất bảng hàng lên sàn | Phòng mở bán trên sàn |
| Video và công cụ livestream | Phòng livestream đều hằng tuần |
| Đồng bộ CRM, API đối tác | Có CRM cụ thể và người dùng cần |
| Đóng gói bàn giao cho tổ chức ngoài | Trước khi đưa cho tổ chức ngoài đầu tiên |

## Nhật ký, mới nhất trước

- 02/01/2027 17:56 · B4 · Codex · Chưa làm → Chưa làm · Chờ B1 và kiểm chéo A2 để nối quyền liên hệ theo đúng nơi nhận yêu cầu.
- 02/01/2027 17:56 · A3c · Codex · Chưa làm → Chưa làm · Đang làm trên codex/F1, ea149306. Đạt 13 phép kiểm tính thử. Còn phân quyền, lưu phiên bản, duyệt, tích hợp bảng giá và in. Cần bộ số đối chiếu từ kế toán.
- 02/01/2027 17:56 · A3a · Codex · Chưa làm → Chưa làm · Đã giao trên codex/F1, 4dadb18b. Ba dòng qua SQLite, PostgreSQL và Chromium. Đã kiểm tách tổ chức và thu hồi nguồn. Chờ ghép sau A2.
- 02/01/2027 17:56 · A2 · Codex · Chưa làm → Chưa làm · Đã giao trên codex/F1, 169aa890. Đạt 21 phép kiểm. Kiểm tra riêng quyền in và hết hạn. Chờ ghép sau A1b.
- 02/01/2027 17:56 · A1b · Codex · Chưa làm → Chưa làm · Đã giao trên codex/F1, ba691378. Chặn ghi thiếu báo giá, giữ biên nhận. PostgreSQL v10 bảo toàn 387 bản ghi. Chờ ghép cùng A1a.
- 02/01/2027 17:56 · A1a · Codex · Đang làm → Đang làm · Đã giao trên codex/F1, ba691378. Kiểm cả hai CSDL và Chromium. Đã tích hợp C14. Chờ ghép và kiểm chéo.
- 02/01/2027 17:56 · C14 · Codex · Chờ kiểm → Xong · Kiểm chéo trên codex/F1 sau khi ghép 366ec0b7. tests/test_staff_directory.py đạt 12 trên SQLite và PostgreSQL, tests/browser_staff_names.py đạt 1 trên Chromium.
- 02/01/2027 17:52 · A1a · Codex · Chưa làm → Đang làm · –
- 02/01/2027 17:52 · C14 · Claude · Đang làm → Chờ kiểm · PostgreSQL: 12 ca tên và 49 ca giao việc, quyền đạt. Danh sách nhanh của GitHub: 720 đạt. Trình duyệt đạt ở 3 cỡ màn. Bộ mặc định: 29 ca đỏ do sửa tệp giữa lúc chạy, 1 ca do tài liệu cũ; chạy lại các tệp đó đạt.
- 02/01/2027 17:36 · C1 · điều phối · Chưa làm → Chưa làm · Đội Claude đang dựng app/post_board.py và app/static/post-board.js, không đụng campaign-engine.js; ghép sau C14
- 02/01/2027 17:36 · E8b · điều phối · Chưa làm → Chưa làm · Đội Claude đang dựng app/static/weekly-handover.js ở bản sao riêng; ghép sau C14 và D4
- 02/01/2027 17:36 · A8 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 17:36 · D4 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 17:36 · F1 · Claude · Chờ kiểm → Xong · Đọc rà mã và tài liệu, chạy lại 8 ca SQLite và 8 ca PostgreSQL: đạt. Sổ 96, −24, 72 triệu khớp phiếu.
- 02/01/2027 17:36 · F1 · Codex · Đang làm → Chờ kiểm · 16 lượt F1 đạt: 8 SQLite, 8 PostgreSQL. Claude chạy lại 02/01/2027.
- 02/01/2027 16:51 · C14 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 16:50 · F1 · Claude · Đang làm → Đang làm · Xác nhận ba tệp của F1, không sửa mã ứng dụng. Bổ sung tệp thử và tài liệu vào phạm vi của các việc khác.
- 02/01/2027 16:43 · F1 · Codex · Đang làm → Đang làm · Nhánh codex/F1 trong work/codex, mở từ origin/main mới nhất. Đã có bản nháp bộ số mẫu ngoài kho; cần đưa vào kho và nối với phép thử. Không cần kho lab.
- 02/01/2027 16:43 · F1 · Codex · Chưa làm → Đang làm · Đã có bản nháp bộ số mẫu ngoài kho; cần đưa vào kho và nối với phép thử

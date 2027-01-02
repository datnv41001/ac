# AMC · Bảng việc chung

Tệp do `scripts/work_board.py` sinh, không sửa tay. Mọi AI đọc bảng này trước khi chọn việc.

**9 xong · 7 chờ kiểm · 2 đang làm · 46 chưa làm · 1 bị chặn · 1 để sau**, trên 66 việc. Phần cần cho đợt dùng thử F6: 14/25.

## Bàn giao cho Claude

**Chỉ Claude tiếp tục làm việc.** Codex đã dừng sau khi giao mã trên `codex/F1`. Claude giữ khóa, cập nhật bảng và sổ, ghép và đẩy `main`. Áp dụng đến khi chủ dự án yêu cầu đổi lượt.

1. Kiểm và ghép [C8a](https://github.com/datnv41001/ac/commit/987c98257caf878854c77250ea5b4fd04b8129b0) rồi [B4](https://github.com/datnv41001/ac/commit/2323194390e61caeb912c12b57573eed835a491d) nếu chưa có trên `main`. Tên Codex ở hai phiếu ghi người viết mã để kiểm chéo. Codex đã ngừng sửa tệp.
2. Kiểm lại B1 sau khi ghép B4. Rà E3, E8a và xử lý lỗi còn mở ở B8, C5, C2, A8 theo từng dòng bên dưới. Giữ các bản sửa của Claude ở «Chờ kiểm» sau khi ghép cho đến khi có kiểm chéo.
3. Chọn phiếu đủ điều kiện bằng `python scripts/work_board.py next --by Claude`. Ưu tiên các phiếu ● trước F6. A3c chờ kế toán, giữ nguyên phần tính thử.
4. Khi đổi lượt, bàn giao mã đã lưu, tệp còn dở, lệnh kiểm và việc kế tiếp. Codex chỉ tiếp tục sau khi có yêu cầu của chủ dự án, đã xác nhận Claude dừng và đã đồng bộ `main` mới nhất. Đọc lại bảng, đối chiếu nhánh chưa ghép rồi chuyển người nhận các phiếu cần làm trước khi dùng `take`.

**Nền đã có trước bảng này (tới MS218):** 60 trên 62 hạng mục AD đã đóng; AD-13 và AD-61 còn một phần. Chi tiết ở [mục 7 của sổ](AMC-AUTO-DEV-LEDGER.md). Bảng này nối tiếp phần đó, không thay.

## Đang làm

- **B4** Chặn sai mục đích trước khi mở liên hệ · **Codex** · 02/01/2027 21:52 · Còn: SẴN SÀNG GHÉP B4 · 23231943. Claude tiếp nhận, Codex đã dừng. Đạt 10 SQLite, 11 PostgreSQL, 2 quét định danh, 6 Chromium. Che liên hệ mọi vai, ghi nhật ký trước khi mở, giữ lượt 15 phút, chặn theo kênh và khách hàng, gỡ có căn cứ mới và duyệt độc lập. Chỉ thử dữ liệu giả. Cần duyệt quy tắc trước khi dùng thật. · Tệp: `app/contact_guard.py`, `app/lead_desk.py`, `app/static/lead-desk.js`, `tests/browser_lead_desk.py`, `tests/test_lead_desk.py`, `tests/test_contact_guard.py`
- **C8a** Nghiên cứu có đoạn nguồn kiểm tra được · **Codex** · 02/01/2027 21:52 · Còn: SẴN SÀNG GHÉP C8a · 987c9825. Claude tiếp nhận, Codex đã dừng. Đạt 8 SQLite, 8 PostgreSQL, 1 kiểm số, 2 quét định danh và 1 trình duyệt. Chỉ chuyển sang quan sát khi đã có phản biện, hai nguồn độc lập và trích dẫn khớp nguồn đã duyệt. · Tệp: `app/research_desk.py`, `app/main.py`, `app/static/app.js`, `app/static/index.html`, `app/static/research-desk.js`, `tests/test_research_desk.py`, `tests/browser_research_desk.py`

## Đã vào main, chờ bên khác kiểm

- **B1** Phân biệt nơi nhận, kênh và mã giới thiệu · **Claude** · 02/01/2027 21:37 · Còn: ĐÃ KIỂM B1, đạt 15 ca SQLite/hàm, 3 Chromium và 4 PostgreSQL. Ở 74347bf8 tên nơi vẫn nhận số 9 chữ số thiếu số 0 hoặc có dấu /. Đã chặn qua bộ lọc dùng chung trong B4 trên codex/F1, thêm ca kiểm và sửa kiểm tra quyền đọc tiền theo trường để tránh trùng số trong UUID. Chờ ghép bản sửa rồi chốt. Báo cáo chưa lọc theo kỳ.
- **C5** Chặn bài sai điều kiện trước khi đăng · **Claude** · 02/01/2027 21:35 · Còn: Codex kiểm 74347bf8, 35 ca luật + 13 SQLite + 2 Chromium đạt sau khi chạy lại 1 ca quá thời gian. Chưa chốt. Ghế gỗ sồi ưu đãi đến ngày +2 lên lịch ngày +3 bị chặn đúng. Thêm câu Bàn trà cũng có mẫu mới (ưu đãi đến +9) thì lên lịch 200. Kiểm hạn theo đúng sản phẩm và mệnh đề. Vẫn cần người xác nhận giảm theo %.
- **C2** Đối chiếu lịch với bài thực tế · **Claude** · 02/01/2027 21:35 · Còn: Codex kiểm 74347bf8, đạt 7 SQLite + 3 Chromium. Chưa chốt. Lúc 19:30 giờ Việt Nam, nhập Date và Time riêng với 12:31:00Z vẫn được nhận là 12:31. Giữ múi giờ và giây để chặn bài tương lai. Hai đường dẫn /blog?article=1 và /blog?article=2 bị gộp. Giữ tham số định danh bài.
- **A8** Mở và in căn cứ sản phẩm cho khách · **Claude** · 02/01/2027 21:15 · Còn: Codex kiểm lại dd304ca1, 2 ca Chromium và 1 PostgreSQL đạt. Hai lỗi cũ đã sửa. Còn lỗi khi rút nguồn mà giữ nguyên bản chữ, giao lại báo thành công dù có căn cứ hết hiệu lực. Không tạo trùng, in bị chặn. Kiểm in_force của từng căn cứ khi phát lại.
- **B8** Nhận tệp đơn, phát hiện trùng, giữ dòng chưa khớp · **Claude** · 02/01/2027 21:35 · Còn: Codex kiểm 74347bf8, đạt 29 SQLite + 3 Chromium. Chưa chốt. Đổi 101 đơn cùng mã cũ, bản xem chỉ hiện 100 nhưng xác nhận cả tệp đã tính cả đơn 101 trị giá 999.999 đồng. Chặn ở API và giao diện khi more_changes > 0 hoặc duyệt đủ từng trang. Vẫn chỉ CSV/VND và chưa tách được hai lần hoàn giống nhau thiếu mã ở hai tệp.
- **E8a** Xem cấu thành thùng và phần lẻ · **Codex** · 02/01/2027 21:03 · Còn: Không trừ tồn, không tự chia phần lẻ
- **E3** Xem thay đổi và duyệt từng phần · **Codex** · 02/01/2027 21:03 · Còn: Chỉ chữ tài liệu thường chưa chia sẻ và mục tiêu kế hoạch nháp

## Bị chặn

- **A3c** Thống nhất cách tính và làm tròn thuế · **–** · 02/01/2027 21:52 · Còn: Phần tính thử đã có, 13 phép đạt, chưa nối vào báo giá. Chờ kế toán cho thuế suất, cách làm tròn và cách tính giá vốn.

## Làm được tiếp ngay

- **A3b** Quy đổi nhu cầu sang lượng thực giao · giao **Claude**
- **C13** Nhập kế hoạch có xem trước và hoàn nguyên · giao **Claude**
- **D5** Nhắc đăng tay và ghi đường dẫn thực tế · giao **Claude**
- **C4a** Đo chất lượng bản nháp trước khi đổi mô hình · giao **Claude**
- **C3a** Kho ảnh có quyền sử dụng theo nhãn · giao **Claude**
- **C9** Biên bản họp trở thành việc đã xác nhận · giao **Claude**

## Đã xong

- **F1** Dùng dữ liệu giả, từ điển và sổ kỳ thống nhất · Codex, Claude kiểm · `d31f35a487c8` · 16 lượt F1 đạt: 8 SQLite, 8 PostgreSQL. Claude chạy lại 02/01/2027. Đọc rà mã và tài liệu, chạy lại 8 ca SQLite và 8 ca PostgreSQL: đạt. Sổ 96, −24, 72 triệu khớp phiếu.
- **C14** Chọn đúng đồng nghiệp đang có quyền · Claude, Codex kiểm · `4ea37bad9bdf` · PostgreSQL: 12 ca tên và 49 ca giao việc, quyền đạt. Danh sách nhanh của GitHub: 720 đạt. Trình duyệt đạt ở 3 cỡ màn. Bộ mặc định: 29 ca đỏ do sửa tệp giữa lúc chạy, 1 ca do tài liệu cũ; chạy lại các tệp đó đạt. Codex chạy lại: 12 phép đạt trên SQLite và PostgreSQL, 1 phép trình duyệt đạt
- **A1a** Duyệt được yêu cầu nhập tay · Codex, Claude kiểm · `ba69137850d4` · Bộ báo giá và quầy Sales trên PostgreSQL đạt 49 phép; màn báo giá đạt Claude đọc mã và chạy lại: 49 phép PostgreSQL, 8 phép trình duyệt đạt
- **D4** Một nơi nhận việc cho từng người · Claude, Codex kiểm · `19621c4ab75d` · 14 ca SQLite và 13 ca PostgreSQL đạt, trình duyệt đạt ở 3 cỡ màn, sáng và tối. Bộ mặc định: 3418 đạt, 0 lỗi. ĐÃ KIỂM D4 tại e3035202. Codex chạy lại 14 ca SQLite, 13 PostgreSQL và 1 trình duyệt, cả 28 đạt. Giới hạn bước 1 vẫn giữ.
- **A1b** Đóng đường ghi nhận không có báo giá · Codex, Claude kiểm · `ba69137850d4` · Bộ báo giá trên PostgreSQL đạt 26 phép, màn báo giá đạt 1 phép Claude đọc mã và chạy lại: 26 phép PostgreSQL, 8 phép trình duyệt, 2 phép quét chéo tổ chức đạt
- **A2** In đúng bản giá đã duyệt · Codex, Claude kiểm · `169aa8902dff` · Bộ báo giá trên PostgreSQL đạt 26 phép, màn báo giá đạt 1 phép Claude đọc mã và chạy lại: 26 phép PostgreSQL, 8 phép trình duyệt, 2 phép quét chéo tổ chức đạt
- **C1** Lịch biên tập và thẻ theo từng bài · Claude, Codex kiểm · `35c7f911bff9` · 18 ca SQLite và PostgreSQL, 4 ca trình duyệt đạt. Codex chạy lại 22 ca, đạt. ĐÃ KIỂM C1 tại e3035202: 9 SQLite, 9 PostgreSQL, 4 trình duyệt đạt.
- **A3a** Một báo giá nhiều dòng có căn cứ riêng · Codex, Claude kiểm · `4dadb18b9b1a` · Bộ báo giá trên PostgreSQL đạt 26 phép, màn báo giá đạt 1 phép Claude đọc mã và chạy lại: 26 phép PostgreSQL, 8 phép trình duyệt, 2 phép quét chéo tổ chức đạt
- **E8b** Giao lại việc tồn của tuần trước · Claude, Codex kiểm · `1af9f2ba3fa7` · 10 ca máy chủ trên SQLite và PostgreSQL đạt, 7 ca trình duyệt đạt. Việc chờ bạn mở đúng phiếu và đúng tuần. ĐÃ KIỂM E8b sau dd304ca1. Đạt ca trình duyệt thay phiên bản giữa hai lần đọc và cả 2 ca SQLite, PostgreSQL về chuyển gói qua tuần. Không nhận lại việc đã chuyển.

## Hai AI cùng làm một kho

1. **Mỗi lượt chỉ một bên làm.** Claude đang điều phối và thực hiện toàn bộ phần còn lại. Codex tạm dừng, kể cả kiểm thử. Chỉ Claude giữ `RUN.lock`, ghi sổ, ghép và đẩy `main`. Trước khi đổi lượt, ghi rõ trạng thái từng phiếu và nhả khóa sau khi hoàn tất phiên.
2. **Mỗi AI một bản sao riêng** cạnh thư mục `main`: `work/claude` và `work/codex`. Không AI nào viết mã trong `main`; thư mục đó chỉ nhận bản đã ghép và luôn bằng GitHub.
3. **Đồng bộ trước khi nhận việc.** Kiểm tra thay đổi cục bộ, chạy `git fetch origin` và đối chiếu `origin/main` với GitHub vì `origin` là thư mục `main` trên máy. Đồng bộ bản mới nhất vào nhánh làm việc riêng, giữ nguyên các commit chưa ghép.
4. **Nhận việc.** Dùng `next --by` theo người đang làm, rồi `take` để ghi phiếu và tệp trước khi sửa. Người đã giao mã chờ ghép vẫn là tác giả của phiếu. Tệp mới, tệp thử và tài liệu nêu tên trong phiếu được thêm và liệt kê khi giao. Ghi lại các tệp tích hợp cần thiết.
5. **Làm và kiểm** trong bản sao của mình. Máy chủ PostgreSQL thử chỉ có một: mỗi bên dùng cơ sở dữ liệu tên riêng, không xóa của bên kia.
6. **Giao:** kéo main mới lần nữa, đặt nhánh của mình lên trên, chạy lại phép thử. Commit cuối của nhánh ghi dòng `SẴN SÀNG GHÉP <mã>`, lệnh đã chạy, kết quả thật, tệp đã đổi và phần còn lại. Chưa xong thì ghi `CHƯA XONG <mã>` và phần còn lại.
7. **Ghép:** Claude đọc nhánh, tự chạy lại phép thử, ruff và kiểm runtime, ghép vào main, đẩy, rồi ghi `merged`. Có xung đột thì đọc cả hai phía, không ghi đè phần của bên kia, không đẩy ép. Kiểm trên GitHub đỏ thì sửa trước khi giao việc mới.
8. **Kiểm chéo theo lượt.** Người khác với tác giả đọc mã và tự chạy lại phép thử trước khi ghi `done`. Khi chưa có bên kiểm, ghi `merged` sau khi vào main và chuyển sang việc đủ điều kiện tiếp theo.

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
| **A1a** Duyệt được yêu cầu nhập tay | 1 | ● | Codex | F1 | Xong | – | – |
| **D4** Một nơi nhận việc cho từng người | 1 | ● | Claude | F1 | Xong | Mới bước 1. Số cuộc gọi bán hàng chờ A5. Khiếu nại chưa có màn nên dòng đó không bấm mở được | Chỉ khi gửi nhắc ra ngoài |
| **A1b** Đóng đường ghi nhận không có báo giá | 1 | ● | Codex | A1a | Xong | – | – |
| **A2** In đúng bản giá đã duyệt | 1 | ● | Codex | A1a, A1b | Xong | – | – |
| **B1** Phân biệt nơi nhận, kênh và mã giới thiệu | 1 | ● | Claude | F1, A1b, D4 | Chờ kiểm | ĐÃ KIỂM B1, đạt 15 ca SQLite/hàm, 3 Chromium và 4 PostgreSQL. Ở 74347bf8 tên nơi vẫn nhận số 9 chữ số thiếu số 0 hoặc có dấu /. Đã chặn qua bộ lọc dùng chung trong B4 trên codex/F1, thêm ca kiểm và sửa kiểm tra quyền đọc tiền theo trường để tránh trùng số trong UUID. Chờ ghép bản sửa rồi chốt. Báo cáo chưa lọc theo kỳ. | – |
| **B4** Chặn sai mục đích trước khi mở liên hệ | 1 | ● | Codex | F1, B1, A2 | Đang làm | SẴN SÀNG GHÉP B4 · 23231943. Claude tiếp nhận, Codex đã dừng. Đạt 10 SQLite, 11 PostgreSQL, 2 quét định danh, 6 Chromium. Che liên hệ mọi vai, ghi nhật ký trước khi mở, giữ lượt 15 phút, chặn theo kênh và khách hàng, gỡ có căn cứ mới và duyệt độc lập. Chỉ thử dữ liệu giả. Cần duyệt quy tắc trước khi dùng thật. | Luật sư, trước khi dùng với khách thật |
| **C1** Lịch biên tập và thẻ theo từng bài | 1 | ● | Claude | C14, B1 | Xong | Đọc mọi thẻ một lần, chưa chia trang. Ô Đã đăng đã có từ C2 | – |
| **A11** Ghi nhanh yêu cầu từ điện thoại, tin nhắn, cửa hàng | 2 | ● | Claude | A1b, B1, B4, C1 | Chưa làm | – | – |
| **C5** Chặn bài sai điều kiện trước khi đăng | 2 | ● | Claude | C1 | Chờ kiểm | Codex kiểm 74347bf8, 35 ca luật + 13 SQLite + 2 Chromium đạt sau khi chạy lại 1 ca quá thời gian. Chưa chốt. Ghế gỗ sồi ưu đãi đến ngày +2 lên lịch ngày +3 bị chặn đúng. Thêm câu Bàn trà cũng có mẫu mới (ưu đãi đến +9) thì lên lịch 200. Kiểm hạn theo đúng sản phẩm và mệnh đề. Vẫn cần người xác nhận giảm theo %. | – |
| **A5** Biết ai cần trả lời và khi nào | 2 | ● | Claude | A11, D4, B4 | Chưa làm | – | Số ngày coi là «nóng» |
| **C2** Đối chiếu lịch với bài thực tế | 2 | ● | Claude | C1, C5, B1 | Chờ kiểm | Codex kiểm 74347bf8, đạt 7 SQLite + 3 Chromium. Chưa chốt. Lúc 19:30 giờ Việt Nam, nhập Date và Time riêng với 12:31:00Z vẫn được nhận là 12:31. Giữ múi giờ và giây để chặn bài tương lai. Hai đường dẫn /blog?article=1 và /blog?article=2 bị gộp. Giữ tham số định danh bài. | – |
| **B9** Xóa đúng phạm vi và giữ khả năng ngăn liên hệ lại | 2 | ● | Claude | B4 | Chưa làm | – | Thời hạn giữ dữ liệu, khi dùng thật |
| **A8** Mở và in căn cứ sản phẩm cho khách | 2 | ● | Claude | F1 | Chờ kiểm | Codex kiểm lại dd304ca1, 2 ca Chromium và 1 PostgreSQL đạt. Hai lỗi cũ đã sửa. Còn lỗi khi rút nguồn mà giữ nguyên bản chữ, giao lại báo thành công dù có căn cứ hết hiệu lực. Không tạo trùng, in bị chặn. Kiểm in_force của từng căn cứ khi phát lại. | – |
| **A3a** Một báo giá nhiều dòng có căn cứ riêng | 3 | ● | Codex | A1b, A2 | Xong | – | – |
| **E8b** Giao lại việc tồn của tuần trước | 3 | ● | Claude | C14, D4 | Xong | Đã kiểm lại hai lỗi chuyển tuần ở dd304ca1. Lý do khách trả còn chờ API. | – |
| **A3c** Thống nhất cách tính và làm tròn thuế | 3 | ● | Claude | A3a | Bị chặn | Phần tính thử đã có, 13 phép đạt, chưa nối vào báo giá. Chờ kế toán cho thuế suất, cách làm tròn và cách tính giá vốn. | Kế toán: thuế suất, cách làm tròn |
| **B8** Nhận tệp đơn, phát hiện trùng, giữ dòng chưa khớp | 3 | ● | Claude | B1, F1 | Chờ kiểm | Codex kiểm 74347bf8, đạt 29 SQLite + 3 Chromium. Chưa chốt. Đổi 101 đơn cùng mã cũ, bản xem chỉ hiện 100 nhưng xác nhận cả tệp đã tính cả đơn 101 trị giá 999.999 đồng. Chặn ở API và giao diện khi more_changes > 0 hoặc duyệt đủ từng trang. Vẫn chỉ CSV/VND và chưa tách được hai lần hoàn giống nhau thiếu mã ở hai tệp. | Tên phần mềm bán hàng, một tệp mẫu |
| **A3d** Phí giao hàng và hạn giữ giá minh bạch | 3 | ● | Claude | A3c | Chưa làm | – | Phí chở, số ngày giữ giá |
| **B7** Biết tiền về từ đâu và khoản nào chưa xác định | 4 | ● | Claude | B8, A11, C2, A3d | Chưa làm | – | – |
| **F3** Biết Sales dùng bản nào và vì sao mất đơn | 4 | ● | Claude | A8, A5, B7, C1 | Chưa làm | – | – |
| **F4** Sếp mở bất thường, xem chứng cứ, giao việc | 4 | ● | Claude | B7, D4, E8b, A5 | Chưa làm | – | – |
| **F5** Chạy trọn vòng từ bài tới hoàn tiền và giao việc | 4 | ● | Claude | F4, A1b, A3d, C2, B4, B9 | Chưa làm | – | – |
| **C11** Báo cáo cho khách và nội bộ theo quyền | 4 | ● | Claude | C2, B7, F4 | Chưa làm | – | – |
| **F6** Đo kết quả người dùng trên cùng 20 tình huống | 4 |  | Claude | F5, F3, C11 | Chưa làm | Ghi thời gian báo giá theo cách cũ từ bây giờ | Bốn người thử, 20 tình huống hoàn toàn giả. Không dùng thông tin khách thật. |
| **E5** Tra nhật ký theo người, đối tượng và thời gian | 5 |  | Claude | C14, B4 | Chưa làm | – | – |
| **E6** Người mới tự làm được việc đầu tiên | 5 |  | Claude | D4, A11 | Chưa làm | – | Một người mới thử thật |
| **E4** Làm việc tại hiện trường trên điện thoại | 5 |  | Claude | D4, A5 | Chưa làm | – | Địa chỉ HTTPS khi dùng máy thật |
| **E8a** Xem cấu thành thùng và phần lẻ | 5 |  | Codex | F1 | Chờ kiểm | Không trừ tồn, không tự chia phần lẻ | – |
| **A3b** Quy đổi nhu cầu sang lượng thực giao | 5 |  | Claude | A3a, E8a | Chưa làm | – | Hao hụt mặc định |
| **C13** Nhập kế hoạch có xem trước và hoàn nguyên | 5 |  | Claude | C1 | Chưa làm | – | – |
| **D5** Nhắc đăng tay và ghi đường dẫn thực tế | 5 |  | Claude | C2, D4 | Chưa làm | – | – |
| **C6** Xử lý hội thoại và bàn giao cho người | 5 |  | Claude | C14, B4 | Chưa làm | – | – |
| **C10a** Diễn tập chuỗi chăm sóc đúng quyền | 5 |  | Claude | B4, D4 | Chưa làm | – | – |
| **C8a** Nghiên cứu có đoạn nguồn kiểm tra được | 5 |  | Codex | F1 | Đang làm | SẴN SÀNG GHÉP C8a · 987c9825. Claude tiếp nhận, Codex đã dừng. Đạt 8 SQLite, 8 PostgreSQL, 1 kiểm số, 2 quét định danh và 1 trình duyệt. Chỉ chuyển sang quan sát khi đã có phản biện, hai nguồn độc lập và trích dẫn khớp nguồn đã duyệt. | – |
| **C4a** Đo chất lượng bản nháp trước khi đổi mô hình | 5 |  | Claude | C1, C5 | Chưa làm | – | Hai người chấm độc lập trước khi kết luận |
| **A10** Phân biệt doanh nghiệp, chi nhánh, công trình và người mua | 6 |  | Claude | B9 | Chưa làm | – | Ai được thấy hồ sơ |
| **B5** Nhập danh sách có nguồn và quyền sử dụng | 6 |  | Claude | A10, B9, B4 | Chưa làm | – | – |
| **F2** Đưa khách từ biểu mẫu quảng cáo về đúng người | 6 |  | Claude | B5, B1, A5 | Chưa làm | – | Một tệp mẫu đã xóa tên |
| **B3** Xếp ưu tiên với lý do và mức đủ dữ liệu | 6 |  | Claude | A5, B4 | Chưa làm | – | Chỉ phần AI |
| **A4** Giá đại lý và ngưỡng chiết khấu | 6 |  | Claude | A10, A3d | Chưa làm | – | Số cấp đại lý, trần chiết khấu |
| **A7** Cảnh báo nợ cần đối chiếu | 6 |  | Claude | A10, B8 | Chưa làm | – | Bạn và kế toán: ai xem, định nghĩa quá hạn |
| **A9** Biên đóng góp của đơn khi có đủ chi phí | 6 |  | Claude | A3d, B7 | Chưa làm | – | Kế toán: cách tính giá vốn |
| **A6** Theo cơ hội dài ngày theo công trình | 6 |  | Claude | A10, A5 | Chưa làm | – | Các bước của một công trình |
| **E3** Xem thay đổi và duyệt từng phần | 7 |  | Codex | F1 | Chờ kiểm | Chỉ chữ tài liệu thường chưa chia sẻ và mục tiêu kế hoạch nháp | – |
| **E2** Khôi phục tài khoản và kiểm soát dữ liệu cá nhân | 7 |  | Claude | B9, E5 | Chưa làm | – | Nhà cung cấp email, luật sư |
| **E9** Phục hồi thử và kiểm lại quyền sau sự cố | 7 |  | Claude | B9 | Chưa làm | – | XD-10: người ký, số ngày giữ |
| **D6** Quản lý quyền đọc, ghi và ngắt kết nối | 7 |  | Claude | E5 | Chưa làm | – | Nơi giữ khóa |
| **B6** Khảo sát kênh từ dữ liệu được phép | 7 |  | Claude | C8a | Chưa làm | – | – |
| **C7a** Kiểm trang sản phẩm và số yêu cầu có nguồn | 7 |  | Claude | B7 | Chưa làm | – | – |
| **C7b** Biên tập bài có nguồn và lời mời hành động | 7 |  | Claude | C7a, C8a, C1 | Chưa làm | – | – |
| **C3a** Kho ảnh có quyền sử dụng theo nhãn | 7 |  | Claude | E3 | Chưa làm | – | Gói vá XD-06; ảnh thật |
| **C3b** Dùng đúng ảnh thật và phiên bản của sản phẩm | 7 |  | Claude | C3a, C5 | Chưa làm | – | Ảnh thật |
| **C9** Biên bản họp trở thành việc đã xác nhận | 7 |  | Claude | C14, C1, D4 | Chưa làm | – | – |
| **F7** Giữ nội dung có liên quan đến khiếu nại | 7 |  | Claude | C5, C6, D4 | Chưa làm | – | – |
| **E7** Trợ lý bên ngoài chỉ đọc phần được cho phép | 7 |  | Claude | D6, E3 | Chưa làm | – | Dữ liệu nào được ra khỏi máy |
| **E1** Quyết định mở từng phạm vi sử dụng | 8 |  | Claude | E2, E9, F6 | Chưa làm | – | Nơi đặt máy, luật sư, các gói XD |
| **D3** Đồng bộ chỉ đọc một nguồn trước | 8 |  | Claude | D6, B7 | Chưa làm | – | Quyền đọc Google, Meta |
| **B2** Form và QR công khai có thể thu hồi | 8 |  | Claude | B1, B4, B9, A11, D6 | Chưa làm | – | Tên miền, máy chủ, câu đồng ý |
| **D1** Đăng bài đã duyệt có biên nhận | 8 |  | Claude | D6, C2, C5 | Chưa làm | – | Quyền nền tảng, ứng dụng Meta |
| **D2** Đưa hội thoại về đúng nhãn và đúng người | 8 |  | Claude | D6, B9, C6, B4 | Chưa làm | – | Quyền nền tảng, máy chủ công khai |
| **C10b** Gửi có đồng ý, hạn mức và dừng được | 8 |  | Claude | C10a, D6, B4, B9 | Chưa làm | – | Nhà cung cấp, tiền, dữ liệu thật |
| **C4b** Đánh giá mô hình viết bằng cùng bộ đề | 8 |  | Claude | C4a, E3 | Chưa làm | – | XD-02: mô hình AI mạnh hơn |
| **C8b** AI đề xuất ý có thể truy nguyên | 8 |  | Claude | C8a, E3 | Chưa làm | – | XD-02 |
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

- 02/01/2027 21:52 · B4 · Codex · Đang làm → Đang làm · Bàn giao một lượt cho Claude. 46 phiếu chưa làm chuyển về Claude, A3c chờ kế toán. Codex dừng sau khi giao C8a và B4 trên codex/F1. Chỉ tiếp tục khi chủ dự án yêu cầu.
- 02/01/2027 21:52 · C8a · Codex · Đang làm → Đang làm · SẴN SÀNG GHÉP C8a · 987c9825. Claude tiếp nhận, Codex đã dừng. Đạt 8 SQLite, 8 PostgreSQL, 1 kiểm số, 2 quét định danh và 1 trình duyệt. Chỉ chuyển sang quan sát khi đã có phản biện, hai nguồn độc lập và trích dẫn khớp nguồn đã duyệt.
- 02/01/2027 21:52 · A3c · Codex · Chưa làm → Bị chặn · Phần tính thử đã có, 13 phép đạt, chưa nối vào báo giá. Chờ kế toán cho thuế suất, cách làm tròn và cách tính giá vốn.
- 02/01/2027 21:39 · B4 · Codex · Đang làm → Đang làm · SẴN SÀNG GHÉP B4 trên codex/F1. Đạt 10 SQLite, 11 PostgreSQL, 2 quét định danh, 6 Chromium. Che liên hệ mọi vai, ghi nhật ký trước khi mở, giữ lượt 15 phút, chặn theo kênh và khách hàng, gỡ có căn cứ mới và duyệt độc lập. Chỉ thử dữ liệu gi
- 02/01/2027 21:37 · B4 · Codex · Đang làm → Đang làm · Đã có B1 trên main. Đạt 10 SQLite + 11 PostgreSQL về liên hệ, 6 Chromium. Chờ quét riêng định danh PostgreSQL.
- 02/01/2027 21:37 · B1 · Codex · Chờ kiểm → Chờ kiểm · ĐÃ KIỂM B1, đạt 15 ca SQLite/hàm, 3 Chromium và 4 PostgreSQL. Ở 74347bf8 tên nơi vẫn nhận số 9 chữ số thiếu số 0 hoặc có dấu /. Đã chặn qua bộ lọc dùng chung trong B4 trên codex/F1, thêm ca kiểm và sửa kiểm tra quyền đọc tiền theo trường để
- 02/01/2027 21:35 · E8b · Codex · Xong → Xong · Đã kiểm lại hai lỗi chuyển tuần ở dd304ca1. Lý do khách trả còn chờ API.
- 02/01/2027 21:35 · C5 · Codex · Chờ kiểm → Chờ kiểm · Codex kiểm 74347bf8, 35 ca luật + 13 SQLite + 2 Chromium đạt sau khi chạy lại 1 ca quá thời gian. Chưa chốt. Ghế gỗ sồi ưu đãi đến ngày +2 lên lịch ngày +3 bị chặn đúng. Thêm câu Bàn trà cũng có mẫu mới (ưu đãi đến +9) thì lên lịch 200. Kiể
- 02/01/2027 21:35 · C2 · Codex · Chờ kiểm → Chờ kiểm · Codex kiểm 74347bf8, đạt 7 SQLite + 3 Chromium. Chưa chốt. Lúc 19:30 giờ Việt Nam, nhập Date và Time riêng với 12:31:00Z vẫn được nhận là 12:31. Giữ múi giờ và giây để chặn bài tương lai. Hai đường dẫn /blog?article=1 và /blog?article=2 bị
- 02/01/2027 21:35 · B8 · Codex · Chờ kiểm → Chờ kiểm · Codex kiểm 74347bf8, đạt 29 SQLite + 3 Chromium. Chưa chốt. Đổi 101 đơn cùng mã cũ, bản xem chỉ hiện 100 nhưng xác nhận cả tệp đã tính cả đơn 101 trị giá 999.999 đồng. Chặn ở API và giao diện khi more_changes > 0 hoặc duyệt đủ từng trang. V
- 02/01/2027 21:17 · B4 · Codex · Chưa làm → Đang làm · Chờ B1.
- 02/01/2027 21:15 · A8 · Codex · Chờ kiểm → Chờ kiểm · Codex kiểm lại dd304ca1, 2 ca Chromium và 1 PostgreSQL đạt. Hai lỗi cũ đã sửa. Còn lỗi khi rút nguồn mà giữ nguyên bản chữ, giao lại báo thành công dù có căn cứ hết hiệu lực. Không tạo trùng, in bị chặn. Kiểm in_force của từng căn cứ khi ph
- 02/01/2027 21:15 · E8b · Codex · Chờ kiểm → Xong · ĐÃ KIỂM E8b sau dd304ca1. Đạt ca trình duyệt thay phiên bản giữa hai lần đọc và cả 2 ca SQLite, PostgreSQL về chuyển gói qua tuần. Không nhận lại việc đã chuyển.
- 02/01/2027 21:13 · C8a · Codex · Đang làm → Đang làm · SẴN SÀNG GHÉP C8a trên codex/F1. Đạt 8 SQLite, 8 PostgreSQL, 1 kiểm số, 2 quét định danh và 1 trình duyệt. Chỉ chuyển sang quan sát khi đã có phản biện, hai nguồn độc lập và trích dẫn khớp nguồn đã duyệt. Chờ ghép và kiểm chéo.
- 02/01/2027 21:13 · C8a · Codex · Chưa làm → Đang làm · –
- 02/01/2027 21:03 · E8b · Claude · Chờ kiểm → Chờ kiểm · Đã sửa 2 lỗi Codex tái hiện ở dd304ca1: bản mới hiện trước khi được thay, việc đã giao ở tuần mới không nhận được ở tuần cũ. Lý do khách trả chờ API. Chờ Codex kiểm lại
- 02/01/2027 21:03 · A8 · Claude · Chờ kiểm → Chờ kiểm · Đã sửa 2 lỗi Codex tái hiện ở dd304ca1: in đúng phiếu đang mở, giao lại từ biểu mẫu cũ báo đã có bản mới. Danh sách báo câu hết hiệu lực, Ctrl+P không in phiếu. Chờ Codex kiểm lại
- 02/01/2027 21:03 · E8a · Codex · Đang làm → Chờ kiểm · Codex: 13 SQLite, 13 PostgreSQL, 1 trình duyệt đạt.
- 02/01/2027 21:03 · E3 · Codex · Đang làm → Chờ kiểm · Codex: 9 SQLite, 9 PostgreSQL, 1 trình duyệt đạt. Khi ghép: bỏ chữ gốc khỏi yêu cầu gửi lên vì 20 mục vượt mức 4 MB, số bản đủ để chặn bản cũ.
- 02/01/2027 21:03 · B8 · Claude · Đang làm → Chờ kiểm · 29 ca máy chủ và 3 ca trình duyệt đạt. Đọc lại cùng tệp không cộng hai lần, dòng chưa khớp để riêng.
- 02/01/2027 21:03 · B8 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 21:03 · C2 · Claude · Đang làm → Chờ kiểm · 7 ca máy chủ, 3 ca trình duyệt đạt trên SQLite và PostgreSQL. Liên kết tối đa 1.000 ký tự, tệp tối đa 1 MB.
- 02/01/2027 21:03 · C2 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 21:03 · C5 · Claude · Đang làm → Chờ kiểm · Kiểm trước khi đăng với 26 luật nền tảng, máy chủ và 2 ca trình duyệt đạt.
- 02/01/2027 21:03 · C5 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 21:03 · C1 · Codex · Chờ kiểm → Xong · ĐÃ KIỂM C1 tại e3035202: 9 SQLite, 9 PostgreSQL, 4 trình duyệt đạt.
- 02/01/2027 21:03 · C1 · Claude · Đang làm → Chờ kiểm · 18 ca SQLite và PostgreSQL, 4 ca trình duyệt đạt. Codex chạy lại 22 ca, đạt.
- 02/01/2027 21:03 · C1 · Claude · Chưa làm → Đang làm · ĐÃ KIỂM C1 phần mã 35c7f911 tại e3035202. Codex đạt 9 ca SQLite, 9 PostgreSQL và 4 trình duyệt. Chờ B1 theo thứ tự đã chốt rồi mới ghi Đã ghép. Ô Đã đăng chờ C2.
- 02/01/2027 21:03 · B1 · Claude · Đang làm → Chờ kiểm · 14 ca PostgreSQL, 3 ca trình duyệt và phép quét tách tổ chức đạt. Nhóm Sales, trang đích và khách tiềm năng đạt lại sau khi ghép.
- 02/01/2027 21:03 · B1 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 20:01 · E8a · Codex · Đang làm → Đang làm · SẴN SÀNG GHÉP E8a trên codex/F1. Đạt 13 SQLite, 13 PostgreSQL, 1 trình duyệt và 2 ca tách tổ chức. Chờ ghép và kiểm chéo. Không trừ tồn hoặc tự chia phần lẻ.
- 02/01/2027 20:01 · E3 · Codex · Đang làm → Đang làm · SẴN SÀNG GHÉP E3 trên codex/F1. Đạt 9 SQLite, 9 PostgreSQL, 1 trình duyệt và 2 ca tách tổ chức. Chờ ghép và kiểm chéo. Phạm vi chữ tài liệu thường chưa chia sẻ và mục tiêu kế hoạch nháp.
- 02/01/2027 20:00 · C1 · Codex · Chưa làm → Chưa làm · ĐÃ KIỂM C1 phần mã 35c7f911 tại e3035202. Codex đạt 9 ca SQLite, 9 PostgreSQL và 4 trình duyệt. Chờ B1 theo thứ tự đã chốt rồi mới ghi Đã ghép. Ô Đã đăng chờ C2.
- 02/01/2027 20:00 · D4 · Codex · Chờ kiểm → Xong · ĐÃ KIỂM D4 tại e3035202. Codex chạy lại 14 ca SQLite, 13 PostgreSQL và 1 trình duyệt, cả 28 đạt. Giới hạn bước 1 vẫn giữ.
- 02/01/2027 19:50 · E8b · Codex · Chờ kiểm → Chờ kiểm · Codex tái hiện 2 lỗi. Danh sách bản 1 và /work bản 2 có thể ghi đè thành bản 3 khi chưa xem bản 2. Người cũ nhận được gói đã giao tuần mới dù D4 không còn việc. Lý do khách trả vẫn chờ API.
- 02/01/2027 19:50 · A8 · Codex · Chờ kiểm → Chờ kiểm · Codex tái hiện 2 lỗi. Mở bản 3 lỗi mạng, còn thấy bản 2 nhưng in bản 3. Giao lại từ biểu mẫu cũ báo thành công dù máy chủ trả superseded. Danh sách và Ctrl+P chưa kiểm nguồn bị rút. Cần sửa trước khi chốt.
- 02/01/2027 19:40 · E8a · Codex · Chưa làm → Đang làm · –
- 02/01/2027 19:40 · E3 · Codex · Chưa làm → Đang làm · –
- 02/01/2027 19:09 · B4 · điều phối · Chưa làm → Chưa làm · Chờ B1.
- 02/01/2027 19:09 · A3c · điều phối · Chưa làm → Chưa làm · Phần tính thử đã có, 13 phép đạt, chưa nối vào báo giá. Chờ kế toán cho thuế suất, cách làm tròn và cách tính giá vốn.

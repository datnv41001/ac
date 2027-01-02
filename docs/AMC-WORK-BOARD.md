# AMC · Bảng việc chung

Tệp do `scripts/work_board.py` sinh, không sửa tay. Mọi AI đọc bảng này trước khi chọn việc.

**22 xong · 0 chờ kiểm · 3 đang làm · 40 chưa làm · 0 bị chặn · 1 để sau**, trên 66 việc. Phần cần cho đợt dùng thử F6: 17/25.

## Bàn giao cho Claude

**Chỉ Claude tiếp tục làm việc.** Codex đã dừng sau khi giao mã trên `codex/F1`. Claude giữ khóa, cập nhật bảng và sổ, ghép và đẩy `main`. Áp dụng đến khi chủ dự án yêu cầu đổi lượt.

1. C8a, B4 và mọi phiếu Codex giao đã ghép, kiểm chéo và đóng. Không còn phiếu nào của Codex chờ xử lý.
2. Mỗi phiếu có một đội viết và một đội khác kiểm trước khi ghi «Xong». Lỗi còn lại và giới hạn ghi ở từng dòng bên dưới.
3. Chọn phiếu đủ điều kiện bằng `python scripts/work_board.py next --by Claude`. Ưu tiên các phiếu ● trước F6. A3c dựng bằng số giả theo ý chủ dự án, không dùng cho báo giá thật tới khi kế toán xác nhận.
4. Khi đổi lượt, bàn giao mã đã lưu, tệp còn dở, lệnh kiểm và việc kế tiếp. Codex chỉ tiếp tục sau khi có yêu cầu của chủ dự án, đã xác nhận Claude dừng và đã đồng bộ `main` mới nhất. Đọc lại bảng, đối chiếu nhánh chưa ghép rồi chuyển người nhận các phiếu cần làm trước khi dùng `take`.

**Nền đã có trước bảng này (tới MS218):** 60 trên 62 hạng mục AD đã đóng; AD-13 và AD-61 còn một phần. Chi tiết ở [mục 7 của sổ](AMC-AUTO-DEV-LEDGER.md). Bảng này nối tiếp phần đó, không thay.

## Đang làm

- **A5** Biết ai cần trả lời và khi nào · **Claude** · 02/01/2027 23:41 · Còn: Đã viết, đội khác kiểm xong, đã sửa bảy lỗi. Chờ ghép và PostgreSQL · Tệp: `app/rfq_coordination.py`, `tests/browser_sales_today.py`, `tests/test_sales_today.py`
- **A3c** Thống nhất cách tính và làm tròn thuế · **Claude** · 02/01/2027 23:41 · Còn: Đã viết bằng số giả, đội khác đang kiểm. Thuế suất và cách làm tròn thật vẫn chờ kế toán · Tệp: `app/rfq_quotes.py`, `tests/test_quote_tax.py`
- **C13** Nhập kế hoạch có xem trước và hoàn nguyên · **Claude** · 02/01/2027 23:41 · Còn: – · Tệp: `app/campaign_content_pack.py`, `app/figure_file.py`, `tests/test_content_pillars.py`, `tests/test_figure_snapshots.py`

## Đã vào main, chờ bên khác kiểm

Chưa có.

## Bị chặn

Chưa có.

## Làm được tiếp ngay

- **E5** Tra nhật ký theo người, đối tượng và thời gian · giao **Claude**
- **E6** Người mới tự làm được việc đầu tiên · giao **Claude**
- **A3b** Quy đổi nhu cầu sang lượng thực giao · giao **Claude**
- **C6** Xử lý hội thoại và bàn giao cho người · giao **Claude**
- **C10a** Diễn tập chuỗi chăm sóc đúng quyền · giao **Claude**
- **C4a** Đo chất lượng bản nháp trước khi đổi mô hình · giao **Claude**
- **A10** Phân biệt doanh nghiệp, chi nhánh, công trình và người mua · giao **Claude**
- **E9** Phục hồi thử và kiểm lại quyền sau sự cố · giao **Claude**
- **B6** Khảo sát kênh từ dữ liệu được phép · giao **Claude**
- **C3a** Kho ảnh có quyền sử dụng theo nhãn · giao **Claude**

## Đã xong

- **F1** Dùng dữ liệu giả, từ điển và sổ kỳ thống nhất · Codex, Claude kiểm · `d31f35a487c8` · 16 lượt F1 đạt: 8 SQLite, 8 PostgreSQL. Claude chạy lại 02/01/2027. Đọc rà mã và tài liệu, chạy lại 8 ca SQLite và 8 ca PostgreSQL: đạt. Sổ 96, −24, 72 triệu khớp phiếu.
- **C14** Chọn đúng đồng nghiệp đang có quyền · Claude, Codex kiểm · `4ea37bad9bdf` · PostgreSQL: 12 ca tên và 49 ca giao việc, quyền đạt. Danh sách nhanh của GitHub: 720 đạt. Trình duyệt đạt ở 3 cỡ màn. Bộ mặc định: 29 ca đỏ do sửa tệp giữa lúc chạy, 1 ca do tài liệu cũ; chạy lại các tệp đó đạt. Codex chạy lại: 12 phép đạt trên SQLite và PostgreSQL, 1 phép trình duyệt đạt
- **A1a** Duyệt được yêu cầu nhập tay · Codex, Claude kiểm · `ba69137850d4` · Bộ báo giá và quầy Sales trên PostgreSQL đạt 49 phép; màn báo giá đạt Claude đọc mã và chạy lại: 49 phép PostgreSQL, 8 phép trình duyệt đạt
- **D4** Một nơi nhận việc cho từng người · Claude, Codex kiểm · `19621c4ab75d` · 14 ca SQLite và 13 ca PostgreSQL đạt, trình duyệt đạt ở 3 cỡ màn, sáng và tối. Bộ mặc định: 3418 đạt, 0 lỗi. ĐÃ KIỂM D4 tại e3035202. Codex chạy lại 14 ca SQLite, 13 PostgreSQL và 1 trình duyệt, cả 28 đạt. Giới hạn bước 1 vẫn giữ.
- **A1b** Đóng đường ghi nhận không có báo giá · Codex, Claude kiểm · `ba69137850d4` · Bộ báo giá trên PostgreSQL đạt 26 phép, màn báo giá đạt 1 phép Claude đọc mã và chạy lại: 26 phép PostgreSQL, 8 phép trình duyệt, 2 phép quét chéo tổ chức đạt
- **A2** In đúng bản giá đã duyệt · Codex, Claude kiểm · `169aa8902dff` · Bộ báo giá trên PostgreSQL đạt 26 phép, màn báo giá đạt 1 phép Claude đọc mã và chạy lại: 26 phép PostgreSQL, 8 phép trình duyệt, 2 phép quét chéo tổ chức đạt
- **B1** Phân biệt nơi nhận, kênh và mã giới thiệu · Claude, Codex kiểm · `f2c9cc41890e` · 14 ca PostgreSQL, 3 ca trình duyệt và phép quét tách tổ chức đạt. Nhóm Sales, trang đích và khách tiềm năng đạt lại sau khi ghép. Codex kiểm 15 ca SQLite, 4 PostgreSQL, 3 trình duyệt; bản chặn số điện thoại trong tên nơi đã ghép.
- **B4** Chặn sai mục đích trước khi mở liên hệ · Codex, Claude kiểm · `2323194390e6` · Liên hệ che với mọi vai, mở có lý do và nhật ký, chặn theo kênh, gỡ cần hai người. Kiểm chéo tìm 5 điểm, đã sửa: kết quả ghi trễ vẫn tính 24 giờ, phiếu mới sau khi gỡ chặn dùng được, rút đồng ý tính theo người, lượt giữ hết lúc 17:00, số đang giữ mở lại được có nhật ký. 30 ca SQLite, 10 ca trình duyệt đạt.
- **C1** Lịch biên tập và thẻ theo từng bài · Claude, Codex kiểm · `35c7f911bff9` · 18 ca SQLite và PostgreSQL, 4 ca trình duyệt đạt. Codex chạy lại 22 ca, đạt. ĐÃ KIỂM C1 tại e3035202: 9 SQLite, 9 PostgreSQL, 4 trình duyệt đạt.
- **A11** Ghi nhanh yêu cầu từ điện thoại, tin nhắn, cửa hàng · Claude, Đội kiểm A11 kiểm · `c24e9ff82ef1` · Máy chủ 18 ca trên SQLite, 43 ca trên PostgreSQL, trình duyệt 7 ca đạt. Máy chủ và hàm PostgreSQL cùng tính lại mọi trường của phiếu mới. Đội kiểm tìm tám điểm, đã sửa và kiểm lại đạt. Khách chưa đồng ý thì không giữ chữ nào về họ. Còn lại: e-mail trong ô nơi nhận mới chặn ở máy chủ, chưa chặn ở hàm PostgreSQL.
- **C5** Chặn bài sai điều kiện trước khi đăng · Claude, Đội kiểm C2, C5, B8 kiểm · `6f9687d913a7` · Kiểm trước khi đăng với 26 luật nền tảng, máy chủ và 2 ca trình duyệt đạt. Kiểm lại hai vòng. Ưu đãi đứng trước, sau, trong danh sách hay bị phủ định đều đọc đúng mặt hàng. Vài cách viết hiếm vẫn hỏi người. 14 ca SQLite, PostgreSQL đạt.
- **C2** Đối chiếu lịch với bài thực tế · Claude, Đội kiểm C2, C5, B8 kiểm · `95133a829e6f` · 7 ca máy chủ, 3 ca trình duyệt đạt trên SQLite và PostgreSQL. Liên kết tối đa 1.000 ký tự, tệp tối đa 1 MB. Kiểm lại hai vòng. Giờ không mất khi cột ngày ghi nửa đêm UTC, một dòng sai ngày không làm hỏng cả tệp. 19 ca SQLite, PostgreSQL đạt.
- **B9** Xóa đúng phạm vi và giữ khả năng ngăn liên hệ lại · Claude, Đội kiểm B9 kiểm · `52a1844fba97` · Xóa đúng biểu mẫu được chọn, thẻ vẫn đếm đủ. PostgreSQL 92 ca và quét định danh đạt, trình duyệt 4 ca đạt. Đội kiểm tìm lỗi khi biểu mẫu đã chuyển thẻ và khi tên khách nằm trong lý do, đã sửa và có phép thử. Còn lại: bản sao lưu cũ vẫn giữ liên hệ, lý do tự gõ ở nơi khác có thể còn tên.
- **A8** Mở và in căn cứ sản phẩm cho khách · Claude, Đội kiểm lại kiểm · `121fe2299e42` · 8 ca PostgreSQL đạt, trình duyệt và bản in đạt. Nguồn hạn chế không lọt vào phiếu: có phép giữ. Rút nguồn rồi giao lại: báo lỗi, không tính là đã giao. 7 ca SQLite và 1 ca trình duyệt đạt.
- **A3a** Một báo giá nhiều dòng có căn cứ riêng · Codex, Claude kiểm · `4dadb18b9b1a` · Bộ báo giá trên PostgreSQL đạt 26 phép, màn báo giá đạt 1 phép Claude đọc mã và chạy lại: 26 phép PostgreSQL, 8 phép trình duyệt, 2 phép quét chéo tổ chức đạt
- **E8b** Giao lại việc tồn của tuần trước · Claude, Codex kiểm · `1af9f2ba3fa7` · 10 ca máy chủ trên SQLite và PostgreSQL đạt, 7 ca trình duyệt đạt. Việc chờ bạn mở đúng phiếu và đúng tuần. ĐÃ KIỂM E8b sau dd304ca1. Đạt ca trình duyệt thay phiên bản giữa hai lần đọc và cả 2 ca SQLite, PostgreSQL về chuyển gói qua tuần. Không nhận lại việc đã chuyển.
- **B8** Nhận tệp đơn, phát hiện trùng, giữ dòng chưa khớp · Claude, Đội kiểm C2, C5, B8 kiểm · `0f4a8f02baa3` · 29 ca máy chủ và 3 ca trình duyệt đạt. Đọc lại cùng tệp không cộng hai lần, dòng chưa khớp để riêng. Đổi cách đọc tệp thì bỏ dấu đã đối chiếu và ẩn nút lưu. 3 ca trình duyệt, PostgreSQL và quét định danh đạt.
- **E8a** Xem cấu thành thùng và phần lẻ · Codex, Claude kiểm · `3052d0541aa6` · Codex: 13 SQLite, 13 PostgreSQL, 1 trình duyệt đạt. Đọc mã và chạy lại phép thử trên SQLite, PostgreSQL và trình duyệt sau khi ghép: đạt.
- **D5** Nhắc đăng tay và ghi đường dẫn thực tế · Claude, Claude, điều phối kiểm · `958f518630ca` · Tới giờ thì nhắc người đăng, lấy đúng bản đã duyệt, dán liên kết kèm mã bản duyệt; quá 60 phút hiện Chưa xác nhận. Người ghép đọc toàn bộ mã, chạy 41 ca SQLite, 40 ca và 3 kịch bản quét định danh trên PostgreSQL, 9 ca trình duyệt: đạt.
- **C8a** Nghiên cứu có đoạn nguồn kiểm tra được · Codex, Claude kiểm · `987c98257caf` · Câu trích khớp đoạn, người khác phản biện, hai nguồn độc lập mới chuyển sang quan sát. Kiểm chéo tìm 5 điểm, đã sửa: không cắt được số, khoảng số và đơn vị; một website hoặc một bài sửa dấu câu chỉ tính một nguồn. 13 ca SQLite, trình duyệt đạt.
- **E3** Xem thay đổi và duyệt từng phần · Codex, Claude kiểm · `3052d0541aa6` · Codex: 9 SQLite, 9 PostgreSQL, 1 trình duyệt đạt. Khi ghép: bỏ chữ gốc khỏi yêu cầu gửi lên vì 20 mục vượt mức 4 MB, số bản đủ để chặn bản cũ. Đọc mã và chạy lại phép thử trên SQLite, PostgreSQL và trình duyệt sau khi ghép: đạt.
- **C9** Biên bản họp trở thành việc đã xác nhận · Claude, Đội kiểm C9 kiểm · `d8e73fda5de9` · Máy chủ 116 ca SQLite, trình duyệt 2 ca đạt, PostgreSQL đạt. Mỗi việc lấy từ đúng một câu và do người bấm nhận. Đội kiểm hai vòng: bảy điểm rồi bốn điểm nhỏ, đã sửa và có phép thử. Câu có chữ «không», «chưa», «ý kiến» hay bị để riêng, người dùng vẫn thấy và nhận được.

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
| **B1** Phân biệt nơi nhận, kênh và mã giới thiệu | 1 | ● | Claude | F1, A1b, D4 | Xong | ĐÃ KIỂM B1, đạt 15 ca SQLite/hàm, 3 Chromium và 4 PostgreSQL. Ở 74347bf8 tên nơi vẫn nhận số 9 chữ số thiếu số 0 hoặc có dấu /. Đã chặn qua bộ lọc dùng chung trong B4 trên codex/F1, thêm ca kiểm và sửa kiểm tra quyền đọc tiền theo trường để tránh trùng số trong UUID. Chờ ghép bản sửa rồi chốt. Báo cáo chưa lọc theo kỳ. | – |
| **B4** Chặn sai mục đích trước khi mở liên hệ | 1 | ● | Codex | F1, B1, A2 | Xong | Luật sư duyệt quy tắc trước khi dùng thật. Ngày, tháng và số tiền viết bình thường không còn bị chặn nhầm | Luật sư, trước khi dùng với khách thật |
| **C1** Lịch biên tập và thẻ theo từng bài | 1 | ● | Claude | C14, B1 | Xong | Đọc mọi thẻ một lần, chưa chia trang. Ô Đã đăng đã có từ C2 | – |
| **A11** Ghi nhanh yêu cầu từ điện thoại, tin nhắn, cửa hàng | 2 | ● | Claude | A1b, B1, B4, C1 | Xong | – | – |
| **C5** Chặn bài sai điều kiện trước khi đăng | 2 | ● | Claude | C1 | Xong | Kiểm lại thấy giữ nhầm vài câu có hai sản phẩm và chưa nhận ưu đãi ghi ở tiêu đề danh sách. Đang sửa | – |
| **A5** Biết ai cần trả lời và khi nào | 2 | ● | Claude | A11, D4, B4 | Đang làm | Đã viết, đội khác kiểm xong, đã sửa bảy lỗi. Chờ ghép và PostgreSQL | Số ngày coi là «nóng» |
| **C2** Đối chiếu lịch với bài thực tế | 2 | ● | Claude | C1, C5, B1 | Xong | Kiểm lại thấy giờ bị mất khi cột ngày ghi nửa đêm theo UTC, và vài mã theo dõi còn sót. Đang sửa | – |
| **B9** Xóa đúng phạm vi và giữ khả năng ngăn liên hệ lại | 2 | ● | Claude | B4 | Xong | – | Thời hạn giữ dữ liệu, khi dùng thật |
| **A8** Mở và in căn cứ sản phẩm cho khách | 2 | ● | Claude | F1 | Xong | Đã sửa lỗi Codex nêu ở dd304ca1: giao lại phiếu có câu mất căn cứ thì báo lỗi. Chờ kiểm lại | – |
| **A3a** Một báo giá nhiều dòng có căn cứ riêng | 3 | ● | Codex | A1b, A2 | Xong | – | – |
| **E8b** Giao lại việc tồn của tuần trước | 3 | ● | Claude | C14, D4 | Xong | Đã kiểm lại hai lỗi chuyển tuần ở dd304ca1. Lý do khách trả còn chờ API. | – |
| **A3c** Thống nhất cách tính và làm tròn thuế | 3 | ● | Claude | A3a | Đang làm | Đã viết bằng số giả, đội khác đang kiểm. Thuế suất và cách làm tròn thật vẫn chờ kế toán | Kế toán: thuế suất, cách làm tròn |
| **B8** Nhận tệp đơn, phát hiện trùng, giữ dòng chưa khớp | 3 | ● | Claude | B1, F1 | Xong | Kiểm lại thấy dấu đã đối chiếu còn giữ khi đổi cách đọc. Đang sửa | Tên phần mềm bán hàng, một tệp mẫu |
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
| **E8a** Xem cấu thành thùng và phần lẻ | 5 |  | Codex | F1 | Xong | Không trừ tồn, không tự chia phần lẻ | – |
| **A3b** Quy đổi nhu cầu sang lượng thực giao | 5 |  | Claude | A3a, E8a | Chưa làm | – | Hao hụt mặc định |
| **C13** Nhập kế hoạch có xem trước và hoàn nguyên | 5 |  | Claude | C1 | Đang làm | – | – |
| **D5** Nhắc đăng tay và ghi đường dẫn thực tế | 5 |  | Claude | C2, D4 | Xong | AMC không mở liên kết nên không biết bài công khai hay riêng tư | – |
| **C6** Xử lý hội thoại và bàn giao cho người | 5 |  | Claude | C14, B4 | Chưa làm | – | – |
| **C10a** Diễn tập chuỗi chăm sóc đúng quyền | 5 |  | Claude | B4, D4 | Chưa làm | – | – |
| **C8a** Nghiên cứu có đoạn nguồn kiểm tra được | 5 |  | Codex | F1 | Xong | Số viết bằng chữ chưa được so. Bài viết lại bằng câu khác vẫn tính là nguồn khác | – |
| **C4a** Đo chất lượng bản nháp trước khi đổi mô hình | 5 |  | Claude | C1, C5 | Chưa làm | – | Hai người chấm độc lập trước khi kết luận |
| **A10** Phân biệt doanh nghiệp, chi nhánh, công trình và người mua | 6 |  | Claude | B9 | Chưa làm | – | Ai được thấy hồ sơ |
| **B5** Nhập danh sách có nguồn và quyền sử dụng | 6 |  | Claude | A10, B9, B4 | Chưa làm | – | – |
| **F2** Đưa khách từ biểu mẫu quảng cáo về đúng người | 6 |  | Claude | B5, B1, A5 | Chưa làm | – | Một tệp mẫu đã xóa tên |
| **B3** Xếp ưu tiên với lý do và mức đủ dữ liệu | 6 |  | Claude | A5, B4 | Chưa làm | – | Chỉ phần AI |
| **A4** Giá đại lý và ngưỡng chiết khấu | 6 |  | Claude | A10, A3d | Chưa làm | – | Số cấp đại lý, trần chiết khấu |
| **A7** Cảnh báo nợ cần đối chiếu | 6 |  | Claude | A10, B8 | Chưa làm | – | Bạn và kế toán: ai xem, định nghĩa quá hạn |
| **A9** Biên đóng góp của đơn khi có đủ chi phí | 6 |  | Claude | A3d, B7 | Chưa làm | – | Kế toán: cách tính giá vốn |
| **A6** Theo cơ hội dài ngày theo công trình | 6 |  | Claude | A10, A5 | Chưa làm | – | Các bước của một công trình |
| **E3** Xem thay đổi và duyệt từng phần | 7 |  | Codex | F1 | Xong | Chỉ chữ tài liệu thường chưa chia sẻ và mục tiêu kế hoạch nháp | – |
| **E2** Khôi phục tài khoản và kiểm soát dữ liệu cá nhân | 7 |  | Claude | B9, E5 | Chưa làm | – | Nhà cung cấp email, luật sư |
| **E9** Phục hồi thử và kiểm lại quyền sau sự cố | 7 |  | Claude | B9 | Chưa làm | – | XD-10: người ký, số ngày giữ |
| **D6** Quản lý quyền đọc, ghi và ngắt kết nối | 7 |  | Claude | E5 | Chưa làm | – | Nơi giữ khóa |
| **B6** Khảo sát kênh từ dữ liệu được phép | 7 |  | Claude | C8a | Chưa làm | – | – |
| **C7a** Kiểm trang sản phẩm và số yêu cầu có nguồn | 7 |  | Claude | B7 | Chưa làm | – | – |
| **C7b** Biên tập bài có nguồn và lời mời hành động | 7 |  | Claude | C7a, C8a, C1 | Chưa làm | – | – |
| **C3a** Kho ảnh có quyền sử dụng theo nhãn | 7 |  | Claude | E3 | Chưa làm | – | Gói vá XD-06; ảnh thật |
| **C3b** Dùng đúng ảnh thật và phiên bản của sản phẩm | 7 |  | Claude | C3a, C5 | Chưa làm | – | Ảnh thật |
| **C9** Biên bản họp trở thành việc đã xác nhận | 7 |  | Claude | C14, C1, D4 | Xong | – | – |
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

- 02/01/2027 23:41 · C13 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 23:41 · A5 · Claude · Đang làm → Đang làm · Đã viết, đội khác kiểm xong, đã sửa bảy lỗi. Chờ ghép và PostgreSQL
- 02/01/2027 23:41 · A5 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 23:41 · A3c · Claude · Đang làm → Đang làm · Đã viết bằng số giả, đội khác đang kiểm. Thuế suất và cách làm tròn thật vẫn chờ kế toán
- 02/01/2027 23:41 · A3c · Claude · Chưa làm → Đang làm · Chủ dự án đồng ý ngày 02/01/2027: dựng bằng số giả, không dùng cho báo giá thật tới khi kế toán xác nhận
- 02/01/2027 23:41 · A3c · điều phối · Bị chặn → Chưa làm · Chủ dự án đồng ý ngày 02/01/2027: dựng bằng số giả, không dùng cho báo giá thật tới khi kế toán xác nhận
- 02/01/2027 23:41 · B8 · Đội kiểm C2, C5, B8 · Chờ kiểm → Xong · Đổi cách đọc tệp thì bỏ dấu đã đối chiếu và ẩn nút lưu. 3 ca trình duyệt, PostgreSQL và quét định danh đạt.
- 02/01/2027 23:41 · C5 · Đội kiểm C2, C5, B8 · Chờ kiểm → Xong · Kiểm lại hai vòng. Ưu đãi đứng trước, sau, trong danh sách hay bị phủ định đều đọc đúng mặt hàng. Vài cách viết hiếm vẫn hỏi người. 14 ca SQLite, PostgreSQL đạt.
- 02/01/2027 23:41 · C2 · Đội kiểm C2, C5, B8 · Chờ kiểm → Xong · Kiểm lại hai vòng. Giờ không mất khi cột ngày ghi nửa đêm UTC, một dòng sai ngày không làm hỏng cả tệp. 19 ca SQLite, PostgreSQL đạt.
- 02/01/2027 23:41 · C9 · Đội kiểm C9 · Chờ kiểm → Xong · Đội kiểm hai vòng: bảy điểm rồi bốn điểm nhỏ, đã sửa và có phép thử. Câu có chữ «không», «chưa», «ý kiến» hay bị để riêng, người dùng vẫn thấy và nhận được.
- 02/01/2027 23:41 · C9 · Claude · Đang làm → Chờ kiểm · Máy chủ 116 ca SQLite, trình duyệt 2 ca đạt, PostgreSQL đạt. Mỗi việc lấy từ đúng một câu và do người bấm nhận.
- 02/01/2027 23:41 · B9 · Đội kiểm B9 · Chờ kiểm → Xong · Đội kiểm tìm lỗi khi biểu mẫu đã chuyển thẻ và khi tên khách nằm trong lý do, đã sửa và có phép thử. Còn lại: bản sao lưu cũ vẫn giữ liên hệ, lý do tự gõ ở nơi khác có thể còn tên.
- 02/01/2027 23:41 · B9 · Claude · Đang làm → Chờ kiểm · Xóa đúng biểu mẫu được chọn, thẻ vẫn đếm đủ. PostgreSQL 92 ca và quét định danh đạt, trình duyệt 4 ca đạt.
- 02/01/2027 23:41 · A11 · Đội kiểm A11 · Chờ kiểm → Xong · Đội kiểm tìm tám điểm, đã sửa và kiểm lại đạt. Khách chưa đồng ý thì không giữ chữ nào về họ. Còn lại: e-mail trong ô nơi nhận mới chặn ở máy chủ, chưa chặn ở hàm PostgreSQL.
- 02/01/2027 23:41 · A11 · Claude · Đang làm → Chờ kiểm · Máy chủ 18 ca trên SQLite, 43 ca trên PostgreSQL, trình duyệt 7 ca đạt. Máy chủ và hàm PostgreSQL cùng tính lại mọi trường của phiếu mới.
- 02/01/2027 22:31 · A8 · Đội kiểm lại · Chờ kiểm → Xong · Rút nguồn rồi giao lại: báo lỗi, không tính là đã giao. 7 ca SQLite và 1 ca trình duyệt đạt.
- 02/01/2027 22:31 · A11 · Claude · Đang làm → Đang làm · Đã viết xong ở bản sao, chờ PostgreSQL và người khác soát
- 02/01/2027 22:31 · C9 · Claude · Đang làm → Đang làm · Đã viết xong ở bản sao, một đội khác đang soát
- 02/01/2027 22:31 · B8 · Claude · Chờ kiểm → Chờ kiểm · Kiểm lại thấy dấu đã đối chiếu còn giữ khi đổi cách đọc. Đang sửa
- 02/01/2027 22:31 · C5 · Claude · Chờ kiểm → Chờ kiểm · Kiểm lại thấy giữ nhầm vài câu có hai sản phẩm và chưa nhận ưu đãi ghi ở tiêu đề danh sách. Đang sửa
- 02/01/2027 22:31 · C2 · Claude · Chờ kiểm → Chờ kiểm · Kiểm lại thấy giờ bị mất khi cột ngày ghi nửa đêm theo UTC, và vài mã theo dõi còn sót. Đang sửa
- 02/01/2027 22:31 · D5 · Claude, điều phối · Chờ kiểm → Xong · Người ghép đọc toàn bộ mã, chạy 41 ca SQLite, 40 ca và 3 kịch bản quét định danh trên PostgreSQL, 9 ca trình duyệt: đạt.
- 02/01/2027 22:31 · D5 · Claude · Đang làm → Chờ kiểm · Tới giờ thì nhắc người đăng, lấy đúng bản đã duyệt, dán liên kết kèm mã bản duyệt; quá 60 phút hiện Chưa xác nhận.
- 02/01/2027 22:05 · B9 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 22:05 · A11 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 22:05 · C9 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 22:05 · D5 · Claude · Chưa làm → Đang làm · –
- 02/01/2027 22:05 · B8 · Claude · Chờ kiểm → Chờ kiểm · Đã sửa lỗi Codex nêu: phải xem hết các đơn thay đổi mới xác nhận được. Vẫn chỉ CSV và VND, hai lần hoàn giống nhau không mã ở hai tệp tính là một. Chờ kiểm lại
- 02/01/2027 22:05 · C2 · Claude · Chờ kiểm → Chờ kiểm · Đã sửa hai lỗi Codex nêu: múi giờ và giây trong tệp được tính, tham số định danh bài của website được giữ. Chờ kiểm lại
- 02/01/2027 22:05 · C5 · Claude · Chờ kiểm → Chờ kiểm · Đã sửa lỗi Codex nêu: ưu đãi xét theo từng sản phẩm trong câu. Giảm theo phần trăm vẫn cần người xác nhận. Chờ kiểm lại
- 02/01/2027 22:05 · A8 · Claude · Chờ kiểm → Chờ kiểm · Đã sửa lỗi Codex nêu ở dd304ca1: giao lại phiếu có câu mất căn cứ thì báo lỗi. Chờ kiểm lại
- 02/01/2027 22:05 · B1 · Codex · Chờ kiểm → Xong · Codex kiểm 15 ca SQLite, 4 PostgreSQL, 3 trình duyệt; bản chặn số điện thoại trong tên nơi đã ghép.
- 02/01/2027 22:05 · E8a · Claude · Chờ kiểm → Xong · Đọc mã và chạy lại phép thử trên SQLite, PostgreSQL và trình duyệt sau khi ghép: đạt.
- 02/01/2027 22:05 · E3 · Claude · Chờ kiểm → Xong · Đọc mã và chạy lại phép thử trên SQLite, PostgreSQL và trình duyệt sau khi ghép: đạt.
- 02/01/2027 22:05 · C8a · Claude · Chờ kiểm → Xong · Kiểm chéo tìm 5 điểm, đã sửa: không cắt được số, khoảng số và đơn vị; một website hoặc một bài sửa dấu câu chỉ tính một nguồn. 13 ca SQLite, trình duyệt đạt.
- 02/01/2027 22:05 · C8a · Codex · Đang làm → Chờ kiểm · Câu trích khớp đoạn, người khác phản biện, hai nguồn độc lập mới chuyển sang quan sát.
- 02/01/2027 22:05 · B4 · Claude · Chờ kiểm → Xong · Kiểm chéo tìm 5 điểm, đã sửa: kết quả ghi trễ vẫn tính 24 giờ, phiếu mới sau khi gỡ chặn dùng được, rút đồng ý tính theo người, lượt giữ hết lúc 17:00, số đang giữ mở lại được có nhật ký. 30 ca SQLite, 10 ca trình duyệt đạt.
- 02/01/2027 22:05 · B4 · Codex · Đang làm → Chờ kiểm · Liên hệ che với mọi vai, mở có lý do và nhật ký, chặn theo kênh, gỡ cần hai người.
- 02/01/2027 21:52 · B4 · Codex · Đang làm → Đang làm · Bàn giao một lượt cho Claude. 46 phiếu chưa làm chuyển về Claude, A3c chờ kế toán. Codex dừng sau khi giao C8a và B4 trên codex/F1. Chỉ tiếp tục khi chủ dự án yêu cầu.
- 02/01/2027 21:52 · C8a · Codex · Đang làm → Đang làm · SẴN SÀNG GHÉP C8a · 987c9825. Claude tiếp nhận, Codex đã dừng. Đạt 8 SQLite, 8 PostgreSQL, 1 kiểm số, 2 quét định danh và 1 trình duyệt. Chỉ chuyển sang quan sát khi đã có phản biện, hai nguồn độc lập và trích dẫn khớp nguồn đã duyệt.

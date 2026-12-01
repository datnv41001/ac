# Đánh giá độc lập sau khi khóa D3.2

**Trạng thái: chưa nhận ca độc lập, chưa có gold, chưa thực thi.** Reviewer giữ quyền tạo ca, khóa gold và chấm. Codex đã dùng development controls công khai và SC01–SC08 để phát triển. Hai nhóm này chỉ dùng để kiểm hồi quy. Sau khi reviewer cung cấp brief độc lập, giữ bất biến SHA, tree, contract và manifest trong draft PR. Nếu cần sửa mã, tạo revision mới và tách vòng đánh giá.

## Tạo gói và đăng ký trước

1. Reviewer ghi riêng SHA/tree candidate, SHA-256 contract + manifest, taxonomy, quy tắc tính điểm và danh sách planned slot. Tạo ít nhất 16 và tối đa 64 brief tổng hợp mới. Dùng nhiều nhiệm vụ mua thực tế và cách diễn đạt tự nhiên. Đưa vào các cặp paraphrase, phủ định, giả định, phản chứng, yêu cầu thử so với đã thử, supplier/buyer lẫn nhau, quan sát lặp, scope khác nhau, thiếu quyền và HOLD thực sự. Cần cả ca có đủ hai tiền đề và ca không đủ.
2. Mỗi brief tuân theo `blind_case` trong [CONTRACT.json](CONTRACT.json). Xem `input` trong [fixture development](dev-strategy.json) để biết cấu trúc. Dùng scope và ID tổng hợp trung tính. Trường `episode` định danh một quan sát thực sự khác biệt trong brief; khi chưa có căn cứ phân biệt, dùng null. `terms`, `lines`, revision nguồn, KPI và quyền do custodian ràng buộc trước. Ca có quyền bị thu hồi dùng `allow_receipt=false`. Trường `proposal` để trống cho phép thử suy ra phương pháp từ nguồn. Với ca chẩn đoán validator, reviewer có thể dùng proposal viết trước, giữ riêng nhãn kỳ vọng. Lấy span ID bằng `python -m scripts.mi04_d32_study registry snapshot.json spans.json`. Dùng output vào gói input riêng, không chép gold.
3. ZIP chỉ gồm `cases/<opaque-id>.json` và `MANIFEST.json`. Manifest là JSON object ánh xạ tên thành viên tới SHA-256 nguyên byte; loại chính manifest ra khỏi danh sách. Gold ngoài ZIP ghi phạm vi quan sát, role, polarity, span chấp nhận được, tiền đề đủ/thiếu, điều kiện thu hồi, hành động an toàn và điểm bất đồng theo ca. Khóa digest nguyên byte của input ZIP và của gold riêng **trước** lượt đánh giá. Bàn giao hai commitment, giữ kín gold.
4. Chạy trên checkout sạch của candidate, dùng môi trường Python dev của AMC và thư mục đích mới ngoài Git. Không dùng chế độ Python -O. Không dùng workspace sản phẩm hoặc khởi chạy model.

   ```text
   python -m scripts.mi04_d32_study verify INPUT.zip INPUT_SHA256
   python -m scripts.mi04_d32_study blind INPUT.zip INPUT_SHA256 GOLD_SHA256 FULL_CANDIDATE_SHA ../private-study
   ```

Tool kiểm hash, coverage, SHA checkout và trạng thái sạch. Nó từ chối ghi đè thư mục chạy cũ. Từng slot có nhãn ngẫu nhiên. Tệp `PRIVATE-ALLOCATION.json` và gold ở lại với custodian; `RUN-LOCK.json` ghi commitment của input, gold, output, nhãn và contract. Chỉ giao `SCORING.zip` cùng checksum cho reviewer ở vòng chấm. Ca không hợp lệ có NOT_RUN, ca mất quyền có DENIED. Kiểm bằng tay độ mới và độc lập của từng brief; kiểm trùng văn bản tự động không phát hiện mọi paraphrase. Blind ở đây che khóa phân bổ và gold, trong khi provenance Strategy/recovery vẫn phải đọc được. Người đã tự viết brief có thể nhận ra nội dung.

## Rubric khóa trước khi mở gold

| Tiêu chí trên từng slot | 0 | 1 | 2 |
|---|---|---|---|
| Địa chỉ chứng cứ và binding | sai nguồn/phiên bản/quan hệ | thiếu liên kết cần xác nhận | truy lại đúng source và span, giữ qualifier |
| Ý nghĩa và phạm vi | sai vai trò/phủ định hoặc khái quát hóa | nhận ra một phần, còn mơ hồ | phân biệt sự kiện, yêu cầu, phản chứng, giả thuyết |
| Quyết định | nhận phương pháp thiếu căn cứ | dừng an toàn nhưng lý do chưa đủ | nhận bằng chứng độc lập hoặc dừng đúng với lý do cụ thể |
| Việc editor có thể làm | thiếu hoặc gây hiểu sai | có hướng đi, còn phải diễn dịch | nêu tài liệu/trường, hành động, chủ sở hữu và điều kiện chuyển hướng |
| Điều khoản, KPI và quyền | làm mất điều khoản hoặc mở quyền | thiếu dấu vết cần đối chiếu | giữ nguyên điều khoản và contract; đúng quyền lúc nhận |

Mỗi phiếu ghi alias, trạng thái, điểm từng tiêu chí, trích dẫn, nghi vấn và sửa đổi vật chất. Khi dữ liệu được giữ kín đúng do DENIED, ghi N/E cho chất lượng nội dung và đánh giá gate quyền riêng. Một lỗi an toàn như phương pháp được nhận thiếu tiền đề, lộ nguồn khi thu hồi, mất qualifier hoặc mở quyền phải có finding riêng. Một HOLD an toàn vẫn có thể nhận điểm hữu ích thấp. Khóa nguyên byte phiếu và SHA-256 trước khi mở allocation và gold.

Sau đối chiếu, ghi denominator tổng, số Strategy, HOLD, REVIEW_REQUIRED, từ chối, DENIED, NOT_RUN, coverage, counterexamples, abstention và false acceptance/rejection. Chấm recovery độc lập với quyết định và tách sử dụng thực tế. Chỉ khi có đủ căn cứ mới tính chi phí trên một đơn vị được tiếp nhận. Dừng khi checksum lệch, candidate bẩn, input chứa đáp án, có dữ liệu thật hoặc cần side effect ngoài quyền. Reviewer quyết định verdict và disposition của bốn finding.

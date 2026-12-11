# AMC · Gói quyết định cho Product Owner

Mỗi gói là một việc vượt quyền của vòng tự động. Vòng tự động chỉ chuẩn bị; chủ dự án quyết. Không gói nào được áp dụng trước khi chủ dự án duyệt. Danh sách dạng ngắn ở mục 10 của [sổ điều hành](AMC-AUTO-DEV-LEDGER.md).

Mỗi gói có 11 trường: vấn đề; vì sao quyền hiện tại không đủ; các phương án; phương án đề xuất; chi phí; rủi ro; phạm vi quyền cần bổ sung; tiêu chí nghiệm thu; điều kiện dừng; phương án rollback; việc tiếp tục được khi chưa duyệt. Số liệu ghi kèm nguồn; chưa đo thì ghi "chưa đo", chưa tra thì ghi "chưa tra".

| Mã | Việc cần quyết | Trạng thái |
|---|---|---|
| XD-01 | Sao lưu ngoài ổ đĩa | Đủ dữ liệu; chờ quyết |
| XD-02 | Model mạnh hơn và phần cứng | Bản nháp; chờ số đo của AD-25 và AD-35 |
| XD-03 | Pilot nghiệp vụ | Chưa lập; chờ kiểm kê bộ pilot ở AD-32 |
| XD-04 | Tích hợp marketing (đầu nối thật) | Chưa lập; chờ thiết kế và phép thử sandbox ở AD-06 đến AD-09 |
| XD-05 | Production | Chưa lập; chờ AD-16 đến AD-18 và đánh giá bảo mật độc lập |

## XD-01 · Sao lưu ngoài ổ đĩa

| Trường | Nội dung |
|---|---|
| Vấn đề | Lịch sử `main` (các commit sau `86e2d924`), bundle sao lưu, bằng chứng và log đều nằm trên ổ C: của máy phát triển. Máy chỉ có một ổ đĩa. Hỏng ổ là mất tất cả. |
| Vì sao quyền hiện tại không đủ | Quy tắc hiện hành là chỉ commit cục bộ, không push. `AGENTS.md` giao việc cập nhật `main` trên GitHub cho người bảo trì được ủy quyền. Chưa có tài khoản lưu trữ từ xa hay thiết bị ngoài nào được cấp. |
| Phương án | A. Giữ như hiện tại: chỉ bundle trên cùng ổ. B. Ổ ngoài hoặc USB: chép bundle, `evidence\` và `logs\` kèm danh sách SHA-256. C. Repo GitHub riêng tư làm remote thứ hai, chỉ đẩy `main`. D. Lưu trữ đám mây, bản nén mã hóa. |
| Phương án đề xuất | B ngay để giữ trọn lịch sử, bằng chứng và log; C thêm cho lịch sử mã khi chủ dự án sẵn sàng; D chưa cần. |
| Chi phí | A: 0. B: một thiết bị ngoài, chủ dự án mua; giá chưa tra. C: 0 nếu repo riêng tư nằm trong hạn mức tài khoản; hạn mức chưa xác minh. D: chưa tra. |
| Rủi ro | B: quên chép, thiết bị hỏng; chép nhém `lab\auto.env`. C: đẩy nhầm tham chiếu khác hoặc tệp chứa bí mật; cần kiểm định lại fingerprint của đúng cây đó. D: dữ liệu rời máy, phụ thuộc nhà cung cấp. |
| Phạm vi quyền cần bổ sung | B: cho phép chép vào một đường dẫn ổ ngoài do chủ dự án chỉ định. C: chấp nhận đẩy `main` tới một remote có tên; không đẩy tham chiếu khác. D: tài khoản và chi tiêu. |
| Tiêu chí nghiệm thu | Phục hồi từ bản ngoài ổ đĩa ra thư mục trống cho đúng commit trong `HEAD.txt`; danh sách SHA-256 khớp; phép thử được ghi ở lưu trữ phần A. |
| Điều kiện dừng | Dừng nếu tệp nào chứa bí mật hay dữ liệu cá nhân; nếu thiết bị không đủ chỗ; nếu lệnh push có mang tham chiếu ngoài `main`. |
| Rollback | Xóa thư mục đã chép hoặc repo từ xa; bản sao làm việc và bundle cục bộ không đổi. |
| Việc tiếp tục được khi chưa duyệt | Bundle cục bộ sau mỗi commit; phép thử phục hồi theo [`AMC-AUTO-DEV-BACKUP.md`](AMC-AUTO-DEV-BACKUP.md); mọi kết quả cần giữ được ghi ra tệp ở `evidence\`. |

## XD-02 · Model mạnh hơn và phần cứng

| Trường | Nội dung |
|---|---|
| Vấn đề | Model đang ghim là Qwen2.5-0.5B, chỉ để trình diễn. Repo đã đo: hai agent chuyên môn chấm mù cho 0/8 bản của 0.5B dùng được ngay, bản tất định 2/8 ([`c3-product-v2/RESULTS.md`](evaluation/c3-product-v2/RESULTS.md)); phần đánh giá tham khảo của AI thấy 0/10 brief có bản nhận dùng được ([`C3-QUALITY-RESULTS.md`](evaluation/C3-QUALITY-RESULTS.md)). Chưa có phiếu của người làm Marketing. Với model này, năng lực chuyên môn của các vai trò AI không thể đạt chất lượng nghề nghiệp. |
| Vì sao quyền hiện tại không đủ | Giới hạn cứng số 5 của sổ: chỉ dùng trọng số đã ghim, không tự tải trọng số khác, không cài phần mềm, không khóa API mới, không dịch vụ trả phí. Chi tiêu và dữ liệu rời máy thuộc chủ dự án. |
| Phương án | A. Giữ 0.5B: phí 0, chỉ chứng minh được kỹ thuật. B. Model 7B chạy cục bộ trên máy này. C. Model lớn hơn (14B trở lên) trên máy này. D. Model qua API, chỉ dùng cho đánh giá với brief tổng hợp. E. Thuê máy GPU cho các đợt benchmark. F. Kết hợp: model cục bộ cho hồi quy, API cho đánh giá chất lượng. |
| Phương án đề xuất | Bước đầu là B, vì không mất phí và dữ liệu không rời máy; quyết định sau khi có số đo của AD-25 và AD-35. C không khả thi trên máy này. D, E, F chỉ cân nhắc khi B vẫn không đủ. |
| Chi phí | A, B: phí nhà cung cấp 0; B cần khoảng 4,7 GB đĩa cho trọng số. D, E: chưa tra giá; AD-36 bổ sung. |
| Rủi ro | B: máy chỉ còn 16,6 GB đĩa trống và 15,8 GB RAM; chạy song song PostgreSQL và model có thể chật. Repo đã ghi trường hợp bản 7B gọi sản phẩm là "chất lượng cao", "giá tốt" mà nguồn không xác nhận ([`RESULTS.md`](evaluation/c3-product-v2/RESULTS.md)): model mạnh hơn vẫn sinh khẳng định thiếu căn cứ. D: dữ liệu rời máy, phát sinh phí theo token. |
| Phạm vi quyền cần bổ sung | B: cho phép tải trọng số Qwen2.5-7B-Instruct Q4_K_M theo revision và digest đã ghi trong [`C3_STRONGER_ROLE.md`](evaluation/C3_STRONGER_ROLE.md) (giấy phép Apache-2.0); nếu dùng GPU thì thêm một image llama.cpp khác image đang ghim. D: khóa API và ngân sách theo token. E: ngân sách thuê máy. |
| Tiêu chí nghiệm thu | Chạy benchmark theo 21 tiêu chí trên bộ holdout đã có; so với 0.5B và với baseline tất định trên cùng brief; ghi token, độ trễ, RAM đỉnh, lỗi điển hình có trích dẫn. Không kết luận từ một lần chạy. |
| Điều kiện dừng | Dừng nếu đĩa còn dưới 10 GB, nếu RAM không đủ ở context 8 192 token, nếu digest trọng số không khớp. |
| Rollback | Quay về trọng số và image đã ghim trong `scripts/fetch_workforce_model.py` và `compose.yaml`; xóa trọng số mới. |
| Việc tiếp tục được khi chưa duyệt | Đo độ ổn định của 0.5B (AD-25); kiểm kê dụng cụ đánh giá có sẵn và thiết kế benchmark (AD-34); chạy benchmark với 0.5B (AD-35); hoàn tất gói này (AD-36). |

## Số đo máy phát triển

Đo ngày 11/12/2026 lúc 10:50.

| Thành phần | Giá trị |
|---|---|
| GPU | NVIDIA GeForce GTX 1660 SUPER, 6 144 MiB |
| CPU | Intel Core i5-13400F, 10 nhân, 16 luồng |
| RAM | 15,8 GB |
| Ổ đĩa | Một ổ C:, 475,9 GB, còn 16,6 GB trống |
| Image máy chủ mô hình đang ghim | `ghcr.io/ggml-org/llama.cpp:server` theo digest trong `compose.yaml`; chưa kiểm build này có dùng GPU không |

## Tài liệu trong repo đã có về chủ đề này

- [`C3_STRONGER_ROLE.md`](evaluation/C3_STRONGER_ROLE.md): phép so 7B với 0.5B trên cùng brief; ngân sách 4,7 GB trọng số, 448 MiB KV cache, 3 GiB bộ nhớ làm việc; trần 9 GiB cho máy chủ mô hình.
- [`research/C3-QUALITY-AND-REVIEWER-CAPACITY.md`](research/C3-QUALITY-AND-REVIEWER-CAPACITY.md): hai ứng viên Qwen2.5-7B-Instruct GGUF và Gemma 4 E4B; cả hai mới là giả thuyết cho máy đủ RAM, chưa chạy cục bộ.
- [`C3-LOCAL-RESOURCES.md`](evaluation/C3-LOCAL-RESOURCES.md): điều cần xác minh trước khi đánh giá ứng viên; khuyến nghị giữ 0.5B cho kiểm chứng kỹ thuật.

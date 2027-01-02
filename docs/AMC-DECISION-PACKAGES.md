# AMC · Gói quyết định cho Product Owner

Mỗi gói là một việc vượt quyền của vòng tự động. Vòng tự động chỉ chuẩn bị; chủ dự án quyết. Không gói nào được áp dụng trước khi chủ dự án duyệt. Danh sách dạng ngắn ở mục 10 của [sổ điều hành](AMC-AUTO-DEV-LEDGER.md).

Mỗi gói có 11 trường: vấn đề; vì sao quyền hiện tại không đủ; các phương án; phương án đề xuất; chi phí; rủi ro; phạm vi quyền cần bổ sung; tiêu chí nghiệm thu; điều kiện dừng; phương án rollback; việc tiếp tục được khi chưa duyệt. Số liệu ghi kèm nguồn; chưa đo thì ghi "chưa đo", chưa tra thì ghi "chưa tra".

| Mã | Việc cần quyết | Trạng thái |
|---|---|---|
| XD-01 | Sao lưu ngoài ổ đĩa | Đủ dữ liệu; chờ quyết |
| XD-02 | Model mạnh hơn và phần cứng | Đủ số đo nền và giá của Anthropic, OpenAI, RunPod, Gemini (tra ngày 11/12/2026; AD-36 đóng ở mức L2); chờ chủ dự án quyết định |
| XD-03 | Pilot nghiệp vụ | [XD-03](#xd-03--pilot-nghiệp-vụ-wf-06-tại-quầy) · Đã kiểm kê, chờ quyết định |
| XD-04 | Tích hợp marketing (đầu nối thật) | Chưa lập; chờ thiết kế và phép thử sandbox ở AD-06 đến AD-09 |
| XD-05 | Production | Chưa lập; chờ AD-16 đến AD-18 và đánh giá bảo mật độc lập |
| XD-06 | Nâng bản ghim có bản vá bảo mật; khóa gói bằng mã băm | Đủ dữ liệu; chờ quyết |
| XD-07 | Kho GitHub đang công khai, có khóa của lab | Đủ dữ liệu; chờ quyết, nên làm sớm |
| XD-08 | Điều phối nhiều đội, quyền Git và CI cho V2.0 | MS147 đã áp dụng quy chế trong repo. Quyền Git từ xa và CI cần xác minh riêng |
| XD-09 | Tạm ngưng một tổ chức | **Đã quyết ngày 02/01/2027: phương án A.** Ghi «chưa áp dụng»; làm B trước khi nhận tổ chức bên ngoài đầu tiên |
| XD-10 | Sao lưu dữ liệu sản phẩm, thời hạn giữ và người ký mở lại (R71-01) | Đủ số đo lab; chờ quyết. Phục hồi vẫn bị khóa |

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
| Vấn đề | Model đang ghim là Qwen2.5-0.5B, chỉ để trình diễn. Repo đã đo: hai agent chuyên môn chấm mù cho 0/8 bản của 0.5B dùng được ngay, bản tất định 2/8 ([`c3-product-v2/RESULTS.md`](evaluation/c3-product-v2/RESULTS.md)); phần đánh giá tham khảo của AI thấy 0/10 brief có bản nhận dùng được ([`C3-QUALITY-RESULTS.md`](evaluation/C3-QUALITY-RESULTS.md)). Chưa có phiếu của người làm Marketing. Đo trên 8 brief WF-03 (AD-35): 24/24 bản đầu phải sửa ở cả hai trạng thái máy chủ. Với model này, năng lực chuyên môn của các vai trò AI không thể đạt chất lượng nghề nghiệp. |
| Vì sao quyền hiện tại không đủ | Giới hạn cứng số 5 của sổ: chỉ dùng trọng số đã ghim, không tự tải trọng số khác, không cài phần mềm, không khóa API mới, không dịch vụ trả phí. Chi tiêu và dữ liệu rời máy thuộc chủ dự án. |
| Phương án | A. Giữ 0.5B: phí 0, chỉ chứng minh được kỹ thuật. B. Model 7B chạy cục bộ trên máy này. C. Model lớn hơn (14B trở lên) trên máy này. D. Model qua API, chỉ dùng cho đánh giá với brief tổng hợp. E. Thuê máy GPU cho các đợt benchmark. F. Kết hợp: model cục bộ cho hồi quy, API cho đánh giá chất lượng. |
| Phương án đề xuất | Bước đầu là B, vì không mất phí và dữ liệu không rời máy; quyết định sau khi có số đo của AD-25 và AD-35. Số đo đã có: với model hiện tại 24/24 bản đầu phải sửa; chi phí theo token của phương án D không là trở ngại (đến 0,0209 USD một lần chạy với model đắt nhất trong trường «Chi phí»), thứ cần quyết là khóa API, ngân sách và dữ liệu rời máy. Đề xuất của vòng tự động, chưa quyết: giữ B làm bước đầu; nếu B vẫn không đủ thì cân nhắc D chỉ với brief tổng hợp. C không khả thi trên máy này. D, E, F chỉ cân nhắc khi B vẫn không đủ. |
| Chi phí | Tra ngày 11/12/2026 ở trang chính thức, giá công bố chưa kể thuế. Cỡ chi phí tính từ token đo của model 0,5B (khoảng 2 505 token vào, 336 token ra mỗi lần chạy WF-03); model khác đếm token khác nhau nên đây là cỡ, không phải hóa đơn. A, B: phí nhà cung cấp 0. B: Qwen2.5-7B-Instruct Q4_K_M ở revision đã ghim gồm hai phân đoạn, tổng 4 683 073 632 byte (4,68 GB), giấy phép Apache-2.0; đĩa còn khoảng 24,2 GB sau khi tải. C: Qwen2.5-14B-Instruct Q4_K_M gồm ba phân đoạn, tổng 8 988 110 496 byte (8,99 GB); đĩa còn khoảng 19,9 GB, vẫn trên mức 10 GB của điều kiện dừng. D, mỗi lần chạy, USD: OpenAI GPT-6 Luna, nhóm in thứ hai: 0,0002; OpenAI GPT-6 Luna, nhóm in thứ nhất: 0,0004; Gemini 3.5 Flash-Lite: 0,0016; Gemini 3.8 Flash đến 31/12/2026: 0,0031; Gemini 3.8 Flash từ 01/01/2027: 0,0063; Anthropic Haiku 4.5: 0,0042; Anthropic Sonnet 4.5: 0,0126; Anthropic Opus 4.5: 0,0209; Anthropic Sonnet 5.5: 0,0084; Anthropic Opus 5.5: 0,0168; mỗi 1 000 lần chạy, USD: OpenAI GPT-6 Luna, nhóm in thứ hai: 0,21; OpenAI GPT-6 Luna, nhóm in thứ nhất: 0,42; Gemini 3.5 Flash-Lite: 1,59; Gemini 3.8 Flash đến 31/12/2026: 3,14; Gemini 3.8 Flash từ 01/01/2027: 6,28; Anthropic Haiku 4.5: 4,19; Anthropic Sonnet 4.5: 12,56; Anthropic Opus 4.5: 20,94; Anthropic Sonnet 5.5: 8,38; Anthropic Opus 5.5: 16,75. E: thuê theo giờ theo trang RunPod, USD một giờ: RTX A5000 0,27, RTX 3090 0,50, RTX 4090 0,89 (đều 24 GB VRAM); chưa kể lưu trữ và truyền dữ liệu; thời gian chạy một đợt benchmark chưa đo. F: cộng theo phần dùng. Chưa tra: giá mua phần cứng mới (không nằm trong sáu phương án). Giá Gemini ở trên là giá in trên trang; trang ghi giá khác từ 01/01/2027 ở một số model. Nguồn và số trích ở bảng giá dưới đây và ở lưu trữ phần C; bản lưu trang ở `$W/evidence/AD-36/web/`. |
| Rủi ro | B: máy còn khoảng 24,2 GB đĩa trống sau khi tải trọng số 4,68 GB (đo lại ngày 11/12/2026 lúc 23:22: 28,9 GB trống; lần đo lúc 10:50 ghi 16,6 GB) và 15,8 GB RAM; chạy song song PostgreSQL và model có thể chật. Repo đã ghi trường hợp bản 7B gọi sản phẩm là "chất lượng cao", "giá tốt" mà nguồn không xác nhận ([`RESULTS.md`](evaluation/c3-product-v2/RESULTS.md)): model mạnh hơn vẫn sinh khẳng định thiếu căn cứ. D: dữ liệu rời máy, phát sinh phí theo token. |
| Phạm vi quyền cần bổ sung | B: cho phép tải trọng số Qwen2.5-7B-Instruct Q4_K_M theo revision và digest đã ghi trong [`C3_STRONGER_ROLE.md`](evaluation/C3_STRONGER_ROLE.md) (giấy phép Apache-2.0); nếu dùng GPU thì thêm một image llama.cpp khác image đang ghim. D: khóa API và ngân sách theo token (cỡ chi phí ở trường «Chi phí»). E: ngân sách thuê máy. |
| Tiêu chí nghiệm thu | Chạy benchmark theo 21 tiêu chí trên bộ holdout đã có; so với 0.5B và với baseline tất định trên cùng brief; ghi token, độ trễ, RAM đỉnh, lỗi điển hình có trích dẫn. Không kết luận từ một lần chạy. Đo một lần thứ tự trường (AD-51) với model được chọn: cùng yêu cầu, thứ tự đang dùng so với thứ tự do người viết kỹ năng đặt, không dùng brief holdout. Chỉ đổi khi: không thêm bản sai định dạng; không có giá hoặc điều kiện sai hay thiếu; số chỗ phải sửa giảm nhiều hơn mức dao động giữa các lần đo; và người làm Marketing đọc từng cặp mà không biết thứ tự cũng chọn bản đó. Đổi thứ tự làm mọi bản nháp đổi nên phải đi qua một bản phát hành. |
| Điều kiện dừng | Dừng nếu đĩa còn dưới 10 GB, nếu RAM không đủ ở context 8 192 token, nếu digest trọng số không khớp. |
| Rollback | Quay về trọng số và image đã ghim trong `scripts/fetch_workforce_model.py` và `compose.yaml`; xóa trọng số mới. |
| Việc tiếp tục được khi chưa duyệt | Đo độ ổn định của 0.5B (AD-25); kiểm kê dụng cụ đánh giá có sẵn và thiết kế benchmark (AD-34); chạy benchmark với 0.5B (AD-35); hoàn tất gói này (AD-36). |

**Bảng giá đã tra · ngày 11/12/2026, trang tải về lúc 23:49 giờ địa phương; bản lưu ở `$W/evidence/AD-36/web/`, mã băm của sáu trang đầu trong `extract.json`.**

| Nguồn | Nội dung | Giá đọc được | Ghi chú |
|---|---|---|---|
| [anthropic.com/pricing](https://www.anthropic.com/pricing) | Anthropic API, USD mỗi 1M token (đọc cache, ghi cache, vào, ra) | Haiku 4.5: 0.10, 1.25, 1, 5; Sonnet 4.5: 0.30, 3.75, 3, 15; Opus 4.5: 0.50, 6.25, 5, 25; Sonnet 5.5: 0.10, 2.50, 2, 10; Opus 5.5: 0.20, 5, 4, 20 | Tên model đứng ngay trước bốn ô giá; ba model cũ khớp giá công bố đã biết từ trước (không lấy từ repo); Haiku 5.5 có bảng theo kích thước prompt nên không dẫn |
| [openai.com/api/pricing](https://openai.com/api/pricing/) | OpenAI API, 4 model văn bản, mỗi model 3 nhóm giá in theo thứ tự này; USD mỗi 1M token (vào, vào từ cache, ra) | GPT-6.2 Astra: 8.00 / 0.40 / 40.00, 4.00 / 0.20 / 20.00, 8.80 / 0.44 / 44.00; GPT-6.2 Sol: 2.00 / 0.10 / 10.00, 1.00 / 0.05 / 5.00, 2.20 / 0.11 / 11.00; GPT-6.1 Terra: 1.00 / 0.05 / 5.00, 0.50 / 0.025 / 2.50, 1.10 / 0.055 / 5.50; GPT-6 Luna: 0.10 / 0.01 / 0.50, 0.05 / 0.005 / 0.25, 0.11 / 0.011 / 0.55 | Tên model ở thẻ đứng ngay trước thẻ giá; trang không ghi nhãn nhóm ở chỗ giá; tiêu đề trang khi tải: «Business Pricing \| OpenAI» |
| [runpod.io/pricing](https://www.runpod.io/pricing) | Thuê GPU theo giờ, USD | RTX A5000 0.27; RTX 3090 0.5; RTX 4090 0.89 | Loại máy (cộng đồng hay riêng) không phân biệt được trong bản trích |
| [Danh mục tệp Qwen2.5-7B-Instruct-GGUF ở revision đã ghim](https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/main?revision=bb5d59e06d9551d752d08b292a50eb208b07ab1f) | Kích thước tệp Q4_K_M | 4 683 073 632 byte | Giấy phép Apache-2.0 theo thẻ model |
| [Danh mục tệp Qwen2.5-14B-Instruct-GGUF](https://huggingface.co/api/models/Qwen/Qwen2.5-14B-Instruct-GGUF/tree/main) | Kích thước tệp Q4_K_M | 8 988 110 496 byte | Đọc ở nhánh chính lúc 23:52, chưa ghim revision; chưa có trong `C3_STRONGER_ROLE.md` |
| [ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing) | Gemini API, bậc trả tiền của tab Standard, USD mỗi 1M token | Gemini 4 Carbon: vào $4.00, ra $20.00, bậc miễn phí not available; Gemini 3.8 Flash: vào $0.75 through December 31, 2026. $1.50 starting January 1, 2027, ra $3.75 through December 31, 2026. $7.50 starting January 1, 2027, bậc miễn phí free of charge; Gemini 3.6 Flash: vào $0.75 through December 31, 2026. $1.50 starting January 1, 2027, ra $3.75 through December 31, 2026. $7.50 starting January 1, 2027, bậc miễn phí free of charge; Gemini 3.5 Flash-Lite: vào $0.30 (text / image / video / audio), ra $2.50, bậc miễn phí free of charge | Bảng nằm trong khối văn bản `noscript` của trang; trang ghi giá của một số model đổi từ 01/01/2027 |

## XD-03 · Pilot nghiệp vụ WF-06 tại quầy

**MS200 · AD-32 · Chờ chủ dự án quyết định.** H801 giữ `WORK_ORDER_PENDING`. Chưa cấp quyền tham gia, dùng dữ liệu hay chi tiền. Production và Commercial GA vẫn NO-GO.

| Trường | Nội dung |
|---|---|
| Vấn đề | Sales cần đối chiếu mẫu H801 và giải thích một thùng tại quầy. [Kiểm kê AD-32](PILOT-WF06.md#kiểm-kê) xác nhận có phiếu chấm 10 mục và mẫu chi phí 06. Bộ 00–05 đã tìm thấy thuộc WF-03. Chưa xác minh được bộ riêng đã duyệt cho H801. |
| Vì sao quyền hiện tại không đủ | [Phần K](AMC-MASTER-INSTRUCTIONS.md#k-kiểm-thử-đánh-giá-ai-và-nghiệm-thu) giới hạn ở lab, tối đa L3. Vòng tự động không thể giao việc cho người dùng, cấp quyền nguồn hay ký nhận thay nghiệp vụ. |
| Phương án | A. Tiếp tục diễn tập. B. Xét một ca H801 với một bản hướng dẫn WF-06 và đối chứng thủ công. C. Xét nhiều ngành sau khi có kết quả ca đầu. |
| Phương án đề xuất | Giữ A. Chỉ chuyển sang B khi có lệnh riêng đã duyệt. Chủ nghiệp vụ xác nhận nhu cầu, sản phẩm và lô, ca làm, hành động của Sales, người nhận và người nghiệm thu. |
| Chi phí | [Đề xuất lịch sử AMC-MWU-FIRST](AMC-ROADMAP.md#danh-sách-ưu-tiên-lịch-sử-trước-ms147) nêu trần cộng gộp 90 phút và 600.000 VND. Đơn giá và hai trần chờ duyệt. Công, chi phí thực và mức tiết kiệm chưa đo. |
| Rủi ro | Dùng sai lô hoặc nguồn hết hiệu lực, lộ dữ liệu, nhận nhầm bản, bỏ sót công kiểm nguồn và các lần sửa. |
| Phạm vi quyền cần bổ sung | Chủ dự án duyệt người, dữ liệu, hạn và ngân sách. Chủ nguồn P1 duyệt phiên bản và quyền dùng. Chủ nghiệp vụ duyệt phạm vi. Ba người cùng xác nhận một bản lệnh, độc lập với người lập, QA và Sales. Lưu đồng ý tham gia và chứng từ ngoài Git. |
| Tiêu chí nghiệm thu | Hoàn tất [phiếu 00–06](PILOT-WF06.md#phiếu-chuẩn-bị-0006). QA độc lập chấm đủ 10 mục, không còn lỗi chặn. Sales xác nhận đã dùng và người có thẩm quyền ký nhận đúng bản QA duyệt. RevOps đối chiếu phí từng bản với chứng từ và bảng 06. Lấy phút thủ công trừ tổng phút làm mọi lần thử, giữ số âm và ghi chờ riêng. |
| Điều kiện dừng | Thiếu hoặc hết quyền, hết hạn, hết trần công hoặc tiền, dự toán vượt số dư, sai nguồn, lệch bản, lỗi chặn hoặc thiếu căn cứ chi phí. Đổi phạm vi hay trần phải trình duyệt lại. |
| Rollback | Ngừng bàn giao, thu hồi bản thử và quyền tạm, quay về quy trình thủ công. Giữ lịch sử, lỗi và chi phí đã phát sinh để đối soát. |
| Việc tiếp tục được khi chưa duyệt | Diễn tập với dữ liệu giả, thử tráo mã chứng từ khi tổng tiền không đổi và chuẩn bị đối chứng cùng loại việc cho từng ngành. |

## XD-06 · Nâng bản ghim có bản vá bảo mật và khóa gói bằng mã băm

| Trường | Nội dung |
|---|---|
| Vấn đề | PostgreSQL ghim 16.6 ở `compose.yaml` và `engineering/identity-lab`, còn CI và lab dùng thẻ trôi `16-alpine`; 16.16 vá CVE-2026-120154 và CVE-2026-14666, hai lỗi chạm lớp tách khách hàng ([trang bảo mật](https://www.postgresql.org/support/security/16/)). Starlette 1.10.0 có thông báo ngày 18 và 19/12/2026 ([danh sách](https://github.com/Kludex/starlette/security/advisories)), vá ở 1.11.2. SQLAlchemy 2.0.58 có một thông báo mức cao, vá ở 2.0.59. Pillow 13.0.0 có một thông báo mức vừa. Dockerfile cài gói theo phiên bản, không kiểm mã băm. |
| Vì sao quyền hiện tại không đủ | Lời gọi chuẩn không cho vòng tự động tải gói, image hay phần mềm. |
| Phương án | A. Giữ nguyên. B. Chỉ nâng PostgreSQL. C. Nâng PostgreSQL, Starlette, SQLAlchemy, Pillow trong một lần phát hành, cùng lúc thêm tệp khóa có mã băm và ghim GitHub Actions theo commit. |
| Phương án đề xuất | C. PostgreSQL trước, dùng lại digest 16.16 đã có ở `engineering/ops-cloud/launch.py`. |
| Chi phí | Không tốn tiền. Một lượt làm việc: sao lưu, khởi động lại cơ sở dữ liệu lab, chạy lại hai bộ phép thử, ghi fingerprint mới. |
| Rủi ro | Một số chỉ mục có thể cần REINDEX theo ghi chú phát hành; bản Starlette mới chưa đầy một tuần tuổi ở ngày lập gói; phê duyệt gắn với fingerprint cũ phải làm lại. |
| Phạm vi quyền cần bổ sung | Tải đúng các gói và image có tên và phiên bản ở trên từ PyPI và Docker Hub; tạo lại container `amc-auto-pg` từ image mới sau khi sao lưu. |
| Tiêu chí nghiệm thu | Bộ mặc định và lab đạt với 0 lỗi; `scripts/sbom.py` không còn cảnh báo cho các gói đã nâng; phục hồi bản sao lưu vào PostgreSQL 16.16 thành công. |
| Điều kiện dừng | Dừng nếu mã băm không khớp, nếu phục hồi không đủ dòng, hoặc nếu một phép thử âm đổi kết quả. |
| Rollback | Quay về bản ghim cũ và bản sao lưu cơ sở dữ liệu; hoàn nguyên commit. |
| Việc tiếp tục được khi chưa duyệt | `scripts/sbom.py` tiếp tục báo các cảnh báo đã biết; mọi mã mới chạy với bản ghim hiện tại. |

## XD-07 · Kho GitHub đang công khai, có khóa của lab

| Trường | Nội dung |
|---|---|
| Vấn đề | Gói bàn giao được đưa lên kho theo quyết định của chủ dự án và có khóa của lab, như README đã ghi. Ngày 25/12/2026 kho mở được mà không cần đăng nhập, nên người ngoài cũng đọc được. |
| Vì sao quyền hiện tại không đủ | Quyền hiển thị của kho và việc đổi khóa thuộc chủ dự án. |
| Phương án | A. Giữ nguyên. B. Chuyển kho sang riêng tư. C. Chuyển sang riêng tư và đổi toàn bộ khóa của lab. D. Như C, thêm viết lại lịch sử Git để bỏ tệp. |
| Phương án đề xuất | C. Đổi khóa làm bản đã lộ hết tác dụng, nên không cần viết lại lịch sử. |
| Chi phí | Không tốn tiền. Chuyển kho là một thao tác trên trang cài đặt của GitHub; đổi khóa là một lượt ngắn. |
| Rủi ro | Không làm: ai đã tải tệp vẫn dùng được khóa khi chạm tới lab. Có làm: phiên đăng nhập và mã đã ký bằng khóa cũ trong lab hết hiệu lực; người đang xem kho công khai mất quyền xem. |
| Phạm vi quyền cần bổ sung | Chủ dự án tự chuyển kho sang riêng tư; cho phép vòng tự động đổi mật khẩu và khóa của lab trên máy phát triển. |
| Tiêu chí nghiệm thu | Mở kho không đăng nhập nhận 404; khóa cũ bị cơ sở dữ liệu lab từ chối; bộ lab đạt với khóa mới. |
| Điều kiện dừng | Dừng nếu lab không khởi động được với khóa mới. |
| Rollback | Khóa mới hỏng thì đặt lại một khóa mới khác; không quay về khóa đã lộ. |
| Việc tiếp tục được khi chưa duyệt | Mỗi lần đẩy đều quét bí mật; không tệp khóa nào khác được thêm vào kho. |

## XD-08 · V2.0, tích hợp nhiều đội và quyền cập nhật remote

**Kết luận MS147.** Chủ dự án chỉ thị chuyển hướng dẫn và cơ chế trong repo sang V2.0 ngày 27/12/2026. Thực thi phối hợp cục bộ có khóa. Bảng dưới lưu đề xuất đầu vào. Lời gọi trong repo là nguồn cho bộ gọi, chưa xác minh cấu hình bộ gọi thực tế. Không cấp quyền quản trị Git, push, chạy CI phát sinh phí hoặc triển khai. Xem [quy chế có hiệu lực](AMC-AUTO-DEV-INSTRUCTIONS.md).

| Trường | Nội dung |
|---|---|
| Vấn đề | Chỉ thị 27/12/2026 §16 đặt đích nhiều đội và main từ xa sau chuyển đổi hợp lệ. Hôm nay áp dụng giới hạn của sổ §3. |
| Vì sao quyền hiện tại không đủ | Lời gọi, bản lưu, quy chế và Master Instructions được bảo vệ. RUN.lock giữ một lượt ghi. Thao tác Git từ xa, tạo nhánh và merge đều bị chặn trong cơ chế hiện hành. |
| Phương án | Duy trì một người ghi và nhiều người đọc. Hoặc từng nhóm làm tại vùng tách biệt rồi một người tích hợp. Hoặc cấp quyền ghi chung cùng cây, có rủi ro ghi đè nên loại. |
| Phương án đề xuất | Theo G-18 ở lưu trữ, chủ dự án cập nhật đồng bộ quy chế và lời gọi. Thử cách ly nội bộ trước. Xét duyệt quyền cập nhật từ xa riêng sau khi thử phục hồi và kiểm CI. |
| Chi phí | Chưa đo phút Actions và dung lượng lưu. Có bước tải mô hình và dựng container ở .github/workflows/ci.yml. Không cấp mặc định quyền dùng ngân sách. |
| Rủi ro | Lộ dữ liệu trong lịch sử, trộn kết quả lab, đè mã, tác dụng phụ CI, công việc dở của lượt 145. Đối chiếu XD-07 và SHA thực tế trước khi công bố. |
| Phạm vi quyền cần bổ sung | Ghi danh người tích hợp, repo và nhánh được phép, loại thao tác, giới hạn thời gian và ngân sách. Cấp quyền theo đợt, chỉ cấp ghi từ xa sau phê duyệt riêng. Cấm force push, xóa lịch sử, tự duyệt và tự phát hành. |
| Tiêu chí nghiệm thu | Thử hai nhóm xung đột cùng tệp, mất khóa, test lỗi, remote đổi SHA và phục hồi bundle. Tất cả tình huống phải dừng an toàn. Đợt hợp lệ có kiểm độc lập, sàn test, quét lịch sử, runtime, giấy phép, CI đã định ngân sách và SHA đích xác minh được. |
| Điều kiện dừng | Sai repo hoặc chủ sở hữu, quyền không rõ, khóa không hợp lệ, có bí mật, rủi ro mất dữ liệu, vượt trần hoặc không kiểm chứng được kết quả. |
| Rollback | Trước khi cập nhật, giữ nguyên main và chứng cứ từng đội. Sau khi tích hợp, chỉ hoàn nguyên bằng commit đã duyệt đúng thẩm quyền. Thu quyền tạm, dùng lại cơ chế một người ghi. |
| Việc tiếp tục được khi chưa duyệt | Nghiên cứu, phản biện và đọc song song. Một người có khóa tiếp tục AD-13, kiểm thử và backup main cục bộ. |

## XD-09 · Tạm ngưng một tổ chức (AD-52)

Đọc mã tại `cb3cdda4`. Chưa có dòng mã nào được viết cho gói này. «Tổ chức» là một không gian làm việc riêng, trong mã gọi là tenant.

**Quyết định của chủ dự án, ngày 02/01/2027: làm theo đề xuất.** Chọn phương án A. Trạng thái tạm ngưng «chưa áp dụng» khi sản phẩm chỉ phục vụ phòng marketing của chủ dự án. Điều kiện mở lại: phương án B phải xong và đạt hết danh sách phép thử bên dưới trước khi nhận tổ chức bên ngoài đầu tiên. Cổng phát hành cho bên ngoài vẫn chưa đạt. Khi làm B, việc thêm vai trò vận hành và migration cần được giao riêng.

**Câu hỏi đã đặt ra.** Đã cần khả năng tạm ngưng một tổ chức chưa? Nếu có: ai được tạm ngưng, ai được mở lại, và trong lúc đó chủ tổ chức có được xem và xuất dữ liệu của mình không?

| Trường | Nội dung |
|---|---|
| Vấn đề | Danh sách phép thử âm bắt buộc, dòng 6, đòi «tổ chức bị tạm ngưng» phải bị từ chối mọi thao tác. Sản phẩm chưa có trạng thái này: bảng tổ chức chỉ có mã, tên, chế độ và ngày tạo (`app/models.py:37`). Muốn dừng một tổ chức hôm nay chỉ có cách bỏ từng thành viên và từng thiết bị. Cách đó không dừng được bộ nhận webhook và khó mở lại đúng như cũ. |
| Vì sao quyền hiện tại không đủ | Đây là quyết định kinh doanh: ai có quyền chặn công việc của một tổ chức, vì lý do gì, dữ liệu của họ ra sao. Nó cũng cần thêm một vai trò vận hành đứng trên các tổ chức. Sản phẩm chưa có vai trò đó, và vòng tự động không tự tạo quyền mới. |
| Phương án | **A. Ghi «chưa áp dụng».** Không đổi mã. Dòng 6 giữ phần còn thiếu, cổng phát hành cho bên ngoài vẫn mở. Làm B trước khi nhận tổ chức bên ngoài đầu tiên.<br>**B. Thêm trạng thái tạm ngưng, chủ tổ chức còn xem và xuất được.** Mọi lệnh ghi bị từ chối. Thành viên khác không vào được. Chủ sở hữu chỉ xem và xuất.<br>**C. Khóa hoàn toàn.** Không ai đọc hay ghi, kể cả chủ sở hữu. Muốn lấy dữ liệu phải nhờ người vận hành. |
| Phương án đề xuất | **A bây giờ, B trước khi nhận tổ chức bên ngoài đầu tiên.** Hiện sản phẩm phục vụ phòng marketing của chính chủ dự án, chưa có ai để tạm ngưng. Làm sớm là sửa cổng quyền chung của toàn hệ thống mà chưa ai dùng. Không chọn C vì người dùng mất đường lấy dữ liệu của chính họ.<br>Khi làm B, đề xuất: người vận hành nền tảng tạm ngưng và mở lại, bắt buộc ghi lý do; người mở lại khác người tạm ngưng; chủ tổ chức không tự mở lại được. |
| Chi phí | A: không. B: không tốn tiền mua ngoài; cần một migration, sửa các điểm ở bảng dưới và một bộ phép thử trên cả hai cơ sở dữ liệu. Thời gian làm chưa đo. |
| Rủi ro | A: nếu quên điều kiện, tổ chức bên ngoài vào mà không có cách dừng khẩn cấp. Chặn bằng cách để cổng này mở trong báo cáo phát hành.<br>B: sót một đường đi vòng thì tổ chức «đã ngưng» vẫn chạy việc hoặc tốn tiền; khóa nhầm thì cả tổ chức dừng việc; một người thuộc hai tổ chức có thể bị đăng xuất oan nếu thu hồi phiên. |
| Phạm vi quyền cần bổ sung | A: chủ dự án đồng ý ghi «chưa áp dụng» kèm điều kiện mở lại. B: cho phép thêm vai trò người vận hành nền tảng, một migration trên lab, và sửa hàm quyền dùng chung trong cơ sở dữ liệu. |
| Tiêu chí nghiệm thu | A: dòng 6 có dòng bổ sung ghi quyết định, ngày và điều kiện mở lại; báo cáo phát hành vẫn ghi cổng này chưa đạt. B: đạt hết danh sách phép thử bên dưới trên SQLite và PostgreSQL. |
| Điều kiện dừng | Dừng B nếu còn một đường ghi không kiểm trạng thái, nếu phải nới một chính sách theo dòng đang có, hoặc nếu phải sửa tệp đóng băng mà chưa kiểm định lại. |
| Rollback | A: không có gì để lùi. B: mở lại mọi tổ chức trước, rồi hoàn nguyên mã; cột và lịch sử tạm ngưng giữ nguyên, không xóa. Migration chỉ thêm, nên mã cũ vẫn chạy. |
| Việc tiếp tục được khi chưa duyệt | Mọi việc khác. Các phần còn lại của dòng 6 đã có phép thử: thiết bị bị thu hồi, ngân sách bằng không, duyệt hết hạn. |

### Nếu chọn B: cái gì bị từ chối, cái gì còn chạy

| Phần | Khi tạm ngưng | Chỗ phải sửa |
|---|---|---|
| Thao tác ghi của nhân viên | Từ chối bằng cùng câu trả lời 404 như người ngoài | `require_tenant` ở `app/security.py:93`. Đếm được 442 đường gọi; 416 đường mang mã tổ chức và cần đăng nhập, gồm 234 ghi và 182 đọc. |
| Xem và xuất | Chỉ chủ sở hữu, chỉ đọc. Cần rà riêng các đường đọc có ghi nhật ký hoặc đòi quyền quản trị | Cùng hàm trên và `amc_acl.member_role` ở `migrations/002_client_isolation.sql:24`. |
| Khách của tổ chức | Không vào được cổng khách và liên kết đã chia sẻ | `amc_acl.client_scope` ở `migrations/002_client_isolation.sql:30`. |
| Chính sách theo dòng của PostgreSQL | Phải chặn cả khi bỏ qua API | `member_role(` xuất hiện 184 lần trong 35 tệp migration, nên sửa một hàm là tới phần lớn. Còn 34 chỗ đọc thẳng bảng thành viên phải rà tay. |
| Mã đọc thẳng bảng thành viên | Phải kiểm thêm trạng thái | `app/delivery.py:207`, `app/delivery.py:355`, `app/change_points.py:190`, `app/account_owner.py:81`, `app/knowledge_target.py:48`, `app/weekly_report.py:113`. |
| Lời mời | Không gửi và không nhận được lời mời mới | `app/recipients.py:152`, `app/recipients.py:231`. |
| Phiên đăng nhập | **Không thu hồi.** Phiên thuộc về người, một người có thể ở nhiều tổ chức. Tổ chức bị ngưng vẫn hiện trong danh sách, kèm nhãn | Danh sách ở `app/main.py:251`; phiên ở `app/session_state.py:118`. |
| Việc AI đang chờ | Không cấp lượt mới. Lượt đang chạy được kết sổ chi phí rồi bỏ kết quả | `app/workforce_worker.py:41`, `app/pool_dispatch.py:32`, `amc_ops.candidates()` bản mới nhất ở `migrations/product_guide.sql:175`. Các đường này không đi qua `require_tenant`. |
| Công cụ của tác nhân AI | Từ chối | `app/tool_broker.py:467`, xác thực riêng, không có người dùng. |
| Webhook gửi tới | Từ chối, không ghi sự kiện, trả lời để nhà cung cấp gửi lại sau. Đối chiếu khi mở lại | `accept` ở `app/webhooks.py:207`; bộ nhận không có người dùng. |
| Thanh toán | Không tạo hóa đơn, không chạy lịch nhắc. Khoản đã nhận không bị xóa | `app/billing_callbacks.py:41`, `app/billing_payments.py:608`. |
| Lưu vết | Mỗi lần tạm ngưng, mở lại có người, lý do, giờ; chỉ thêm, không sửa | Bảng mới trong migration. |

### Danh sách phép thử phải có trước khi coi B là xong

1. Mỗi đường ghi trong danh sách 234 đường trả 404 và số dòng của mọi bảng không đổi.
2. Nhân viên, người xem, khách của tổ chức bị từ chối cả đọc. Chủ sở hữu đọc và xuất được, không ghi được.
3. Truy vấn SQL trực tiếp bằng vai trò ứng dụng không ghi được dòng nào, không qua API.
4. Tạm ngưng đúng lúc một lệnh ghi đang chạy: lệnh xong trước hoặc bị từ chối, không có trạng thái nửa chừng.
5. Bộ cấp việc không chọn tổ chức bị ngưng. Lượt đang chạy không lưu được kết quả, chi phí vẫn vào sổ.
6. Webhook có chữ ký đúng không tạo sự kiện. Gửi lại sau khi mở thì ghi đúng một lần.
7. Liên kết chia sẻ, lời mời và phiên công cụ cấp trước đó đều bị từ chối.
8. Người thuộc hai tổ chức vẫn làm việc bình thường ở tổ chức còn lại, không bị đăng xuất.
9. Chủ tổ chức, quản trị của tổ chức và tổ chức khác không tạm ngưng hay mở lại được.
10. Mở lại thì đúng những quyền cũ quay về. Thiết bị và lời mời đã thu hồi trước đó không sống lại.
11. Không đọc được trạng thái thì coi như đang bị ngưng.

## XD-10 · Sao lưu dữ liệu, thời hạn giữ và người ký mở lại (R71-01)

**Hiện chưa có lịch sao lưu cơ sở dữ liệu của sản phẩm.** Repo chỉ có lệnh sao lưu một lần trước khi nâng cấp ([SERVER.md](SERVER.md)) và bản sao mã nguồn. Các con số dưới đây là đề xuất, chưa phải quy định. Thời hạn theo luật cần luật sư.

**Câu hỏi cho chủ dự án.** Bao lâu sao một lần? Giữ bản sao bao lâu? Ai ký mở lại sau phục hồi, và ai thay người đó?

| Trường | Nội dung |
|---|---|
| Vấn đề | Lab cho thấy câu trả lời thô và bản yêu cầu rời bảng hàng chờ đúng hạn, nhưng bản sao lấy trước lúc xóa vẫn giữ chúng, và phục hồi bản đó đưa chúng trở lại. Bản sao cũng không biết giá, quyền và lời từ chối nhận tin đã đổi sau lúc sao. [Số đo](evaluation/bounded-operations/RETENTION.md) |
| Vì sao quyền hiện tại không đủ | Lịch sao lưu và nơi cất thuộc hạ tầng. Thời hạn giữ là quyết định kinh doanh và pháp lý. Mở lại sau phục hồi cần người có thẩm quyền ký. Lab không có nguồn độc lập với bản sao để đối chiếu. |
| Phương án | **Nhịp sao.** A: mỗi ngày làm việc một bản sau giờ làm và một bản trước mỗi lần nâng cấp, mất nhiều nhất một ngày làm việc. B: chỉ sao trước khi nâng cấp như nay, có thể mất mọi việc từ lần đó. C: ghi liên tục để lùi về từng phút, mất ít nhất nhưng thêm một kho chứa mọi thay đổi, kể cả văn bản đã xóa.<br>**Thời hạn giữ bản sao.** 7 ngày: văn bản đã xóa hết sớm, lỗi phát hiện sau một tuần thì không còn bản để lùi. 30 ngày: lùi được lỗi phát hiện cuối tháng, văn bản và liên hệ đã rút còn nằm trong bản sao tới 30 ngày. 90 ngày: lùi xa hơn, phải bảo vệ và đối chiếu nhiều hơn. |
| Phương án đề xuất | Nhịp A, giữ 30 ngày, mỗi bản có mã hóa và một bản ngoài máy chính. Người ký là trưởng bộ phận. Người thay được nêu tên trước bằng văn bản. Người phục hồi không tự ký. Mở lại theo ba bậc ở [trang vận hành](evaluation/bounded-operations/RESTORE-OPERATOR.md). |
| Chi phí | Chỗ chứa và công chạy hằng ngày: chưa đo. Công đối chiếu sau phục hồi: chưa đo, tăng theo tuổi của bản sao. |
| Rủi ro | Bản sao lộ thì lộ cả dữ liệu đã xóa. Danh sách từ chối nhận tin nhập lại bị thiếu. Chọn nguồn đối chiếu nằm cùng máy với bản gốc thì mất cùng lúc. |
| Phạm vi quyền cần bổ sung | Nơi cất bản sao và khóa mã hóa; quyền chạy sao lưu theo lịch; tên người ký và người thay; tên người giữ danh sách từ chối nhận tin; nguồn đối chiếu độc lập do người phụ trách tri thức chọn. |
| Tiêu chí nghiệm thu | Một bản sao theo lịch được phục hồi trên hạ tầng đích. Mọi mục ở trang vận hành có người làm và bằng chứng. Ca thu hồi sau bản sao vẫn bị chặn trước lần phát việc đầu tiên. Đo được phần mất và thời gian mở lại. |
| Điều kiện dừng | Thiếu một phạm vi trong lịch sử sau bản sao, không chứng minh được cách ly, hoặc không có người ký: giữ khóa. |
| Rollback | Giữ nguyên dữ liệu cũ và bản sao gốc. Xóa cơ sở dữ liệu phục hồi thử. Đổi nhịp hoặc thời hạn không cần đổi mã. |
| Việc tiếp tục được khi chưa duyệt | Xóa văn bản quá hạn trong bảng hàng chờ, kiểm thử trong lab, mọi việc không cần phục hồi. |

## Số đo máy phát triển

Đo ngày 11/12/2026 lúc 10:50.

| Thành phần | Giá trị |
|---|---|
| GPU | NVIDIA GeForce GTX 1660 SUPER, 6 144 MiB |
| CPU | Intel Core i5-13400F, 10 nhân, 16 luồng |
| RAM | 15,8 GB |
| Ổ đĩa | Một ổ C:, 475,9 GB, còn 16,6 GB trống |
| Đo lại ngày 11/12/2026 lúc 23:22 | Còn 28,9 GB đĩa trống trên 475,9 GB; RAM 15,8 GB; cùng CPU và GPU (`$W/logs/AD-36-hardware.txt`) |
| Image máy chủ mô hình đang ghim | `ghcr.io/ggml-org/llama.cpp:server` theo digest trong `compose.yaml`; chưa kiểm build này có dùng GPU không |

## Tài liệu trong repo đã có về chủ đề này

- [`C3_STRONGER_ROLE.md`](evaluation/C3_STRONGER_ROLE.md): phép so 7B với 0.5B trên cùng brief; ngân sách 4,7 GB trọng số, 448 MiB KV cache, 3 GiB bộ nhớ làm việc; trần 9 GiB cho máy chủ mô hình.
- [`research/C3-QUALITY-AND-REVIEWER-CAPACITY.md`](research/C3-QUALITY-AND-REVIEWER-CAPACITY.md): hai ứng viên Qwen2.5-7B-Instruct GGUF và Gemma 4 E4B; cả hai mới là giả thuyết cho máy đủ RAM, chưa chạy cục bộ.
- [`C3-LOCAL-RESOURCES.md`](evaluation/C3-LOCAL-RESOURCES.md): điều cần xác minh trước khi đánh giá ứng viên; khuyến nghị giữ 0.5B cho kiểm chứng kỹ thuật.

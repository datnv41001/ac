# Nghiên cứu AD-20 và hạng mục AD-21, ngày 02/01/2027

## Kết luận (một trang)

Câu hỏi: phòng Marketing của chủ dự án ở Việt Nam cần gì tiếp theo từ AMC?

1. **Giữ hướng hiện tại: duyệt đúng bản, đúng giá, đúng điều kiện, có căn cứ.** Trên trang của MISA, Planable và HubSpot mà chúng tôi đọc, không thấy nói tới việc gắn lượt duyệt với giá, điều kiện và nguồn. Riêng việc khóa đúng bản đã duyệt thì Planable cũng có. Không thấy trên trang không có nghĩa là sản phẩm không có.
2. **Đề nghị hoãn phần gửi tin và đăng bài thật; chủ dự án quyết ở XD-04.** Mỗi sản phẩm trên đã bán ít nhất một phần việc này. Trong lúc chờ, AMC giao bản đã duyệt cho công cụ phòng đang dùng.
3. **Luật quảng cáo ảnh hưởng ngay.** Từ «nhất», «duy nhất», «số một» cần tài liệu chứng minh, và quảng cáo phải ghi tên, số, ngày của tài liệu đó. Người có ảnh hưởng phải báo là quảng cáo ngay trước và trong khi quảng cáo. Doanh nghiệp cũng bị cấm giấu việc tài trợ cho họ. AMC đã có thêm dòng nhắc cho phát ngôn (phần 4).
4. **Chưa nên đổi bộ dò từ quảng cáo.** Trong 10 câu vô hại của bộ thử, bộ từ đang dùng báo nhầm khoảng 1 câu, bộ từ thử nghiệm báo nhầm khoảng 3 câu. Nhưng bộ từ đang dùng bỏ sót 28 trên 30 câu cần căn cứ. Vì vậy «máy không cảnh báo» không có nghĩa là câu an toàn; người duyệt vẫn phải tự đọc.
5. **Về kỹ thuật, chưa thêm gì:** không thêm vai AI, bộ định tuyến mô hình, tìm theo nghĩa, gọi công cụ hoặc MCP. Điều kiện xem lại ở phần 2.
6. **Thiếu nhất là câu trả lời của chính phòng Marketing.** Chúng tôi không tìm thấy khảo sát ở Việt Nam về số vòng duyệt, báo cáo tuần hoặc cách chia việc. Trang web không phải bằng chứng về phòng của chủ dự án. Phiếu tám câu hỏi ở phần 3 mất khoảng mười phút.

**Chủ dự án cần quyết:** hai thẻ ở phần 5 (G-16, G-17) và ba gói đã có sẵn: XD-07 (G-13), XD-06 (G-12), XD-02 (G-15).

**Giới hạn:** mọi nguồn đọc ngày 02/01/2027, trừ nguồn ghi khác. Phần luật là bản đọc của AI, không phải ý kiến luật sư. «Qua tìm kiếm» nghĩa là chỉ đọc đoạn tóm tắt, chưa mở được trang gốc.

**Kiểm độc lập:** một AI khác đã mở lại nguồn của 40 nhận định: 25 đúng, 14 đúng một phần, 1 không đúng. Các chỗ chưa đúng đã được sửa trong bản này sau khi mở lại nguồn. Chưa kiểm độc lập: Getfly, Gartner, số của AWS và VCCI, Anthropic, SEA-LION, số phiên bản gói và hai bài ở phiếu 10.

## 1. Chủ đề nào đã có phiếu và nguồn

Trước lượt này, 0 trên 11 chủ đề có phiếu. Bốn chủ đề đầu chưa có nguồn ngoài nào trả lời đúng câu hỏi, riêng chủ đề 3 có một phần về luật. Bảy chủ đề sau có một phần ở [Theo dõi công nghệ](TECHNOLOGY-WATCH-2026-12-25.md).

Thời gian và nguồn lực, chung cho mọi phiếu: một lượt ngày 02/01/2027; một tác tử AI, tìm kiếm web thường, không gọi mô hình của AMC, không dịch vụ trả phí. Không đo thời gian riêng từng chủ đề. Lần sau mỗi phiếu tối đa 30 phút.

| # | Chủ đề | Mục tiêu (câu cần trả lời) | Tiêu chí | Đầu ra kiểm được |
|---|---|---|---|---|
| 1 | Nhu cầu người dùng | Việc gì làm phòng Marketing mất thời gian nhất? | Số từ khảo sát có cỡ mẫu, hoặc ghi rõ là không có | Phiếu 1, phiếu hỏi |
| 2 | Nghiệp vụ phòng và agency | Việc lặp hằng tuần là gì, ai duyệt? | Như trên | Phiếu 2 |
| 3 | Phương pháp marketing | Kênh nào trước, luật nào chạm vào bài viết? | Văn bản luật gốc | Phiếu 3, dòng nhắc trong mã |
| 4 | Sản phẩm cạnh tranh | Họ bán gì, giá bao nhiêu, AMC khác ở đâu? | Trang chính thức | Phiếu 4 |
| 5 | Kiến trúc agent | Có nên thêm vai AI? | Một nghiên cứu có phép so | Phiếu 5 |
| 6 | Context engineering | Nên đưa gì cho mô hình? | Một nguồn gốc | Phiếu 6 |
| 7 | RAG | Đã cần tìm theo nghĩa chưa? | Phép đo trên tiếng Việt | Phiếu 7 |
| 8 | Tool calling | Mô hình đang ghim gọi công cụ được không? | Phép đo trên đúng cỡ mô hình | Phiếu 8 |
| 9 | MCP | Có nên mở đầu nối MCP? | Bản đặc tả hiện hành | Phiếu 9 |
| 10 | Đánh giá mô hình | Cách đo hiện nay còn đúng không? | Nguồn phương pháp | Phiếu 10 |
| 11 | Định tuyến mô hình | Có cần bộ định tuyến? | Một phép so với cách đơn giản | Phiếu 11 |

## 2. Mười một phiếu

### 1. Nhu cầu người dùng
- **Trả lời:** các khảo sát đã đọc hay nhắc tới chờ duyệt, kiểm lại nội dung AI và thiếu kỹ năng. Chưa có số cho Việt Nam.
- **Nguồn (khảo sát):**
  - [CMI, B2B 2027](https://contentmarketinginstitute.com/articles/b2b-content-marketing-trends-research), làm từ 23/6 đến 11/8/2026, 861 người, chủ yếu Bắc Mỹ: 54% gặp khó về độ chính xác, 54% về kiểm soát chất lượng. Tin cậy vừa.
  - [Jam 7, tháng 10/2026](https://itbrief.co.uk/story/ai-speeds-b2b-marketing-but-approvals-still-stall), 100 người ở Anh: 85% có từ hai người duyệt trở lên; 10% được duyệt ngay lần đầu. Tin cậy thấp: mẫu nhỏ, bên làm có lợi ích.
  - [MMA và Decision Lab](https://www.decisionlab.co/blog/state-of-ai-in-marketing-2026-organisational-capability-becomes-the-competitive-edge), tháng 1 đến 4/2026, 143 người ở năm nước Đông Nam Á: 78% nêu kỹ năng và đào tạo là khó khăn hàng đầu. Không tách riêng Việt Nam. Tin cậy vừa.
- **Không tìm thấy:** khảo sát ở Việt Nam về số vòng duyệt hoặc thời gian chờ; dữ liệu nào về phòng của chủ dự án.
- **Kết luận: làm** phiếu hỏi ở phần 3. **Backlog đổi:** thứ tự ở phần 4 là tạm, chờ câu trả lời.

### 2. Nghiệp vụ phòng Marketing và agency
- **Trả lời:** chưa có bằng chứng tốt ở Việt Nam. Danh sách việc hằng tuần sau đây là **đánh giá của tác tử AI cố vấn**, không phải số đo: việc đến hạn và trễ; bài chờ duyệt; câu trả lời của khách; khách hỏi chuyển Sales; một trang số liệu cho sếp; chi so với kế hoạch.
- **Nguồn (báo dẫn khảo sát):** [Thương hiệu Công luận, 27/12/2026](https://thuonghieucongluan.com.vn/ai-trong-doanh-nghiep-viet-tu-phong-trao-ung-dung-den-hieu-qua-kinh-doanh-a346584.html) dẫn AWS và Strand Partners: 26% doanh nghiệp Việt Nam dùng AI; dẫn VCCI: 76,2% trong hơn 3.500 doanh nghiệp không dùng. Tin cậy vừa.
- **Không tìm thấy:** số người, cách chia việc, mẫu báo cáo tuần của phòng Marketing Việt Nam. Các trang tuyển dụng từ chối đọc tự động.
- **Không áp dụng:** khảo sát ngân sách của Gartner, vì mẫu chủ yếu là công ty trên 1 tỷ USD (qua tìm kiếm).
- **Kết luận: chờ** câu trả lời của phòng. **Backlog đổi:** thêm ứng viên «màn hình bàn giao tuần» (WF-23).

### 3. Phương pháp marketing và luật
- **Kênh:** Facebook, Zalo, TikTok, YouTube trước. [DataReportal, 05/11/2026](https://datareportal.com/reports/digital-2027-vietnam): tầm quảng cáo Facebook 77,6 triệu, YouTube 63,9 triệu, TikTok 99,7 triệu (từ 18 tuổi); Zalo 81,3 triệu người dùng tháng theo công bố của VNG. Tầm quảng cáo không phải số người riêng biệt.
- **Nguồn (văn bản luật):**
  - [Luật Quảng cáo, văn bản hợp nhất 225/2026/VBHN-LQ-VPQH, 23/12/2026](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/12/225-vbhn-vpqh.signed.pdf): Điều 8 khoản 11 (từ «nhất», «số một»), khoản 10 (so sánh với bên khác); Điều 15a khoản 3 (người có ảnh hưởng báo ngay trước và trong khi quảng cáo); Điều 23 khoản 2 (quảng cáo trên mạng phải có dấu hiệu phân biệt; nền tảng phải có tính năng đánh dấu, nhưng luật không nói rõ chỉ dùng nhãn đó là đủ). Điều 15a và Điều 23 bản này có hiệu lực từ 01/01/2026. Tin cậy cao.
  - [Luật Bảo vệ quyền lợi người tiêu dùng, văn bản hợp nhất 180/2026](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/12/180-vbhn-vpqh.signed.pdf): **doanh nghiệp** bị cấm không thông báo trước, không công khai việc tài trợ dưới mọi hình thức cho người có ảnh hưởng (Điều 10 khoản 1 điểm h); người có ảnh hưởng phải báo trước việc mình được tài trợ (Điều 22 khoản 3). Nghị định 55/2024, Điều 2, nói ai là người có ảnh hưởng; đọc qua [bài của Tạp chí Luật sư](https://lsvn.vn/hoat-dong-quang-cao-cua-nguoi-co-anh-huong-va-quy-dinh-cua-phap-luat-nham-bao-ve-quyen-loi-nguoi-tieu-dung-a171918.html). Chưa tra mức phạt. Tin cậy cao với luật, vừa với nghị định.
  - [Thông tư 12/2026/TT-BVHTTDL, 22/5/2026](https://bvhttdl.gov.vn/uploads/pdf/2026/05/26/tt-12.pdf), Điều 3: từ tương tự gồm mọi từ tiếng Việt hoặc tiếng nước ngoài khẳng định dẫn đầu, duy nhất, tuyệt đối. Chứng minh bằng kết quả khảo sát của tổ chức hợp pháp có chức năng nghiên cứu thị trường, hoặc giấy chứng nhận do cơ quan, tổ chức có thẩm quyền cấp tại cuộc thi, triển lãm, giải thưởng quy mô toàn quốc, khu vực hoặc quốc tế. Chỉ dùng trong thời hạn của tài liệu; quảng cáo phải ghi tên, số và ngày tài liệu. Tin cậy cao.
  - [Nghị định 87/2026/NĐ-CP, 27/3/2026](https://phapluat.gov.vn/legal-documents/187899): người có ảnh hưởng không báo là quảng cáo bị phạt 60 đến 80 triệu đồng (Điều 51 khoản 2), báo không đầy đủ 40 đến 60 triệu (khoản 1 điểm c); dùng từ «nhất» thiếu chứng minh 10 đến 20 triệu (Điều 50 khoản 2). Tổ chức phạt gấp đôi (Điều 6). Tin cậy cao.
  - [Nghị định 142/2026/NĐ-CP, 30/4/2026](https://phapluat.gov.vn/legal-documents/002f2310-f938-11f1-8069-9d09a255f3ac), Điều 17 và 18: dán nhãn bắt buộc nhắm vào âm thanh, hình, video mô phỏng người thật hoặc sự kiện thật. Văn bản không nằm trong nghĩa vụ này, nhưng nội dung công khai dễ gây nhầm về sự kiện, nhân vật hoặc nguồn gốc vẫn phải thông báo (Điều 18 khoản 1). Tin cậy cao.
  - Nghị định 330/2026/NĐ-CP về dữ liệu cá nhân, hiệu lực 19/8/2026, đọc [toàn văn trên trang Youth & Partners](https://yplawfirm.vn/van-ban/nghi-dinh-330-2026-nd-cp/): coi im lặng là đồng ý, hoặc cố ý xử lý tiếp sau khi người ta yêu cầu ngừng hay hạn chế: 50 đến 70 triệu (Điều 43 khoản 2); không thực hiện yêu cầu rút đồng ý đúng hạn: 30 đến 40 triệu (Điều 44 khoản 3); không ngừng xử lý từ khi người ta rút đồng ý: 20 đến 30 triệu (Điều 45 khoản 1). **Đây là mức cho tổ chức; cá nhân bằng một nửa** (Điều 7), ngược với Nghị định 87. Người kiểm độc lập đọc bản quét chính thức và thấy cùng mức. Tin cậy cao.
- **Không tìm thấy:** mẫu câu chính thức cho lời báo «đây là quảng cáo».
- **Cần xem riêng:** Luật Thương mại điện tử đã có hiệu lực từ 01/7/2026 ([văn bản hợp nhất 187/2026](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/12/187-vbhn-vpqh.signed.pdf)). Luật tính cả nền tảng do công ty tự lập để bán trực tiếp (Điều 3 khoản 3). Xem ngay nếu công ty bán qua trang web hoặc ứng dụng của mình, livestream bán hàng hoặc làm tiếp thị liên kết.
- **Kết luận: làm** dòng nhắc và phép đo bộ từ. **Backlog đổi:** G-16, G-17, dòng KOL của bản theo dõi; thêm ứng viên «ghi tên, số, ngày tài liệu chứng minh».

### 4. Sản phẩm cạnh tranh
| Sản phẩm | Giá trên trang | Có gì | Không thấy nêu trên trang đã đọc |
|---|---|---|---|
| [MISA AMIS aiMarketing](https://amis.misa.vn/154907/bao-gia-aimarketing/), 16/12/2026 | 15,9 triệu đồng/năm, gói Standard | Email, SMS, Zalo ZNS, trang đích, chuyển khách cho Sales | Quy trình duyệt nội dung |
| [Planable](https://planable.io/pricing/) | 33 và 49 USD mỗi không gian mỗi tháng | Lịch bài, duyệt, [khóa bài sau khi duyệt](https://planable.io/guides/content-approvals-in-planable/); duyệt nhiều cấp ở gói Enterprise | Duyệt gắn với giá, điều kiện, nguồn |
| [HubSpot Marketing Hub Pro](https://www.hubspot.com/pricing/marketing/professional) | từ 800 USD/tháng, cộng 3.000 USD triển khai | Gửi tin, đăng bài, báo cáo. Duyệt email và bài mạng xã hội [chỉ có ở gói Enterprise](https://knowledge.hubspot.com/marketing-email/request-approval-to-send-a-marketing-email) | Như trên |
| Getfly | khoảng 521.000 đồng/tháng (qua tìm kiếm, blog của đối thủ) | Chưa đọc trang gốc | Chưa biết |

- **Tin cậy:** cao về giá của ba dòng đầu; vừa về phần «không thấy nêu»; thấp với Getfly.
- **Không tìm thấy:** số khách dùng có kiểm chứng; đánh giá độc lập tại Việt Nam.
- **Kết luận: chờ.** Đề nghị hoãn phần gửi và đăng thật tới khi chủ dự án quyết ở XD-04; ba trang sản phẩm chưa đủ để bỏ hẳn. Tiếp tục phần duyệt. **Backlog đổi:** không.

### 5. Kiến trúc agent
- **Trả lời:** thêm vai AI không chắc tốt hơn. [arXiv 2512.08296, bản 08/4/2026](https://arxiv.org/abs/2512.08296) (bài nghiên cứu), 260 cấu hình: tăng cao nhất 80,8% ở việc tài chính tách được, giảm nhiều nhất 70,0% ở việc lập kế hoạch nối tiếp. Tin cậy vừa.
- **Không tìm thấy:** phép thử trên việc marketing tiếng Việt.
- **Kết luận: chờ** tới khi có một việc tách được và đo được lợi ích. **Backlog đổi:** không.

### 6. Context engineering
- **Trả lời:** đưa ít mà đúng: dữ kiện của brief, vài ví dụ chuẩn, ít công cụ. [Anthropic, 29/9/2025](https://anthropic.com/engineering/effective-context-engineering-for-ai-agents) (kinh nghiệm của bên làm mô hình). Tin cậy vừa.
- **Không tìm thấy:** số đo cho mô hình nhỏ như bản đang ghim.
- **Kết luận: chờ** mô hình mới ở XD-02 rồi đo lại. **Backlog đổi:** không.

### 7. RAG
- **Trả lời:** chưa có lý do để thêm. [ViRE, EACL 2026](https://aclanthology.org/2026.findings-eacl.110) (bài nghiên cứu) so tìm theo từ, theo nghĩa và lai trên tiếng Việt. Phần tóm tắt cho biết cỡ mô hình ít dự báo được kết quả, không nói cách nào thắng. Tin cậy cao về nguồn; chỉ đọc tóm tắt.
- **Không tìm thấy:** số lần người dùng AMC tìm mà không ra.
- **Kết luận: chờ** tới khi đếm được lượt tìm hỏng. **Backlog đổi:** không, pgvector vẫn hoãn.

### 8. Tool calling
- **Trả lời:** không cho mô hình đang ghim gọi công cụ. [arXiv 2609.07370, 07/9/2026](https://arxiv.org/abs/2609.07370) (bài nghiên cứu) đo Qwen2.5-0.5B trên 100 yêu cầu: đúng 72% khi luôn chọn từ chắc nhất, 32% khi lấy mẫu ngẫu nhiên, đều sau bước sửa đầu ra. Tin cậy vừa.
- **Không tìm thấy:** số đo bằng tiếng Việt.
- **Kết luận: chờ** XD-02. **Backlog đổi:** không.

### 9. MCP
- **Trả lời:** chưa mở. [Đặc tả 2026-07-28](https://blog.modelcontextprotocol.io/posts/2026-07-28/) (nguồn chính thức) bỏ phiên làm việc và ngừng dần cách truyền HTTP+SSE. Tin cậy cao. Bản sau dự kiến 30/3/2027 (qua tìm kiếm).
- **Không tìm thấy:** công cụ nào phòng của chủ dự án cần nối ngay.
- **Kết luận: chờ** tới khi có một công cụ thật cần nối; khi đó dùng bản đặc tả mới nhất. **Backlog đổi:** không.

### 10. Đánh giá mô hình
- **Trả lời:** giữ cách đo theo brief và so từng cặp. Thiếu nhất là người làm marketing đọc bản nháp. Nguồn phương pháp: [arXiv 2411.00640](https://arxiv.org/abs/2411.00640) và [arXiv 2606.19544](https://arxiv.org/abs/2606.19544), lấy từ bản theo dõi ngày 25/12/2026; lượt này không đọc lại.
- **Không tìm thấy:** đánh giá độc lập cho SEA-LION v5 E2B, kể cả tiếng Việt.
- **Kết luận: chờ** một người đọc thật. **Backlog đổi:** G-15 thêm hai lưu ý ở phần 4.

### 11. Định tuyến mô hình
- **Trả lời:** không cần. [LLMRouterBench, 12/01/2026](https://arxiv.org/abs/2601.07206) (bài nghiên cứu): nhiều bộ định tuyến, kể cả bản thương mại, không hơn cách đơn giản một cách ổn định. Tin cậy vừa.
- **Không tìm thấy:** trường hợp một phòng nhỏ dùng một mô hình mà cần bộ định tuyến.
- **Kết luận: bỏ**; xem lại khi AMC dùng từ hai mô hình trả phí. **Backlog đổi:** không.

## 3. Phiếu hỏi cho phòng Marketing (khoảng mười phút)

1. Tuần trước, việc nào bị trễ? Trễ vì chờ ai?
2. Một bài thường qua mấy người duyệt? Ai duyệt giá?
3. Lần gần nhất phải sửa bài sau khi đăng là vì sai giá, sai điều kiện, sai hình hay lý do khác?
4. Sếp xem số nào mỗi tuần? Ai làm bản đó, mất bao lâu?
5. Khách hỏi qua kênh nào nhiều nhất? Ai trả lời, ghi vào đâu?
6. Phòng bán theo lượt, gói, buổi, giờ hay dự án?
7. Có trả tiền hoặc tặng quà cho KOL, KOC không? Ai kiểm bài của họ trước khi đăng?
8. Nếu AMC chỉ làm tốt một việc trong tháng tới, đó là việc gì?

**Điều sẽ làm đổi thứ tự ở phần 4:** câu trả lời 1, 4 và 8; số giờ chờ duyệt đếm được trong AMC sau bốn tuần dùng thật; hoặc một khảo sát Việt Nam nêu rõ cách làm và cỡ mẫu.

## 4. AD-21: trạng thái từng hạng mục

Xếp theo giá trị so với công, cao trước. Thứ tự là đánh giá của chúng tôi.

| Hạng mục | Trạng thái | Lý do và việc tiếp theo | Ai |
|---|---|---|---|
| G-13 · kho GitHub công khai | **Cần chủ dự án** | Giá trị cao, ít công. Khóa lab đã đổi ở lượt 145; lượt này không kiểm lại chế độ của kho | Chủ dự án, XD-07 |
| Nhắc báo quảng cáo cho KOL | **Đã làm** | Xem «Dòng nhắc» bên dưới | Đội `research` |
| G-12 · bản vá của các gói đang ghim | **Cần tải** | `compose.yaml` còn PostgreSQL 16.6; máy lab đã có 16.16. PyPI ngày 02/01/2027: Starlette 1.11.2 (đang ghim 1.10.0), SQLAlchemy nhánh 2.0 có 2.0.59 (đang 2.0.58), psycopg 3.3.11 (đang 3.3.9); Pillow 13.0.0 vẫn là bản mới nhất | Chủ dự án, XD-06 |
| G-17 · mở rộng bộ từ quảng cáo | Phần đo **đã làm**; đổi luật **cần chủ dự án** | Thẻ ở phần 5 | Chủ dự án, người hiểu luật quảng cáo |
| G-14 · AD-50, AD-51 | **Chỉ cần mã** | Đội `gateway` đang làm trong lượt này | Đội `gateway` |
| G-15 · mô hình nhỏ có tiếng Việt | **Cần tải** | [Trang mô hình](https://huggingface.co/aisingapore/Gemma-SEA-LION-v5-E2B-GGUF), cập nhật 23/11/2026: giấy phép MIT, bản Q4_K_M 3,43 GB. Lưu ý: bản nén không được đo riêng; chế độ suy nghĩ bật sẵn, phải tắt | Chủ dự án, XD-02 |
| G-16 · phiếu «AI đã tham gia» | **Cần chủ dự án** | Thẻ ở phần 5. Chưa gấp | Chủ dự án |

Ứng viên cho lượt sau, **chỉ cần mã**, chờ câu trả lời phần 3: (a) màn hình bàn giao tuần (WF-23); (b) danh sách ngày nghỉ do phòng tự nhập, để lịch không rơi vào Tết; (c) nhắc ghi tên, số, ngày tài liệu khi bài dùng từ «nhất» có chứng minh. Các dòng khác trong «Đã xét, chưa làm» của bản theo dõi giữ nguyên lý do.

### Dòng nhắc cho phát ngôn

- Hiện ở mục «Phát ngôn» của brief truyền thông, khi brief còn là bản nháp. Người viết và người duyệt thấy cùng một câu. Không chặn, không lưu, không phải kết luận pháp lý.
- AMC không biết đây có phải quảng cáo không. Được tặng quà hoặc tài trợ dưới hình thức khác cũng tính. **Người trả lời là người đã đặt KOL, theo hợp đồng.** Nếu người đó vắng, người duyệt hỏi **trước khi duyệt**, không hỏi sau khi đăng.
- Dòng nhắc **không thấy được bài KOL tự viết ngoài AMC**. Theo đánh giá của cố vấn, đây là trường hợp thường gặp. Với bài đó, hợp đồng **nên** ghi lời báo và người kiểm; đây là lời khuyên, không phải điều luật buộc.
- Lời báo ở câu đầu chỉ là một nửa nghĩa vụ. Người có ảnh hưởng còn phải báo **trong khi** quảng cáo, nên dòng nhắc luôn hỏi cả hai và luôn ghi nguồn.
- Máy chỉ tìm từ. Lời báo viết bằng cách khác có thể không được nhận ra; từ giống lời báo cũng có thể bị nhận nhầm, nên khi thấy từ đó máy vẫn hỏi lại.

### Kết quả đo G-17

Câu, nhãn và bộ từ thử nghiệm đều do AI viết. Số này so bộ từ với **cách hiểu của chúng tôi**, không phải với luật. Chưa có người hiểu luật xem nhãn.

| Bộ để riêng, 64 câu | Báo nhầm, trên 34 câu vô hại | Tính trên 10 câu vô hại | Bỏ sót, trên 30 câu cần căn cứ |
|---|---|---|---|
| Bộ từ đang dùng | 4 | 1,2 | 28 |
| Bộ từ thử nghiệm | 11 | 3,2 | 13 |

- Đội chạy bộ để riêng một lần rồi giữ kết quả. Người phản biện chạy lại khi bộ từ và nhãn không đổi, tổng số giống hệt. Từ nay bộ này chỉ còn để kiểm hồi quy; bộ từ mới cần câu mới.
- Câu vô hại được chọn khó có chủ đích, nên ngoài đời tỷ lệ báo nhầm có thể khác.
- Trên 46 câu dùng để chỉnh, bộ từ thử nghiệm không sai câu nào. Khoảng cách với bảng trên cho thấy không nên tin số đo trên câu đã thấy.
- Nhãn vào Git trước bộ từ 41 giây (`5c846fbb`, `ddaf4411`). Git cho thấy thứ tự, không cho biết người viết đã nghĩ gì. Bộ để riêng do một tác tử khác viết và được dặn không mở tệp nào khác; đây là lời khai của chúng tôi.
- Lỗi đã biết, không sửa vì bộ để riêng đã mở: nếu từ đầu tiên bị phủ định, từ thứ hai cùng loại trong câu không được đọc.
- Chạy lại: `python -X utf8 scripts/ad_claim_check.py holdout --show`.

## 5. Hai thẻ quyết định, mỗi thẻ một phút

### G-16 · Nói với khách rằng AI đã tham gia
- **Câu gửi khách, đề xuất:** «Bản này có phần do AI soạn nháp. Người của chúng tôi đã đọc, sửa và duyệt trước khi gửi.» Chỉ hiện khi hồ sơ cho thấy bản gửi có chữ của mô hình.
- **Mặc định khi chưa thỏa thuận:** ghi «chưa thỏa thuận về AI», không chặn.
- **Chọn:** A. Duyệt câu và mặc định trên (đề xuất). B. Duyệt câu, nhưng chặn gửi tới khi khách đồng ý. C. Chỉ ghi nội bộ.
- **Vì sao A:** theo bản đọc ở phiếu 3, luật không buộc dán nhãn riêng cho văn bản; chặn sẽ làm trễ việc; đổi lại được sau. Riêng nội dung công khai dễ gây nhầm về sự kiện, nhân vật hoặc nguồn gốc vẫn phải thông báo, dù chọn cách nào.
- **Nếu chưa quyết:** chưa ảnh hưởng. Theo [mức sẵn sàng](../AMC-RELEASE-READINESS.md), bản gửi khách trong hành trình đã kiểm không có chữ nào do mô hình viết. Khi điều này thay đổi thì cần quyết.

### G-17 · Đổi bộ từ quảng cáo
- **Chọn:** A. Giữ bộ từ hiện nay; nhờ người hiểu luật quảng cáo xem 110 nhãn, rồi viết bộ từ mới và đo trên câu mới (đề xuất). B. Dùng ngay bộ từ thử nghiệm. C. Dừng, chỉ dựa vào người duyệt.
- **Vì sao A:** B bỏ sót ít hơn 15 câu nhưng báo nhầm thêm 7 câu. Báo nhầm nhiều làm người đọc bỏ qua cảnh báo. Bộ từ nằm trong tệp đóng băng, nên mỗi lần đổi là một lần phát hành.
- **Nếu chưa quyết:** người duyệt tự đọc các từ «nhất», «số 1», «hàng đầu», «duy nhất», «tuyệt đối».

## 6. Khi nào đóng, và việc lặp lại

- **AD-20 xong khi** đủ 11 phiếu có câu trả lời, nguồn kèm ngày, điều không tìm thấy và kết luận làm, chờ hoặc bỏ; và quy trình dưới đây đã viết.
- **AD-21 xong khi** mỗi đề xuất có một trạng thái, một người giữ và việc tiếp theo; phần nhỏ chỉ cần mã đã làm hoặc có người nhận. Việc mới sau này nhận mã riêng, không mở lại AD-21.

Quy trình lặp lại, **đã viết, chưa chạy lần nào**:

| Khi nào | Làm gì | Ai | Đầu ra |
|---|---|---|---|
| Mỗi tháng, 30 đến 60 phút | Bản vá bảo mật của gói đang ghim; thay đổi luật quảng cáo và dữ liệu cá nhân | Người điều phối lượt phát triển; thay thế: người phản biện của lượt đó | Một dòng ở lưu trữ phần C, kể cả khi không có gì mới |
| Khi chọn mô hình, có khách ngoài đầu tiên, hoặc nối kênh thật đầu tiên | Xem lại phiếu liên quan: mô hình 5, 6, 8, 10, 11; khách 1, 2, 4; kênh 3, 9 | Như trên | Phiếu có ngày đọc mới |
| Muộn nhất sáu tháng một lần | Xem lại mọi kết luận «chờ» | Như trên | Giữ, làm hoặc bỏ |

Ngày cần nhớ: Luật 51/2026/QH16 sửa Luật Quảng cáo theo hai mốc. Phần bỏ quy hoạch quảng cáo ngoài trời **đã có hiệu lực từ 01/01/2027**; phần còn lại từ 01/3/2027. Các điều nêu ở phiếu 3 không bị sửa. Cần đọc lại khi tới mốc thứ hai.

## 7. Dòng nguồn cho lưu trữ phần C

| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |
|---|---|---|---|---|---|
| 2027-01-02 | Nhu cầu và nghiệp vụ phòng Marketing | Phiếu 1 và 2: CMI, Jam 7, MMA và Decision Lab, báo dẫn AWS và VCCI | Vừa đến thấp | Chờ duyệt và kiểm nội dung AI là khó khăn được nhắc; không có số về vòng duyệt ở Việt Nam | Phiếu hỏi, phần 3 |
| 2027-01-02 | Luật quảng cáo, người tiêu dùng, AI, dữ liệu cá nhân | Phiếu 3: VBHN 225, 180 và 187/2026, Thông tư 12/2026, Nghị định 87, 142 và 330/2026 | Cao | Từ «nhất» cần tài liệu ghi trên quảng cáo; người có ảnh hưởng phải báo ngay trước và trong khi quảng cáo; doanh nghiệp không được giấu việc tài trợ | `app/ad_notice.py`, G-16, G-17 |
| 2027-01-02 | Sản phẩm cạnh tranh | Phiếu 4: trang của MISA, Planable, HubSpot | Cao về giá; vừa về phần không thấy nêu | Không thấy duyệt gắn với giá, điều kiện và nguồn | Giữ hướng |
| 2027-01-02 | Agent, ngữ cảnh, RAG, gọi công cụ, MCP, đánh giá, định tuyến | Phiếu 5 đến 11 | Cao đến vừa | Chưa thêm gì; mỗi thứ có điều kiện xem lại | Giữ hoãn |

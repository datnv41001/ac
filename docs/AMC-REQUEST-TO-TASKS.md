# AMC · Từ yêu cầu bằng lời đến nhiệm vụ

**AD-28 · Đề xuất thiết kế và phiếu công việc · lập ngày 02/01/2027 trên `cb3cdda4`.** Người đọc là chủ dự án, người triển khai và người kiểm. Mức bằng chứng cao nhất trong phòng lab là L3. Trang này không cấp quyền gọi mô hình, chi tiền hay phát hành.

## 1. Việc cần giải quyết

Người không làm marketing nói: «Tôi có 10 triệu, muốn thêm khách cho tiệm». AMC đã có đủ phiếu để lập kế hoạch, nhưng người dùng phải tự biết mở phiếu nào và điền từ nào vào ô nào. Yêu cầu gốc nằm ở [Master Instructions, phần F](AMC-MASTER-INSTRUCTIONS.md): hiểu mục tiêu, thu dữ liệu, đề xuất, lập kế hoạch, chuyển thành nhiệm vụ.

Người hưởng lợi: chủ doanh nghiệp nhỏ và nhân viên agency nhận yêu cầu bằng tin nhắn. Quyết định mà kết quả hỗ trợ: yêu cầu này đã đủ để lập kế hoạch chưa, và còn phải hỏi ai điều gì.

## 2. Đã có gì trong mã

| Bước | Thành phần đang chạy | Còn hở |
|---|---|---|
| Nhận yêu cầu | Phiếu chiến dịch ở Thiết lập nghiệp vụ (`CampaignIn`), phiếu giao việc của đội (`taskIntentForm`, `app/c3_tasks.py`) | Không đọc được lời viết tự do. |
| Thu dữ liệu còn thiếu | Năm câu hỏi tìm hiểu (`app/discovery_brief.py`), chân dung khách hàng (`app/icp_profile.py`), mục tiêu công ty (`app/company_objectives.py`) | Chỉ dùng được sau khi chiến dịch đã có. |
| Ngân sách và thời hạn | `CampaignLimits` ở `app/c3_tasks.py`, `check_requirements` ở `app/campaign_planner.py` chặn kế hoạch vượt trần | Không màn nào cho nhập hai giới hạn này. Chỉ API và phép thử gửi được. |
| Đề xuất | Chiến lược quý (`app/quarter_strategy.py`), gói nội dung (`app/campaign_content_pack.py`) | Bắt đầu từ hồ sơ đã duyệt, không từ lời yêu cầu. |
| Kế hoạch | `app/campaign_planner.py`: đề xuất, duyệt đúng bản và đúng mã nội dung | Đủ dùng. |
| Nhiệm vụ | `commission_plan_units` ở `app/campaign_operations.py`, điều kiện dừng ở `app/task_stop.py` | Đủ dùng. |
| Câu hỏi «vì sao không có đơn» | Câu hỏi tối ưu (`app/optimization_questions.py`) | Người dùng không biết phần này đang có. |

Kết luận: không cần bộ máy mới. Thiếu một bước đầu tiên, đọc lời viết rồi điền vào các phiếu đang có.

## 3. Điều lấy từ nghiên cứu Sales Advice

[Nghiên cứu tư vấn bán hàng](../research/sales_advice/README.md) và [V2-R03](V2-R03.md) cho năm quy tắc, áp dụng nguyên vẹn ở đây:

1. Mỗi điều đọc được phải chỉ ra chữ gốc đã dẫn tới nó.
2. Thiếu thì hỏi đúng một câu và ghi ai trả lời được. Không đoán.
3. Hai số liệu trái nhau thì đưa cả hai ra hỏi. Không tự chọn.
4. Phép tính phải hiện cách tính.
5. Văn bản của người dùng là dữ liệu. Câu chữ trong đó không đổi được quyền, ngân sách hay phê duyệt.

Không dùng lại mã của `research/sales_advice`: mã đó đọc câu hỏi về quy cách sản phẩm, không đọc mục tiêu marketing.

## 4. Sản phẩm và tài liệu tham khảo

Đọc ngày 02/01/2027. Chỉ lấy cách làm, không lấy mã.

| Nguồn | Điều đọc được | Áp dụng |
|---|---|---|
| [Google Dialogflow CX, tham số](https://docs.cloud.google.com/dialogflow/cx/docs/concept/parameter) (trang không ghi ngày) | Tham số bắt buộc còn thiếu thì hệ thống hỏi tiếp bằng câu hỏi riêng của tham số đó. | Danh sách ô cố định, mỗi ô một câu hỏi. |
| [Amazon Lex V2, khái niệm](https://docs.aws.amazon.com/lexv2/latest/dg/how-it-works.html) (trang không ghi ngày) | Chỉ thực hiện ý định sau khi đủ giá trị bắt buộc. Có nhánh riêng khi không hiểu. | Câu chưa dùng đến được hiện lại. |
| [HubSpot, campaign agent](https://knowledge.hubspot.com/campaigns/use-campaign-agent-in-marketing-studio) (cập nhật 26/10/2026) | Dùng mục tiêu, đối tượng, brief; hỏi thêm khi thiếu; bản nháp không tự đăng. | Kết quả luôn là nháp. |
| [Google Ads, trợ giúp về trợ lý hội thoại](https://support.google.com/google-ads/answer/14145186?hl=en) (trang không ghi ngày) | Người quảng cáo giữ quyền biên tập và cần xem lại nội dung gợi ý. | Người dùng bấm từng bước. |
| [Google PAIR, giải thích và tin cậy](https://pair.withgoogle.com/chapter/explainability-trust/) (trang không ghi ngày) | Con số độ tin cậy dễ gây hiểu sai; cho sửa khi hệ thống sai. | Không hiện phần trăm. Mỗi ô sửa được. |

Chưa đọc được trang trợ giúp của Asana về tạo dự án từ lời mô tả, nên không dẫn.

## 5. Luồng đầy đủ

```mermaid
flowchart TD
    A["Người dùng viết yêu cầu"] --> B["Đọc theo quy tắc, chỉ ra chữ gốc"]
    B --> C["Người dùng sửa từng ô, trả lời ô còn thiếu"]
    C --> D{"Đã có chiến dịch?"}
    D -->|Chưa| E["Phiếu chiến dịch điền sẵn, người dùng bấm Tạo"]
    D -->|Rồi| F["Phiếu giao việc điền sẵn, người dùng bấm Xác nhận"]
    E --> F
    F --> G["Năm câu hỏi tìm hiểu, người có quyền xác nhận"]
    G --> H["Hồ sơ căn cứ và kế hoạch, người có quyền duyệt"]
    H --> I["Nhiệm vụ có người nhận, hạn và điều kiện dừng"]
    B -->|Hỏi vì sao kết quả kém| J["Chỉ sang Câu hỏi tối ưu"]
```

| Bước | Quy tắc hay mô hình | Người dùng xác nhận gì |
|---|---|---|
| Đọc yêu cầu | Quy tắc. Mô hình chỉ được xét sau khi có số đo câu bị bỏ sót và quyết định [XD-02](AMC-DECISION-PACKAGES.md). | Từng ô |
| Hỏi phần thiếu | Quy tắc, câu hỏi cố định | Câu trả lời |
| Đề xuất hướng làm | Giai đoạn 3. Quy tắc xếp các mẫu đã duyệt theo mục tiêu, ngân sách, kênh. Mô hình có thể viết lời giải thích từ dữ kiện đã duyệt. | Chọn một hướng |
| Kế hoạch | Quy tắc, mã hiện có | Duyệt đúng bản và đúng mã nội dung |
| Nhiệm vụ | Quy tắc, mã hiện có | Việc duyệt kế hoạch |

Bốn giai đoạn. (1) Đọc và điền phiếu, phần của phiếu dưới đây. (2) Cho khách của agency dùng khi trả lời brief, và lưu bản đọc. (3) Đề xuất hai đến ba hướng. (4) Mô hình đọc câu mà quy tắc bỏ sót, có so sánh trước và sau.

## 6. Màn hình

Không thêm mục điều hướng. Một khối ở đầu màn **Chiến dịch**, tên **Yêu cầu bằng lời**. Khối mở sẵn khi chưa có chiến dịch nào, thu gọn khi đã có:

- Một ô văn bản, nút chính duy nhất **Đọc yêu cầu**.
- Sau khi đọc: mỗi ý một ô sửa được, kèm nhãn **Đã đọc**, **Cần xem lại** hoặc **Còn thiếu**, dòng «Từ lời bạn viết: …» và câu hỏi nếu thiếu. Ô không bắt buộc ghi **Chưa nêu**. Sửa rồi thì nhãn thành **Bạn đã sửa**.
- «Những ý chưa dùng tới» liệt kê mọi phần lời viết chưa vào ô nào, trừ các từ nối như «mình», «muốn», «ngân sách».
- Nút phụ **Điền vào phiếu tạo chiến dịch**. Với doanh nghiệp tự làm đã có chiến dịch, thêm **Điền vào phiếu giao việc Marketing**.
- Hành động của người mua chỉ được điền khi lời viết nói rõ, ví dụ «đặt lịch». Không nói thì để trống cho người dùng chọn.

Phiếu giao việc có thêm hai ô tuỳ chọn: trần chi phí truyền thông và số ngày tối đa. Hai ô đi cùng nhau và gửi `campaign_limits` mà máy chủ đã nhận từ trước. Kế hoạch vượt hai số này bị từ chối lúc duyệt.

## 7. Hợp đồng dữ liệu

`POST /api/tenants/{tenant_id}/request-readings` với `{"text": "…"}`, 10 đến 4000 ký tự. Trả về, không ghi gì:

```json
{"version": "amc.request-reading/1", "read_on": "2027-01-02",
 "fields": [{"id": "budget", "label": "Trần chi phí truyền thông (đồng)", "needed": true,
             "state": "read", "value": "30000000", "quotes": ["30 triệu"], "note": null, "question": "…", "who": "…"}],
 "buyer_action": "appointment", "brand_id": null, "unread": ["…"], "hint": null}
```

`state` là `read`, `check` hoặc `missing`. `check` luôn có `note`. `missing` có `value` rỗng. `quotes` là đoạn nguyên văn của `text`.

Giai đoạn 2 lưu bản đọc vào nhật ký lệnh đang có (`KnowledgeCommand`, `operation="request_reading"`), gắn khách hàng và thương hiệu, nên không cần migration. Giai đoạn 1 chưa lưu: lời gốc đi trọn vào ô Brief của chiến dịch khi người dùng bấm tạo.

## 8. Quyền, lỗi, thiếu dữ liệu

| Tình huống | Cách xử lý |
|---|---|
| Người chỉ xem, khách của agency | Không thấy khối này. Gọi API nhận 404, giống các thao tác ghi. |
| Người của tổ chức khác | 404. Tên thương hiệu của tổ chức khác không được nhận ra. |
| Văn bản có câu ra lệnh cho hệ thống | Chỉ là chữ. Không có lệnh nào được thực hiện. |
| Hai ngân sách khác nhau, khoảng «20 đến 30 triệu», ngoại tệ | `check`, không điền số, nêu các số đã thấy. |
| «10 triệu mỗi tháng» trong 3 tháng | `check`, điền 30 triệu, hiện phép nhân. Không có thời hạn thì hỏi. |
| «Trước Tết» | `check`, hỏi ngày cụ thể. Không tự đổi lịch âm. |
| Kế hoạch dài hơn 180 ngày hoặc trên 1 tỷ đồng | `check`, nói giới hạn hiện có của phiếu. |
| Mất mạng, máy chủ bận | Giữ nguyên chữ đã gõ, cho thử lại. |
| Phiếu đích đã có chữ | Hỏi trước khi thay. |
| Câu hỏi «vì sao quảng cáo không có đơn» | Nói cần số liệu trước, chỉ sang phần Số liệu đã nhập rồi Câu hỏi tối ưu. Không dựng mục tiêu giả. |
| «Tôi có 10 triệu» | `check`: điền 10 triệu, nói rõ chưa biết tiền này dùng vào việc gì. |
| «Đợt trước chạy Facebook 10 triệu trong 1 tháng» | Chuyện đã qua: không lấy làm ngân sách, thời gian hay mục tiêu. |
| «Xưởng ở Bình Dương» | `check`: đó là nơi bán, hỏi khách ở đâu. |

Văn bản không vào nhật ký kiểm toán hay nhật ký lỗi. Khối nhắc không nhập số điện thoại và tên khách.

## 9. Phương án đã loại

| Phương án | Vì sao loại |
|---|---|
| Khung chat nhiều lượt | Người dùng khó thấy còn thiếu gì. Cần lưu hội thoại và quyền xóa. |
| Gọi mô hình ngay | Mô hình đang ghim chưa đủ chất lượng theo XD-02 và ngân sách gọi bằng 0. |
| Tự tạo chiến dịch, kế hoạch sau khi đọc | Trái yêu cầu người dùng xác nhận. Đọc sai thành dữ liệu sai. |
| Màn điều hướng riêng | Thêm một chỗ phải nhớ. Phiếu đích đã ở màn Chiến dịch và Thiết lập. |
| Hiện phần trăm tin cậy | Quy tắc không có xác suất. Con số sẽ là bịa. |
| Dùng lại `app/localization.py` để đọc số | Bộ đó kiểm bản dịch, không đọc chữ không dấu và không biết «củ», «1tr5». Chỉ cùng quy ước dấu chấm, dấu phẩy. |

## 10. Phiếu công việc · 15 trường

| Trường | Nội dung |
|---|---|
| 1. Mã | AD-28-P1 |
| 2. Bối cảnh | Lời yêu cầu tự do chưa vào được phiếu nào. Trần ngân sách và số ngày có ở API từ trước nhưng chưa có ô nhập. |
| 3. Mục tiêu | Chủ doanh nghiệp nhỏ và nhân viên agency viết một đoạn rồi có phiếu nháp, biết rõ còn thiếu gì. |
| 4. Căn cứ | Master Instructions phần F và G; V2.0 mục 8.6; AGY-02, AIO-01, WF-04, WF-06; trang này. |
| 5. Bản gốc | `datnv41001/ac`, `main`, `cb3cdda442…`, mã đầy đủ ghi ở biên bản tích hợp. |
| 6. Phạm vi | Một hàm đọc, một đường API chỉ đọc, một khối ở màn Chiến dịch, hai ô giới hạn ở phiếu giao việc, phép thử, tài liệu. |
| 7. Ngoài phạm vi | Gọi mô hình, lưu bản đọc, khách của agency tự dùng, đề xuất hướng làm, tiếng Anh, đọc tệp hay giọng nói. |
| 8. Yêu cầu chức năng | Đọc mục tiêu, sản phẩm, nhóm khách, kênh, địa bàn, ngân sách, thời gian, con số cần đạt. Mỗi giá trị có chữ gốc. Thiếu thì có câu hỏi và người trả lời. Người dùng sửa được. Điền vào phiếu đang có. Không tạo, không duyệt khi chưa bấm. |
| 9. Ràng buộc kỹ thuật | Không migration, không gói mới, không sửa tệp đóng băng. Hàm đọc thuần, cùng đầu vào và cùng ngày cho cùng kết quả. |
| 10. Tiêu chí chấp nhận | Bộ câu của ít nhất năm ngành đọc đúng hoặc báo thiếu, không có giá trị sai mà ghi «Đã đọc». Đi hết trên trình duyệt từ lời viết tới chiến dịch và nhiệm vụ. Kế hoạch vượt giới hạn đã nhập bị từ chối. |
| 11. Phép thử | Hàm đọc; API trên SQLite và PostgreSQL; trình duyệt 390, 820, 1440, sáng và tối; `test_interface_style.py`. |
| 12. Bảo mật | Từ chối tổ chức khác, người chỉ xem, khách của agency, không đăng nhập. Không ghi dòng nào. Câu ra lệnh không có tác dụng. Chữ hiện bằng `textContent`. |
| 13. Tài liệu | Trang này; sổ và HANDOFF do người điều phối cập nhật. |
| 14. Bằng chứng | `evidence/AD-28/T12/`: kết quả phép thử, ảnh màn hình, mã phiên bản. |
| 15. Dừng, lùi, bàn giao | Dừng nếu cần migration, tệp đóng băng hoặc mô hình. Lùi bằng hoàn nguyên commit, không có dữ liệu phải dọn. Bàn giao cho người điều phối để kiểm độc lập và chạy PostgreSQL. |

Trường bổ sung theo V2.0 §13. Đội `advice`, một người ghi. Tệp sở hữu: `app/request_reading.py`, `app/static/request-reader.js`, `app/static/request-reader.css`, `tests/test_request_reading.py`, `tests/browser_request_reading.py`; sửa nhỏ ở `app/main.py`, `app/static/index.html`, `app/static/app.js`, `app/static/marketing-brief.js`. Ngân sách gọi mô hình 0. Người kiểm: người điều phối hoặc đội `journeys`. Thứ tự tích hợp: sau khi các đội khác đã gộp thay đổi ở `index.html`.

## 11. Kết quả giai đoạn 1 · 02/01/2027

Người có quyền soạn viết một đoạn, xem từng ý hệ thống đọc được kèm chữ gốc, sửa, rồi điền sẵn phiếu tạo chiến dịch hoặc phiếu giao việc Marketing. Chưa bấm nút của phiếu thì chưa có gì được tạo.

| Kiểm | Kết quả |
|---|---|
| Bộ câu, `tests/request_reading_cases.py` | 145 câu của nhiều ngành, có câu không dấu và tiếng lóng. 377 giá trị ghi «Đã đọc» đã so từng câu. 202 giá trị ghi «Cần xem lại» đều có lý do. |
| Không mất chữ | `test_no_word_is_lost` chạy trên cả 145 câu: mỗi từ phải nằm trong chữ gốc của một ô, trong «Những ý chưa dùng tới», hoặc trong danh sách từ nối của riêng phép thử. |
| Câu mới, lượt chạy đầu | Xem bảng dưới. Cả hai lượt không có giá trị sai nào ghi «Đã đọc». |
| API và quyền | `tests/test_request_reading.py`: người ngoài, người chỉ xem và khách của agency nhận 404; không dòng nào được ghi; chữ không lọt vào lỗi hay nhật ký. |
| Trình duyệt | `tests/browser_request_reading.py`: đi hết bằng bàn phím ở 1440, 820 và 390 px. Ảnh sáng và tối ở `evidence/AD-28/T12/`. |
| Trần của kế hoạch | Kế hoạch vượt hai giới hạn bị từ chối, kiểm ở `tests/test_campaign_commission.py` có từ trước. |

Mỗi lượt có mười câu mới, chạy đúng một lần trước khi sửa quy tắc. Mỗi lượt có 61 ý mà lời viết thật sự nêu, người viết quy tắc tự đối chiếu.

| Lượt | Ngành | Đúng | Bỏ trống | Sai |
|---|---|---:|---:|---:|
| 1, trên `65687d23` | Xe đạp, nha khoa, may mặc, nhà hàng, dạy tiếng, điện máy, phần mềm, mỹ phẩm, du lịch, nhà đất | 42 | 16 | 3, đều ghi «Cần xem lại» |
| 2, sau khi sửa ba lỗi | Bánh, pilates, cá cảnh, chụp ảnh cưới, cơ khí, dạy bơi, đệm, máy tính cũ, spa, rau sạch | 45 | 14 | 2, đều ghi «Cần xem lại» |

Năm giá trị sai cùng một loại: tên nơi bán bị đưa vào ô sản phẩm. Sau mỗi lượt, một số ý bỏ trống đã được bổ sung và các câu được đưa vào bộ câu, nên hai lượt này không còn là câu mới. Trước đó, một câu mới từng có giá trị sai ghi «Đã đọc»: «hạn chế Facebook» bị đọc thành kênh muốn chạy. Người điều phối cũng tìm ra một: «quần áo trẻ em» bị cắt thành «quần áo trẻ». Cả hai đã sửa.

**Giới hạn.** Bộ câu do đội phát triển tự viết, chưa có câu của người dùng thật. Câu lạ vẫn có thể bị đọc sai dù ghi «Đã đọc», nên người dùng phải xem lại từng ô trước khi bấm. Bản đọc chưa được lưu. Khách của agency chưa dùng được. Chưa có đề xuất hướng làm.

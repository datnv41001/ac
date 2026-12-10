# AMC-LANDING-MOC-01 · Brief đến Sales

### Revision 2 · AMC-LANDING-MOC-02

**Đã chốt PASS_DEV.** Independent Reviewer đối chiếu gói với commit `2e633f12bcce516230afa97ff3d3d431dcc0aa36`, tree `5e2d6793322c505d52cd3e735fb864144a70b64d`, và đóng cả ba finding. **3/3 lượt bấm gửi đến đúng inbox Sales.** Test xác minh người nhận trong phiên Sales và so toàn bộ intake; receipt rút gọn lưu mã sự kiện và nội dung thẻ. SHA-256 của REPORT.md độc lập là `f3ddbc451d7fd276bdc1fd8a62ee5a3d13cd79ec0cbda8342da9427f37c36517`, của RECEIPT.json là `e6a34173869725e95ec42c36e37249f58c0dca29a64f18dd3ba5ba28ab5fe85a`. Kết quả thuộc môi trường DEV tổng hợp.

**Kết quả DEV 10/12/2026.** Chromium mở Studio trên localhost, kiểm HTML khớp digest của package được duyệt, bấm gửi trong iframe. Tài khoản điều phối phân công bằng giao diện. Tài khoản Sales đăng nhập ở phiên riêng để đọc đúng inquiry từ API và thẻ inbox. Fixture SQLite chuẩn bị trạng thái worker đã hoàn thành, không chạy model. Mỗi receipt dưới đây có mã inquiry, submission, assignment, timestamp gốc, ngày lịch, consent và nội dung thẻ. Các digest của gói runtime thuộc lần cấp plan này, khác với bản HTML tĩnh dùng plan lịch sử.

| Mẫu và màn hình | Khách đã gửi | Thẻ Sales đọc được | Bằng chứng |
|---|---|---|---|
| Giới thiệu · 1280 px | 1 hộp, cơ sở B, sau một tuần | 17/12/2026, đã đồng ý gửi yêu cầu báo giá | [Receipt](click-to-sales/project.json) · [Ảnh thẻ](click-to-sales/project-sales.png) |
| Quy cách · 820 px | 8 hộp, cơ sở A, sau hai ngày | 12/12/2026, đã đồng ý gửi yêu cầu báo giá | [Receipt](click-to-sales/specification.json) · [Ảnh thẻ](click-to-sales/specification-sales.png) |
| Yêu cầu nhanh · 390 px | 100 hộp, cơ sở A, sau một tuần | 17/12/2026, đã đồng ý gửi yêu cầu báo giá | [Receipt](click-to-sales/quick.json) · [Ảnh thẻ](click-to-sales/quick-sales.png) |

Cả ba luồng kiểm phần giá có HN, nhãn giới hạn biểu mẫu thử lấy từ hợp đồng, 0 và 101 hộp không hợp lệ, form thiếu consent không hợp lệ. Ngày trên thẻ lấy trực tiếp từ ngày cần hàng của backend. Consent được ghi rõ là quyết định tại lúc gửi. Đã qua 3 lượt browser đến inbox, 9 test hồi quy và 12 kiểm tra trang mở riêng. Lệnh E2E là `python -m pytest tests/browser_moc_rfq_to_sales.py`, dùng biến `AMC_BROWSER_EXECUTABLE` để chọn Chromium và `AMC_MOC_CLICK_EVIDENCE` để lưu ảnh, receipt. Mốc trước sửa: 37f601ac.

| Trường | Phạm vi đã giao |
|---|---|
| 1. ID | AMC-LANDING-MOC-02 |
| 2. Bối cảnh | Reviewer yêu cầu sửa ba điểm trên 37f601ac và nối thao tác submit tới inbox. |
| 3. Người dùng | Nhà thầu cần biết phạm vi giá và giới hạn form thử. Sales cần ngày cụ thể, mục đích và trạng thái consent. |
| 4. Căn cứ | Phán quyết DEV, projection.region, intake.fields, intake.consent và required_date trong hồ sơ RFQ. |
| 5. Mốc | 37f601acf8d32d27514d0b1ca935cfa3c8641306 |
| 6. Phạm vi | Ba mẫu opt-in, thẻ Sales và kiểm trình duyệt nội bộ. |
| 7. Ngoài phạm vi | H801, giá hiện hành, dữ liệu thật, xuất bản và production. |
| 8. Chức năng | Ghi phạm vi cạnh điều kiện, giới hạn cạnh ô nhập, ngày lịch và consent trên phiếu. |
| 9. Kỹ thuật | Lấy giá trị từ dữ liệu đã lưu. Dùng Chromium, server cục bộ và SQLite hiện có. |
| 10. Nghiệm thu | Ba form gửi được tới đúng người nhận. Đối chiếu ngày, ba câu trả lời và consent. |
| 11. Test | Kiểm mặc định/opt-in, biên form, điều kiện thiếu consent và inbox đăng nhập. |
| 12. Quyền | Mọi tài khoản, yêu cầu và phân công thuộc fixture. |
| 13. Tài liệu | Hồ sơ này, bằng chứng trình duyệt và HANDOFF. |
| 14. Bằng chứng | HTML, inbox, mã yêu cầu, mã phân công, digest và kết quả test. |
| 15. Dừng/bàn giao | Dừng nếu không truy được cùng một inquiry. Giữ revision cha và chuyển reviewer chấm độc lập. |

| Trường | Quyết định |
|---|---|
| 1. ID | AMC-LANDING-MOC-01 |
| 2. Bối cảnh | Bản landing commission của Mộc lặp hai lời liên hệ, chưa nói khách cần gửi gì. |
| 3. Người dùng | Nhà thầu phòng thu cần gửi yêu cầu theo hộp. Editor cần chọn thứ tự đọc. Sales cần biết phần có nguồn và phần phải hỏi. |
| 4. Căn cứ | Hồ sơ campaign-engine acoustic-panel, brief WF-03/13, strategy/deliverable.md, landing-review.json và journey.json. |
| 5. Mốc | datnv41001/ac main 9d456b213f9723ae31a714e6d409cc8f49ee3f70. |
| 6. Phạm vi | Sửa bản copy theo hướng editorial, dựng ba bố cục tùy chọn, giao phiếu Sales có dẫn nguồn. |
| 7. Ngoài phạm vi | Xuất bản, báo giá chính thức, thu lead thật, thay WF-03, H801. |
| 8. Chức năng | Chọn bố cục theo nhu cầu người mua. Cùng nội dung, SEO, form và logic bàn giao. |
| 9. Kỹ thuật | HTML tự chứa, CSS cục bộ, kiểm layout theo danh sách cho phép và ghim lựa chọn vào bản sản xuất. |
| 10. Nghiệm thu | Một CTA chính, nêu số hộp và khu vực, giữ giá tham khảo/thuế/MOQ/qualifier, Sales phân biệt ý định với yêu cầu đã nhận. |
| 11. Test | Snapshot cũ, ba bố cục, trường form, đầu vào không hợp lệ, mobile và nguồn phiếu. |
| 12. Quyền | Dữ liệu tổng hợp, không gửi dữ liệu ra ngoài. Bản mới vẫn cần QA và duyệt file trong Studio. |
| 13. Tài liệu | Hồ sơ này và entry HANDOFF. |
| 14. Bằng chứng | HTML, bản Strategy/Content/SEO, chỉ dẫn Sales và kiểm tra các nguồn trên đĩa. |
| 15. Dừng và bàn giao | Thiếu/mâu thuẫn nguồn thì dừng tạo gói. Dùng bố cục mặc định để quay lại cách dựng cũ. Giao reviewer bản DEV. |

## Bản giao và cách sử dụng

Trong Landing Studio, mở **Bố cục theo mục tiêu**, chọn mẫu, rồi dựng trang từ phần Copy và SEO đã duyệt. Mỗi lần đổi bố cục tạo một master mới và phải duyệt file trước khi thử nhận yêu cầu. Các bản xuất dùng CSS cục bộ.

| Bố cục | Khi dùng | Bản Mộc |
|---|---|---|
| Giới thiệu sản phẩm hoặc dịch vụ | Người mua lần đầu cần hiểu ứng dụng trước khi xem điều kiện. | [Mở trang](project.html) |
| Đối chiếu quy cách và điều kiện | Nhà thầu đã biết loại sản phẩm và cần kiểm vật liệu, phạm vi dùng, đơn vị và giá. Đây là lựa chọn cho Mộc. | [Mở trang](specification.html) |
| Yêu cầu nhanh | Người mua đã hiểu sản phẩm và muốn nhập nhu cầu trước. | [Mở trang](quick.html) |

Bản commission gốc lặp lời liên hệ. Bản DEV lấy lại copy đã được đối chiếu trong Studio, giữ nguyên F1/F2 trong dữ liệu và hiển thị hướng dẫn nhập từ hợp đồng form. Quyết định Strategy là ưu tiên nhà thầu phòng thu cần kiểm điều kiện mua theo hộp, với một hành động “Yêu cầu báo giá”. Chưa đo bố cục nào tạo chuyển đổi tốt hơn. [Strategy, Copy và SEO](brief-content-seo.json) · [Phiếu Sales với từng nguồn](sales.md) · [Khóa nguồn và digest bản xuất](sources.json).

**Kiểm đủ nguồn cho Sales.** F1 xác nhận mặt phủ veneer, dùng trong nhà. F2 xác nhận 430.000 VND/hộp là giá tham khảo đã gồm thuế, tối thiểu một hộp, cần xác nhận số lượng. Brief cung cấp SKU và phạm vi HN. Người mua cung cấp số hộp, địa bàn và ngày cần hàng. Trường cuối xuất phát từ điều kiện phân công của CRM. Form DEV chỉ dùng địa điểm và ngày mô phỏng. Nguồn Mộc chưa có diện tích/hộp hoặc chỉ số tiêu âm.

**Kết quả tích hợp.** Trong SQLite, fixture khởi tạo trạng thái worker đã hoàn thành. Từ đó, bản sửa Copy/SEO đã qua cổng evidence, phê duyệt theo nhóm, duyệt file và tạo visit. Form gửi 8 hộp, cơ sở thử A, sau hai ngày, consent tổng hợp. RFQ đủ trường, chuyển cho đúng người nhận thử. Đọc ngược từ inbox khớp cả ba câu trả lời và consent. [Receipt SQLite](sqlite-rfq.json). Chưa có khách thực, giao dịch, báo giá đã phát hành hoặc nghiệm thu nghiệp vụ. Các HTML mở riêng dùng manifest lịch sử; ID của lượt API mới nằm trong receipt SQLite.

**Kiểm giao diện.** Chrome cục bộ kiểm cả ba mẫu ở 1440, 820, 390 px sáng và 390 px tối, gồm chiều rộng, điền form, bàn phím và phản hồi khi mở file riêng. [12 kết quả](browser-check.json) · [Desktop](preview-1440-light.png) · [Tablet](preview-820-light.png) · [Mobile](preview-390-light.png) · [Mobile tối](preview-390-dark.png).

Chạy lại trên môi trường DEV có dependency của dự án bằng `python -m scripts.moc_rfq_review`, `python -m pytest tests/test_moc_rfq_studio.py tests/test_moc_rfq_layouts.py tests/test_landing_render_output.py tests/test_service_landing_edit.py` và `python -m scripts.moc_rfq_browser PATH_TO_CHROMIUM`. Workflow/worker model, PostgreSQL và production không nằm trong lượt kiểm này.

### Thành phần nguồn mở

Tích hợp riêng thang kích thước CSS của [Open Props](https://github.com/argyleink/open-props) vào bản export có chọn bố cục. Bản sao cục bộ nằm tại `app/static/vendor/open-props/`, gồm CSS kích thước (Git blob f41ec61d8964475aa925231be550b9acd40571b1) và license MIT (blob 57d11b0b2fc037dad25eff6ac4674f6871e4f973). Form, dữ liệu và kiểm quyền vẫn theo AMC. [GrapesJS](https://github.com/GrapesJS/grapesjs) phù hợp với bài toán kéo thả tùy ý, cần thêm kiểm soát nội dung sau khi sửa. [Astro](https://github.com/withastro/astro) phù hợp nếu sau này cần build một site nhiều trang. Với ba bố cục trong iframe hiện có, thêm trình build hoặc editor tự do làm tăng phạm vi cần duyệt.

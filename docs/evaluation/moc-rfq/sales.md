# Phiếu Sales · MOC-12 · Bản chuẩn bị cho RFQ

**Trạng thái:** Chờ yêu cầu. Chưa có khách gửi form, số hộp thực tế, địa bàn thực tế hoặc consent thật. Bản nháp DEV sử dụng nguồn tổng hợp lịch sử.

| Sales cần biết | Giá trị có căn cứ | Nguồn |
|---|---|---|
| Ai và việc gì | Nhà thầu phòng thu. Tăng yêu cầu báo giá tấm gỗ cho dự án phòng thu. | Brief WF-13, projection.audience và objective |
| Sản phẩm và phạm vi | Tấm gỗ tiêu âm Mộc, MOC-12. Phạm vi brief: HN. | Brief WF-13, projection.product, sku, region |
| Ứng dụng | Lớp mặt phủ veneer. Dùng trong nhà. | F1 và qualifier |
| Quy cách mua và giá | Giá tham khảo: 430.000 VND / 1 hộp, đã gồm thuế. Đơn tối thiểu: 1 hộp. Áp dụng từ 1 hộp. Số lượng đối chiếu: 1 hộp. Xác nhận số lượng trước khi đặt. | F2, price, conditions và qualifier |
| Thông tin đợi khách | Số hộp dự kiến, khu vực giao hàng, thời điểm cần hàng và sự đồng ý gửi yêu cầu. | KPI của brief cho hai trường đầu. CRM kiểm ngày cần hàng và quyền phản hồi trong [missing_fields](../../../app/campaign_operations_crm.py). Hợp đồng tiếp nhận ghi cả ba trường và consent. |
| Khi nhận | Sales đối chiếu số hộp và địa bàn với phạm vi áp dụng, kiểm giá hiện hành trước khi báo. Thiếu một trường thì hỏi đúng trường đó. | F2, phạm vi brief và quyết định xử lý của editor |
| Khi cần Catalog | Chỉ chuyển phần cần xác minh nếu khách hỏi ngoài nguồn, ví dụ diện tích mỗi hộp hoặc hệ số tiêu âm. | F1/F2 chưa xác nhận hai đại lượng này |

Hai lựa chọn địa bàn trên form là địa điểm mô phỏng A/B. Chúng chỉ kiểm đường truyền dữ liệu. HN là phạm vi chiến dịch; địa bàn thực do khách cung cấp. Giá tham khảo lịch sử cần được xác nhận lại trước khi lập báo giá thật.

**Truy vết.** Brief 637b77e9-3112-4d30-8cec-50f92d927d2e, plan revision 1. [Nguồn WF-13 và facts](../campaign-engine/workforce/acoustic-panel/approved-inputs.json) · [Phạm vi plan và digest manifest](../campaign-engine/workforce/acoustic-panel/journey.json) · [Copy và SEO đã review](../campaign-engine/workforce/acoustic-panel/landing-review.json) · [Quyết định biên tập và schema form DEV](brief-content-seo.json).

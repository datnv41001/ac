# AI Marketing & Sales Company · Danh mục V2

**MS156 · Bản thiết kế.** Marketing tạo nhu cầu có nguồn. Sales tiếp nhận, xác minh và theo dõi cơ hội. RevOps đối soát kết quả kinh doanh và chuyển bằng chứng về hai phòng để quyết định việc tiếp theo. Ví dụ, khách yêu cầu báo giá tám hộp. Người điều phối cần biết ai đã nhận, còn thiếu điều kiện gì và khi nào cần xử lý. Chỉ ghi doanh thu sau khi giao dịch được xác nhận.

[Master Prompt V2.0, §6, §8 và §9](AMC-MASTER-PROMPT-V2.0.md) đặt phạm vi. [Lộ trình P00–P12](AMC-ROADMAP.md#ms146) nêu tiêu chí từng nghiệp vụ. [Danh mục máy đọc](../catalog/company/sales_revops.json) giữ mã, liên kết và giới hạn. [Sổ điều hành §0](AMC-AUTO-DEV-LEDGER.md) quyết định việc kế tiếp.

## Cách đọc con số

| Đối tượng | Nền V1 | Mục mở rộng | Tổng mục trong thiết kế |
|---|---:|---:|---:|
| Mô-đun | 49 | 6 | 55 |
| Vai trò AI | 37 | 5 | 42 |
| Quy trình | 24 | 6 | 30 |

Mã V1, kiểm thử và bằng chứng cũ được giữ nguyên. Trường `extends` chỉ đến các mục V1 có thể dùng lại. Nhóm mở rộng là đặc tả nghiệp vụ, có thể triển khai bằng cách nâng cấp thành phần hiện hữu. Tổng mục không đo mức hoàn thành, số nhân sự, số agent đang chạy hoặc số chức năng đã nghiệm thu. Trạng thái `specification_only` không cấp quyền dùng công cụ, giao việc, gửi tin, ký cam kết, chi tiền hoặc kết nối dữ liệu ngoài.

Đối chiếu [phân công V1](AMC-WORK-BREAKDOWN.md), [danh mục vai trò](../catalog/agent_roles.json), [quy trình V1](../catalog/workflows.json), [ma trận mô-đun](AMC-ACCEPTANCE-MATRIX.md), [ma trận quy trình](AMC-WORKFLOW-MATRIX.md) và [sổ năng lực có bằng chứng](evaluation/DEPARTMENT-CAPABILITY-REGISTER.md). Một phép thử của thành phần chỉ chứng minh trường hợp nó đã kiểm.

## Luồng phối hợp dự kiến

```mermaid
flowchart TD
  A["Marketing và Sales · mục tiêu, ICP, chỉ tiêu"] --> B["Marketing · nhu cầu, nguồn, đồng ý"]
  B --> C["Điều phối · kiểm trùng, phân công, hạn"]
  C --> D{"Sales có nhận việc?"}
  D -->|Từ chối có lý do| E["Marketing · xem lại đối tượng và điều kiện nuôi dưỡng"]
  D -->|Nhận| F["Sales · xác minh nhu cầu và tư vấn"]
  F -->|Chưa phù hợp| E
  F -->|Đủ tiêu chí và có người xác nhận| G["Sales · cơ hội, duyệt báo giá, kết quả"]
  G -->|Đơn đã xác nhận| H["Chăm sóc · hỗ trợ và xử lý phản hồi"]
  G --> I["RevOps · đối soát nguồn, chi phí, thắng thua"]
  H -->|Hủy hoặc hoàn| I
  E -->|Lý do và điều kiện còn thiếu| I
  I -->|Phản hồi theo kỳ| A
```

**Ví dụ đã có thể kiểm trong lab.** Yêu cầu báo giá (RFQ) xuất phát từ trang đích thử nghiệm. Marketing giao cho tài khoản có quyền. Sales nhận hoặc từ chối, điều phối đọc lại kết quả. Xem [ca trình duyệt từ trang SEO tới Sales](../tests/browser_seo_qualifiers.py), [kiểm hàng chờ và đổi người](../tests/test_campaign_role_desk.py) và [kiểm luồng RFQ trên PostgreSQL](../tests/test_sales_journey_reliability.py). Ca kiểm dùng dữ liệu tổng hợp. Chưa có căn cứ suy ra hiệu quả thương mại.

**Ranh giới quyết định.** Lead là nhu cầu có nguồn. MQL cần tiêu chí Marketing đã duyệt cho phân khúc. SQL cần Sales xác nhận phù hợp. Opportunity cần mã cơ hội, người phụ trách và bước tiếp theo. Trạng thái RFQ `qualified` chỉ xác nhận đủ dữ liệu theo biểu mẫu. Thao tác `accept` chỉ xác nhận đã nhận việc. Không suy ra danh tính người mua, quyền liên hệ tiếp, SQL hay giao dịch từ hai tín hiệu này.

## Sáu nhóm năng lực mở rộng

| Mã và phạm vi Master | Thành phần có thể dùng lại | Bằng chứng liên quan và phần cần xây |
|---|---|---|
| V2-M01 · §8.1–8.2 · Kế hoạch và tài khoản mục tiêu | MKT-01, MKT-02, MKT-05 | [ICP và rút nguồn](../tests/test_icp_profile.py), [chiến lược quý](../tests/test_quarter_strategy.py). [Chỉ tiêu theo đội và địa bàn](V2-W01.md) có đường thử với doanh nghiệp có nguồn. [Năng lực theo địa bàn](V2-M01.md) dựa trên giả định được duyệt cùng chỉ tiêu. Còn xác minh nhân sự và định danh pháp nhân. |
| V2-M02 · §8.3, §8.5, §9 · Tiếp nhận và đánh giá nhu cầu | AGY-01, AGY-02, MKT-13 | [Ghép lead có kiểm soát](../tests/test_lead_desk.py), [định tuyến RFQ](../app/campaign_role_desk.py). [Hạn phản hồi](V2-W02.md) là tùy chọn. [Điều phối](V2-R02.md) hiển thị việc cần làm theo quyền. [MQL và SQL](V2-M02.md) được kiểm theo từng phiếu đang mở. Cần quy định chủ dữ liệu CRM và lịch SLA cấu hình. |
| V2-M03 · §8.4, §8.6 · Tiếp cận và tư vấn | MKT-04, MKT-13 | [Dừng liên hệ khi rút đồng ý](../tests/test_contact_sequences.py), [so sánh có căn cứ](../tests/test_gtm_battlecard.py). [Nháp theo nhu cầu](V2-R03.md) được kiểm trong lab. [Biến thể theo lượng đặt](V2-M03.md) có kiểm nguồn. Còn thay thế khác sản phẩm và giới hạn tần suất đa kênh. |
| V2-M04 · §8.7 · Cơ hội và báo giá người mua | AGY-03, MKT-13 | [Báo giá dịch vụ agency](../tests/test_quotes.py) cung cấp cách quản lý phiên bản. [Báo giá người mua](V2-M04.md) kiểm giá, khai báo tồn, điều kiện thanh toán và quyền duyệt trong lab. Còn giao hàng, hạn mức, chiết khấu và thẩm quyền ký. |
| V2-M05 · §8.8 · Chăm sóc sau bán | SAA-09, AGY-06, MKT-13 | [Theo dõi sự cố](../tests/test_support_desk.py). [Hỗ trợ theo đơn](V2-W05.md) có [hàng đợi](V2-R04.md) với một phiếu mỗi đơn trong lab. [Khiếu nại](V2-M05.md) được xét độc lập theo đơn. Còn mở lại, gia hạn, mua lại và giá trị vòng đời. Thuê bao AMC thuộc sổ riêng. |
| V2-M06 · §8.9, §9 · RevOps | MKT-17, AGY-07 | [Điều chỉnh hoàn tiền theo kỳ](../tests/test_period_report.py), [giao dịch mô phỏng](../tests/test_campaign_operations.py). [Đối soát tháng](V2-W06.md) có [phản hồi theo nhóm và đối chiếu bút toán](V2-R05.md) trong lab. [Chi phí phục vụ](V2-M06.md) gắn với từng đơn đã xử lý và duyệt độc lập. [Dự báo đầu kỳ](V2-M06-FORECAST.md) cần người duyệt độc lập trước khi sang tháng. Lịch sử lấy bản cuối trong tối đa sáu tháng, tổng hợp sai lệch của các tháng đã kết thúc đủ dữ liệu và cho mở từng bút toán để kiểm doanh thu của một đơn qua nhiều tháng. Xếp các đơn có số ròng âm. Tách biến động doanh thu giữa hai tháng liền kề thành bán hàng và điều chỉnh do hoàn, hủy, sửa giá. Phân tích phần bán theo số đơn và bình quân mỗi đơn. Xem xu hướng sáu tháng và so hai kỳ sáu tháng liền nhau khi đủ chứng từ, loại tháng đang chạy khỏi so sánh. Đối chiếu tác động của số đơn và bình quân với thay đổi tiền bán và doanh thu ròng. Tách điều chỉnh hai kỳ thành hoàn tiền, hủy đơn, sửa giá tăng và giảm. Tìm cặp tháng có chênh lệch điều chỉnh lớn nhất và truy bút toán từng tháng đã duyệt. Xếp hạng ba đơn theo chênh lệch điều chỉnh, đối chiếu tổng tăng, giảm và phần còn lại. Còn đối chiếu chứng từ ngoài hệ thống. |

## Vai trò, người nhận và điều kiện nghiệm thu

Năm vai trò logic hỗ trợ người ra quyết định. Mỗi vai trò kế thừa chuyên môn V1 được ghi trong `roles[].extends`. Các mã này chưa có công cụ thực thi riêng.

| Vai trò | Đầu ra và người quyết định |
|---|---|
| V2-R01 · [Lập kế hoạch Sales](V2-R01.md) | Trưởng Sales được phân công theo thương hiệu lập đề xuất theo tài khoản có nguồn. Quản trị viên khác duyệt. Còn đánh giá năng lực đội. |
| V2-R02 · [Điều phối cơ hội](V2-R02.md) | Sales lọc theo hạn và dữ liệu thiếu. Điều phối viên thấy phiếu cần giao hoặc cần kiểm tra quyền. |
| V2-R03 · [Tư vấn bán hàng](V2-R03.md) | Sales kiểm nhu cầu, phương án theo bậc số lượng và căn cứ giá. Người khác duyệt báo giá. |
| V2-R04 · [Theo dõi sau bán](V2-R04.md) | Người phụ trách giao lại phiếu mất phân công. Dịch vụ theo dõi từng đơn và xác nhận khi xử lý xong. |
| V2-R05 · [Phân tích RevOps](V2-R05.md) | Hai phòng nhận số thắng thua theo nhóm lý do. Chỉ chủ workspace và quản trị viên xem bảng đối soát tiền theo nguồn. |

Cột bước giữ số thứ tự trong §9. Đây là các tiêu chí để thử khi phát triển và nghiệm thu từng quy trình.

| Quy trình và bước §9 | Mô-đun và vai trò | Đầu ra, người nhận và ca đối chứng |
|---|---|---|
| V2-W01 · 1–2 · [Mục tiêu chung](V2-W01.md) | V2-M01 · V2-R01, V2-R05 | Trưởng Sales nhận chỉ tiêu và danh sách tài khoản. Tổng đã giao cộng phần chưa phân bổ phải khớp mục tiêu. Đổi vùng giữ lịch sử. |
| [V2-W02 · 3–7 · Bàn giao RFQ](V2-W02.md) | V2-M02 · V2-R02 | Sales được cấp quyền nhận phiếu. Phải phân biệt hai người dùng cùng máy, ngăn người cũ nhận sau khi đổi và không tạo phiếu mới khi gửi lại. |
| V2-W03 · 8–9 · [Xác minh và tư vấn](V2-W03.md) | V2-M02, V2-M03 · V2-R02, V2-R03 | Người tư vấn nhận câu hỏi còn thiếu và phương án có điều kiện. Rút đồng ý chặn tiếp cận. Mất nguồn chặn cam kết. |
| V2-W04 · 10 · [Cơ hội và báo giá](V2-W04.md) | V2-M04 · V2-R02, V2-R03 | Quản lý thương mại nhận báo giá phiên bản và lý do thắng thua. Thiếu giá hoặc tồn chỉ cho nháp. Đổi giá cần duyệt lại. Thử lại không sinh đơn trùng. |
| V2-W05 · 11 · [Trả nuôi dưỡng và hỗ trợ](V2-W05.md) | V2-M03, V2-M05 · V2-R02, V2-R04 | Marketing nhận lý do trả lại, bộ phận chăm sóc nhận yêu cầu gắn đơn. Từ chối tiếp thị vẫn cho phép hỗ trợ theo đúng quyền. |
| V2-W06 · 12–15 · [Đối soát và phản hồi](V2-W06.md) | V2-M01, V2-M06 · V2-R05, V2-R01 | Marketing và trưởng Sales nhận báo cáo theo kỳ. Đếm mỗi cơ hội đóng một lần, để trống tỷ lệ thắng nếu chưa có cơ hội đóng. Theo dõi nguồn thiếu và hoàn tiền riêng. So doanh thu ròng với dự báo duyệt trước kỳ và với mốc riêng từ tháng trước. |

## Kiểm soát bàn giao

```mermaid
flowchart LR
  A["Nguồn và định danh"] --> B{"Đúng phạm vi, quyền và phiên bản?"}
  B -->|Không| C["Dừng, ghi lý do và giao xác minh"]
  B -->|Có| D{"Đã ghi cùng lệnh?"}
  D -->|Cùng nội dung| E["Trả biên nhận trước"]
  D -->|Khác nội dung| C
  D -->|Lệnh mới| F["Ghi quyết định và biên nhận"]
  F --> G["Người nhận xác nhận hoặc trả lý do"]
```

- **Phạm vi.** Đối chiếu tenant, client, brand, campaign, plan và entity. Bảo toàn mã RFQ, nguồn, thời gian, trạng thái, người phụ trách, dữ liệu cần thiết và quyền truy cập. Ghi tiêu chí nhận, điều kiện từ chối, cách xử lý lỗi, mã chống trùng, nhật ký và kết quả xác nhận theo `handoff`.
- **Đồng thời và mất kết nối.** Khi lệch phiên bản, đọc lại trước khi quyết định. Nếu mất phản hồi, tra biên nhận trước khi thử lại. Kiểm lại quyền khi đổi người, rút đồng ý hoặc hết hiệu lực nguồn.
- **Nguồn chính thức.** AMC giữ bản duyệt nội bộ và nhật ký RFQ mô phỏng. Khi doanh nghiệp có CRM hoặc ERP, xác nhận hệ chủ và quyền từng trường trước tích hợp. Dự kiến CRM quản lý Contact, Account, Opportunity. ERP cung cấp tồn kho, hạn mức, đơn và thanh toán. Không tự đồng bộ, ghi ra ngoài hay xác nhận dữ liệu thiếu.
- **Đối soát.** Tách doanh thu đã xác nhận, phần chưa quy nguồn, hủy, hoàn, chi phí phục vụ, chi truyền thông và thuê bao AMC. Đối soát tài chính không khôi phục quyền đã rút. Xem [giới hạn khôi phục](evaluation/bounded-operations/RESTORE.md) và [cổng phát hành](SECURITY_AND_GA_BLOCKERS.md).

## Tiếp quản và kiểm tra trên máy khác

1. Theo [hướng dẫn máy mới](AMC-START-ON-ANOTHER-MACHINE.md). Đối chiếu SHA được bàn giao, môi trường, quyền và khóa. Đọc quy chế, sổ hiện hành cùng bằng chứng gần nhất. Dùng dữ liệu thử đã được phép.
2. Chạy `python -X utf8 scripts/work_order_context.py --lookup V2-W02` để xem bàn giao RFQ, người nhận và phần còn thiếu. Từ checkout, mở [JSON kỹ thuật](../catalog/company/sales_revops.json). Chọn mã quy trình, lần theo `modules`, `roles`, `extends`, `section_9_steps`, `acceptance` và `gap`. Mở mã trong `modules[].app` và đúng hàm kiểm thử trong `modules[].tests` để xác định phần đã có. Không dùng danh mục thay cho kết quả chạy.
3. Trong phiên đã đăng nhập ở môi trường phát triển, gọi `GET /api/catalog/company` bằng cơ chế xác thực hiện có. Phản hồi gồm `status`, `baseline`, `extension` và `totals`. Kiểm `status = specification_only`, số mục nền và mở rộng khớp bảng trên, `totals.modules = 55`, `totals.roles = 42`, `totals.workflows = 30`. Phiên chưa xác thực phải bị từ chối. API lược bỏ đường dẫn mã và hàm thử ở các mô-đun mở rộng. Không đưa token vào tài liệu hay bằng chứng.
4. Nếu số lượng, mã tham chiếu hoặc trạng thái lệch, đối chiếu phiên bản đang phục vụ với checkout trước khi tiếp tục. Khi mở rộng tiếp, ghi quyết định, tác động, tiêu chí, bằng chứng và phiên bản theo §6. Không tự sửa điều lệ bảo vệ hoặc nâng trạng thái triển khai.

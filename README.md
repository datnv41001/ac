# AI Marketing & Sales Company · V2.0

[![Kiểm thử](https://github.com/datnv41001/ac/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/datnv41001/ac/actions/workflows/ci.yml)
[Chạy thử](docs/SERVER.md) · [Bản đồ nghiệp vụ](docs/COMPANY-V2.md) · [Lập trình](docs/DEVELOPMENT.md) · [Bàn giao cho AI](HANDOFF.md)

Ứng dụng cho đội nội bộ và agency theo dõi một nhu cầu từ chiến dịch đến lúc Sales phản hồi. Marketing chuẩn bị nội dung có nguồn và người duyệt. Hai phòng [phân loại Lead, MQL, SQL](docs/V2-M02.md) và [kiểm tra hạn cùng người phụ trách](docs/V2-R02.md) cho từng yêu cầu báo giá (RFQ). [Nháp tư vấn](docs/V2-R03.md) giúp Sales [so sánh biến thể](docs/V2-M03.md) nếu khách đặt dưới mức tối thiểu. [Báo giá người mua](docs/V2-M04.md) có bước kiểm tra điều kiện thanh toán và duyệt độc lập. [Trưởng Sales được phân công](docs/V2-R01.md) [phân bổ chỉ tiêu quý](docs/V2-W01.md) theo doanh nghiệp có nguồn và [kiểm tra năng lực từng địa bàn](docs/V2-M01.md). Sau bán, [khiếu nại](docs/V2-M05.md) theo đúng đơn được chuyển cho quản lý độc lập. RevOps đối soát doanh thu và [chi phí phục vụ theo đơn](docs/V2-M06.md) từng tháng, đối chiếu [dự báo, tác động của số đơn và bình quân mỗi đơn lên tiền bán giữa hai kỳ sáu tháng, hoàn tiền, hủy đơn, sửa giá, cặp tháng biến động mạnh nhất, ba đơn chi phối chênh lệch và các đơn giảm doanh thu nhiều nhất](docs/V2-M06-FORECAST.md).

```mermaid
flowchart LR
  G["Mục tiêu quý và ICP"] --> P["Giao chỉ tiêu theo đội và vùng"]
  G -.-> M
  M["Marketing<br/>Brief và nội dung"] --> Q{"QA duyệt?"}
  Q -->|Sửa| M
  Q -->|Đạt| L["Lead và RFQ"]
  L --> T{"Đủ thông tin?"}
  T -->|Thiếu| V["Sales kiểm nguồn và tư vấn theo nhu cầu"] --> T
  T -->|Đủ| D["Điều phối giao người và hạn"] --> S{"Sales nhận?"}
  S -->|Từ chối| M
  S -->|Nhận| O["Cơ hội và báo giá"]
  O -.-> C["Đơn hàng và hàng đợi hỗ trợ"]
  C -.-> R["RevOps đối soát nguồn và phản hồi"]
  R -.-> M
```

Nét liền mô tả các bước có thể kiểm tra riêng trong lab. Nét đứt là kết nối còn phải hoàn thiện. Sales nhận việc chưa có nghĩa là đã bán hàng. Chỉ ghi nhận doanh thu khi có chứng từ và nguồn được phép.

| Phạm vi thiết kế | Module | Vai trò | Quy trình |
|---|---:|---:|---:|
| [Mốc V1](docs/AMC-WORK-BREAKDOWN.md) | 49 | 37 | 24 |
| [Bổ sung Sales và RevOps](catalog/company/sales_revops.json) | 6 | 5 | 6 |
| **Tổng V2.0** | **55** | **42** | **30** |

Sau đăng nhập, `GET /api/catalog/company` trả danh mục thiết kế. [Ma trận kiểm thử V1](docs/AMC-WORKFLOW-MATRIX.md) có 24/24 quy trình đã kiểm cả đầu ra và bước kiểm kế tiếp trong lab, gồm [duyệt sửa JSON-LD theo URL và SKU](docs/WF-11.md). [WF-01](docs/WF-01.md) đối chiếu từng yêu cầu báo giá với lead. [WF-02](docs/WF-02.md) kiểm rút quyền ảnh mẫu trong Studio. Trong lab, Sales [nhận phiếu đã đối chiếu](docs/V2-W02.md), [xem câu hỏi và kiểm nguồn tư vấn](docs/V2-W03.md). Rút quyền báo giá dừng xử lý giá trên phiếu đó. [Báo giá từng phiên bản](docs/V2-W04.md) cần nguồn giá, tồn kho và phê duyệt độc lập trước khi chốt đơn thử. [Marketing nhận phản hồi, dịch vụ nhận phiếu theo đơn](docs/V2-W05.md). Quyền nhận ưu đãi và quyền hỗ trợ tách riêng. [Theo dõi sau bán](docs/V2-R04.md) giúp tìm theo mã đơn và giao lại phiếu còn mở. [Đối soát tháng](docs/V2-W06.md) tách quyền xem tiền. [Phản hồi RevOps](docs/V2-R05.md) giúp Marketing xem nhóm lý do thắng thua và quản trị viên kiểm tra từng nguồn doanh thu.

## Chạy thử trên máy mới

Dùng Python 3.12 và Docker Engine có Compose v2 trên máy riêng, cổng 8000 trống. Với gói ZIP đã giải nén, chỉ chạy dòng cuối.

```bash
git clone --depth 1 --single-branch --branch main https://github.com/datnv41001/ac.git
cd ac
python3 scripts/start_server.py
```

Mở [giao diện](http://127.0.0.1:8000/). Kiểm bằng `python3 scripts/start_server.py --status`. Đọc [hướng dẫn máy chủ](docs/SERVER.md) trước khi dùng dữ liệu cũ. Tạo ZIP từ commit hiện tại bằng `python3 scripts/package_server.py dist` trong bản Git.

**Chỉ dành cho phát triển.** Hộp thư mô phỏng, không tự bật mô hình, gửi tin, ghi CRM hoặc chi tiền. [Điều kiện phát hành](docs/SECURITY_AND_GA_BLOCKERS.md) còn mở. Xem [quyền sử dụng](LICENSE-STATUS.md).

## Phát triển và tiếp quản

- Với môi trường Python đã [cài đặt](docs/DEVELOPMENT.md), dùng `python -m uvicorn app.main:app --no-proxy-headers --host 127.0.0.1 --port 8000` để thử trên SQLite.
- [Actions](.github/workflows/ci.yml) kiểm nhanh khi đẩy mã lên `main`. PR, tag và **Run workflow** chạy bộ đầy đủ. [Phạm vi và cách đọc kết quả](docs/DEVELOPMENT.md#ci).
- AI đọc [AGENTS](AGENTS.md), [quy chế](docs/AMC-AUTO-DEV-INSTRUCTIONS.md), [Master Prompt V2.0](docs/AMC-MASTER-PROMPT-V2.0.md) và [toàn bộ sổ](docs/AMC-AUTO-DEV-LEDGER.md). Lấy việc từ mục 0. Theo [hướng dẫn máy mới](docs/AMC-START-ON-ANOTHER-MACHINE.md), kiểm SHA tin cậy bằng `python -B -X utf8 scripts/amc_takeover.py --expect "$EXPECTED_SHA"` trước khi ghi.

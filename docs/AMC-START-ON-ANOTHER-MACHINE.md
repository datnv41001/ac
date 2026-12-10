# Tiếp tục AMC trên máy khác

Lấy nhánh làm việc duy nhất của dự án.

```sh
git clone --branch main --single-branch https://github.com/datnv41001/ac.git ac
cd ac
git status --short --branch
git rev-parse HEAD
```

Trên máy đã có checkout sạch của `main`, chạy `git pull --ff-only origin main`. Nếu có sửa đổi cục bộ hoặc lịch sử phân kỳ, kiểm tra và bảo toàn công việc trước khi đồng bộ.

Đọc [HANDOFF](../HANDOFF.md) và [lộ trình](AMC-ROADMAP.md) ngay trên main. [README](../README.md) mô tả cách thiết lập ứng dụng. Bước tiếp theo là đối chiếu tài liệu Strategy Hà Nội với kế hoạch v1 đã duyệt xuyên suốt tạo tài liệu, QA và bàn giao. Tài liệu Đà Nẵng cùng tên còn chờ QA.

| Phần có thể đọc từ checkout này | Mốc nguồn |
|---|---|
| [Giao diện và luồng bàn giao](../tests/browser_workspace_journey.py) | e3a5e998 |
| [Sales Advice](../research/sales_advice/README.md) | 8542ca20 |
| [Hàng đợi Catalog](../research/sales_advice/CATALOG-QUEUE-ORDER.md) | fb36a00c |
| [Kiểm tra CTA và nguồn SKU](../research/sales_advice/CARTON-VERIFY.md) | 214a180f |
| [Lộ trình nghiệp vụ](AMC-ROADMAP.md) | 0dfb3090 |

Dữ liệu vận hành và thông tin đăng nhập do chủ sở hữu cấp riêng. H801 giữ WORK_ORDER_PENDING.

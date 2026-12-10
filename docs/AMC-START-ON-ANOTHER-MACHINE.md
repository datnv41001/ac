# Tiếp tục AMC trên máy khác

Lấy giao diện nội bộ và luồng Hà Nội đã được reviewer kiểm trên máy tính và điện thoại mô phỏng.

```sh
git clone --branch research/amc-workspace-focus https://github.com/datnv41001/ac.git ac
cd ac
git rev-parse HEAD
```

Commit giao diện là `e3a5e9982f2dfe91fde2806226ee1e83a9004b85`. Đọc `HANDOFF.md` ở nhánh này trước khi tiếp tục. Bước tiếp theo là kiểm tra một tài liệu Strategy thật sự được tạo từ v1 Hà Nội đã duyệt và truy ngược được revision từ bản bàn giao. Đà Nẵng đang chờ QA.

| Công việc | Nhánh | Mốc tiếp quản |
|---|---|---|
| Giao diện, Landing Mộc, Chiến dịch, QA và Bàn giao | research/amc-workspace-focus | e3a5e998 |
| Candidate Sales Advice và các ca DEV | research/amc-sales-measure-and-grant | 8542ca20 |
| Hàng đợi Catalog và thứ tự phiếu còn quyền | research/amc-catalog-queue-order | fb36a00c |
| Biên bản kiểm tra CTA và nguồn SKU | docs/amc-editor-claim-02-review | 214a180f |
| Lộ trình chi tiết | docs/amc-project-roadmap | docs/AMC-ROADMAP.md |

Một lần clone thông thường tải các nhánh công khai. Dùng `git branch --remotes` để tìm nhánh, `git switch <tên-nhánh>` để đổi công việc, hoặc `git show origin/docs/amc-project-roadmap:docs/AMC-ROADMAP.md` để đọc lộ trình ngay tại nhánh giao diện. Đọc `README.md` của nhánh đang làm để thiết lập môi trường tương ứng. Nguồn riêng của reviewer, thông tin đăng nhập và dữ liệu vận hành do chủ sở hữu cấp riêng. H801 còn WORK_ORDER_PENDING.

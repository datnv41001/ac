# Tiếp quản AI Marketing & Sales Company · V2.0

**Bắt đầu bằng [hướng dẫn máy mới](docs/AMC-START-ON-ANOTHER-MACHINE.md).** Đọc [AGENTS](AGENTS.md), [quy chế](docs/AMC-AUTO-DEV-INSTRUCTIONS.md), [prompt nguyên văn](docs/AMC-MASTER-PROMPT-V2.0.md) và [trọn sổ](docs/AMC-AUTO-DEV-LEDGER.md). Không cần chat cũ. Chỉ mục 0 sổ xác định việc kế tiếp. Đối chiếu nhật ký A, bằng chứng, quyền và SHA trước khi làm.

## MS147 · thay cơ chế tiếp quản ngày 27/12/2026

Chủ dự án chuyển quy chế trong repo sang V2.0. Dùng `scripts/amc_takeover.py` để kiểm bản nhận. Một điều phối giữ `RUN.lock`. Điều phối có thể dành phạm vi và tài nguyên cho từng đội, tách thời điểm tích hợp và ghi sổ qua `scripts/auto_lab.py`. [Cú pháp và điều kiện](docs/AMC-AUTO-DEV-INSTRUCTIONS.md). Quyền remote, CI, lịch thật, cài đặt và nghiệm thu phải được xác minh riêng. Mọi hướng dẫn trước MS147 về việc tiếp theo, quyền Git, đường dẫn và lịch chỉ mô tả thời điểm cũ.

## 27/12/2026 · AD-13 · MS146 · bàn giao báo giá

Từ main `7828c1be`, mở **Chiến dịch → Bàn giao nghiệp vụ**, chọn chiến dịch được phân quyền rồi chọn **Điều phối Marketing** hoặc **Người phụ trách kinh doanh**. Khi có yêu cầu báo giá, dùng **Lọc hồ sơ bàn giao** để tìm việc chờ nhận, đã nhận chưa báo giá hoặc đã từ chối. Nếu một yêu cầu đã nhận rồi bị từ chối, mở nhóm cuối để đọc cả hai lý do. Bộ lọc giữ bản đang nhập. Nếu đổi chiến dịch và chọn **Ở lại**, thẻ đang sửa hiện lại. Khi quyền thay đổi, làm mới workspace để đọc lại quyền. Quyền ghi do máy chủ kiểm tra theo từng yêu cầu.

Bản thử dùng dữ liệu tổng hợp, chưa đo người dùng thật. Không thay đổi API, migration hay quyền. Đối chiếu [sổ mục 0 và 8](docs/AMC-AUTO-DEV-LEDGER.md), [nhật ký](docs/AMC-AUTO-DEV-ARCHIVE.md) và [bản đồ P00–P12](docs/AMC-ROADMAP.md#ms146). Xem tests/test_campaign_role_desk.py và tests/browser_role_desk.py. Khi cần lùi, hoàn nguyên riêng thay đổi tính năng sau khi kiểm tra phụ thuộc và quyền, giữ nguyên hồ sơ bằng chứng. Bản thử tách biệt của lượt 145 chưa được nhập.

## 2. Chạy bằng Docker từ một checkout sạch

Đây là đường dẫn cho người vận hành ứng dụng có quyền thiết lập riêng. Xem [README](README.md#docker--postgres-development-not-production). Điều phối tự động chỉ dùng lab đã cấp và quy trình [máy mới](docs/AMC-START-ON-ANOTHER-MACHINE.md).

## Chạy AI Workforce trên máy mới

Chỉ dùng model và lab đã duyệt với ngân sách, dữ liệu tổng hợp và giới hạn trong phiếu. Xem [hợp đồng](docs/ADR-005-AI-WORKFORCE.md). Không tự tải model khi đọc dự án.

## Lịch sử bàn giao đến MS146

Toàn bộ văn bản gốc, hướng dẫn chi tiết theo schema, các lần thử và kết luận trước chuyển đổi được bảo toàn lịch sử tại `git show 6e8ceb0ac6470c418d7f803d6bd91f0a190602d5:HANDOFF.md`. Dùng [lưu trữ](docs/AMC-AUTO-DEV-ARCHIVE.md) và [bản đồ tri thức](docs/KNOWLEDGE_MAP.md) để tra các kiểm chứng. Không khởi động công việc từ mốc cũ.

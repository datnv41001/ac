"""r64: record the sandbox support desk in the two status documents (exact anchors, each found once)."""
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def patch(relative, pairs):
    path = repo / relative
    text = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in text
    body = text.replace("\r\n", "\n")
    for old, new in pairs:
        assert body.count(old) == 1, (relative, old[:50], body.count(old))
        body = body.replace(old, new)
    path.write_bytes(body.replace("\n", "\r\n").encode("utf-8") if crlf else body.encode("utf-8"))
    print("patched", relative)


patch("docs/PR9-TRACEABILITY.md", [(
    "| SAA-09 | Support/Admin | not_started | — | Quy trình support, incident, SLA | mở |",
    "| SAA-09 | Support/Admin | in_progress | [API](../app/support_desk.py) · [phép thử API](../tests/test_support_desk.py) · "
    "[hành trình Chromium](../tests/browser_support_desk.py); chạy cục bộ trên `main` nội bộ ngày 13/12/2026, chưa có URL CI | "
    "Sự cố, owner, SLA và điều kiện khôi phục mới có trong sandbox, chưa nghiệm thu; help center, ticket, thông báo quá hạn và mức SLA cam kết còn mở | mở |",
)])

patch("docs/IMPLEMENTATION_STATUS.md", [(
    "**Sau #73 · ACCEPTED cho hồ sơ preflight, AMC-OPS-QUAL-01A BLOCKED.**",
    "**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày 13/12/2026.** Một sự cố được báo có owner, hai hạn theo mức "
    "và các điều kiện khôi phục phải được xác nhận trước khi đóng; có trang trong workspace và phép thử âm liên tenant, liên khách. "
    "Đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; chưa chạy trên CI, chưa nghiệm thu, mức tối đa L3 trong lab. "
    "Help center, ticket, thông báo quá hạn và mức SLA cam kết còn mở. "
    "[API](../app/support_desk.py) · [Phép thử](../tests/test_support_desk.py) · [Hành trình Chromium](../tests/browser_support_desk.py)\n\n"
    "**Sau #73 · ACCEPTED cho hồ sơ preflight, AMC-OPS-QUAL-01A BLOCKED.**",
)])

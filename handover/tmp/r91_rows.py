"""Run 91, write: update the SAA-09 rows of docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md (model: the AGY-03 rows of run 86).
Every anchor must occur exactly once; the newline style of each file is kept. --dry prints the new lines and writes nothing.
Usage: r91_rows.py <repo> <out> [--dry]"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
REPORT = []

EDITS = {
    "docs/IMPLEMENTATION_STATUS.md": [
        ("**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-06` đóng ở mức L3 trong lab.**",
         "**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày 13/12/2026 và 14/12/2026; mục `AD-06` đóng ở mức L3 trong lab, mục `AD-57` đóng ở mức L3 trong lab.**"),
        ("Chưa chạy trên CI. Phần chưa làm, ghi ở hạng mục riêng: help center, ticket, thông báo quá hạn, feature flag, cấu hình model, giá nội bộ.",
         "Chưa chạy trên CI. Mục `AD-57` (ngày 14/12/2026) thêm phần ngoài tín hiệu nghiệm thu, cũng ở mức L3 trong lab: trung tâm trợ giúp, "
         "phiếu hỗ trợ nối lên sự cố và cờ tính năng theo tenant; phép thử âm liên tenant, liên khách và dưới SQL thô đạt trên SQLite và "
         "PostgreSQL lab, hành trình Chromium hai phép thử đạt ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím. Phần chưa làm, ghi ở "
         "hạng mục riêng: thông báo quá hạn, cấu hình model, connector, giá nội bộ; cờ tính năng mới là cấu hình được lưu, chưa có mã sản "
         "phẩm nào đọc. Tài liệu: [SAA-09 ngoài tín hiệu nghiệm thu](SUPPORT-OPERATIONS.md)."),
        ("[API](../app/support_desk.py) · [Phép thử](../tests/test_support_desk.py) · [Hành trình Chromium](../tests/browser_support_desk.py)",
         "[API](../app/support_desk.py) · [Phép thử](../tests/test_support_desk.py) · [Hành trình Chromium](../tests/browser_support_desk.py) · "
         "[API trợ giúp và phiếu](../app/support_ops.py) · [API cờ tính năng](../app/support_flags.py) · [Phép thử](../tests/test_support_ops.py) · "
         "[Phép thử cờ](../tests/test_support_flags.py) · [Hành trình Chromium](../tests/browser_support_ops.py)"),
        ("sự cố và điều kiện khôi phục của SAA-09 ở mục `AD-06`), chưa nghiệm thu.",
         "sự cố và điều kiện khôi phục của SAA-09 ở mục `AD-06`, trung tâm trợ giúp, phiếu hỗ trợ và cờ tính năng ở mục `AD-57`), chưa nghiệm thu."),
    ],
    "docs/PR9-TRACEABILITY.md": [
        ("[hành trình Chromium](../tests/browser_support_desk.py); chạy cục bộ trên `main` nội bộ ngày 13/12/2026, chưa có URL CI",
         "[hành trình Chromium](../tests/browser_support_desk.py) · [API trợ giúp và phiếu](../app/support_ops.py) · "
         "[API cờ tính năng](../app/support_flags.py) · [phép thử](../tests/test_support_ops.py) · [phép thử cờ](../tests/test_support_flags.py) · "
         "[hành trình Chromium](../tests/browser_support_ops.py) · [tài liệu](SUPPORT-OPERATIONS.md); chạy cục bộ trên `main` nội bộ ngày "
         "13/12/2026 và 14/12/2026, chưa có URL CI"),
        ("sáng và tối, bằng bàn phím); chưa nghiệm thu; help center, ticket, thông báo quá hạn, feature flag, cấu hình model và giá nội bộ còn mở ở hạng mục riêng;",
         "sáng và tối, bằng bàn phím); mục `AD-57` đóng ngày 14/12/2026 (trung tâm trợ giúp, phiếu hỗ trợ nối lên sự cố, cờ tính năng theo tenant; "
         "phép thử âm liên tenant, liên khách và dưới SQL thô; hành trình Chromium hai phép thử đạt ở 1440 px, 820 px và 390 px, sáng và tối, bằng "
         "bàn phím); chưa nghiệm thu; thông báo quá hạn, cấu hình model, connector và giá nội bộ còn mở ở hạng mục riêng;"),
    ],
}

problems = 0
for name, edits in EDITS.items():
    raw = (repo / name).read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    before = text.count("\n")
    for old, new in edits:
        hits = text.count(old)
        REPORT.append(f"{name}: anchor x{hits} :: {old[:70]}…")
        if hits != 1:
            problems += 1
            continue
        text = text.replace(old, new)
    REPORT.append(f"{name}: lines {before} -> {text.count(chr(10))}; crlf={crlf}")
    if not DRY and not problems:
        (repo / name).write_bytes(text.replace("\n", "\r\n").encode("utf-8") if crlf else text.encode("utf-8"))
    if DRY:
        for line in text.split("\n"):
            if "AD-57" in line:
                REPORT.append("NEW >> " + line)
out.write_text("\n".join(REPORT) + "\n", encoding="utf-8")
print(f"problems {problems}; lines {len(REPORT)}; dry={DRY}")

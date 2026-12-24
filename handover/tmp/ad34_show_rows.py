"""Print the ledger rows that closing AD-34 will touch. Read-only. Usage: ad34_show_rows.py <repo>"""
import sys
from pathlib import Path
repo = Path(sys.argv[1])
for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"):
    rows = (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
    print(f"##### {name}: {len(rows)} lines")
    for i, line in enumerate(rows):
        head = line[:70]
        if name.endswith("LEDGER.md"):
            take = line.startswith(("| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Lịch |", "| Sàn test |", "| Lượt đã lấy khóa", "| Trong đó có tiến triển |", "| Lượt có tiến triển", "| Lượt không có khóa",
                                    "| AD-34 |", "| Hạng mục của vòng tự động |", "| Kiểm thử |", "| Kế tiếp |", "| M2", "## 9.", "**Checkpoint cho lượt kế", "### AD-34", "### Chưa có phiếu", "## 8.", "## 10.", "## 12.", "## 13."))
        else:
            take = line.startswith(("## ", "### ", "| Lượt |", "| 2026-12-11, 19:40", "| Bộ test |", "| 2026-12-11 | AD-46", "| 2026-12-11 | Đóng AD-25"))
        if take:
            limit = 520 if "Hạng mục đang làm" in head or head.startswith(("| AD-34", "| M2", "| 2026-12-11", "### ")) else 300
            print(f"{i + 1}: {line[:limit]}{' …' if len(line) > limit else ''}")

"""Run 79: the rows of the ledger the closing of AD-56 will touch, printed from the working file with their line numbers —
whole rows where the closing rewrites the text, the head only where it changes the beginning.
Usage: r79_rows.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
WHOLE = ("| HEAD của `main` |", "| Hạng mục đang làm |", "| Việc kế |", "| Lịch |", "| Lượt trước |", "| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |",
         "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |", "| Lượt BUSY hoặc BLOCKED: không có khóa |", "| Lượt có tiến triển từ review 8 gần nhất |",
         "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Hạng mục của vòng tự động |", "| Giai đoạn |", "| Kiểm thử |", "| Giá trị đang tạo |", "| Kế tiếp |")
HEAD = {"| Milestone |": 900, "| Sàn test |": 1100, "| Fingerprint runtime |": 1300}
lines = [f"ledger rows: {len(rows) - 1} lines"]
lines.append("===== every row prefix of lines 1-45 and 384-419 (first 70 chars)")
lines += [f"{n}\t{row[:70]}" for n, row in enumerate(rows, 1) if (n <= 45 or 384 <= n <= 419) and row.strip()]
lines.append("===== whole rows")
for prefix in WHOLE:
    found = [(n, row) for n, row in enumerate(rows, 1) if row.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    lines.append(f"===== {found[0][0]}\t{prefix}")
    lines.append(found[0][1])
lines.append("===== heads")
for prefix, width in HEAD.items():
    found = [(n, row) for n, row in enumerate(rows, 1) if row.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    lines.append(f"===== {found[0][0]}\t{prefix} (head {width}, whole length {len(found[0][1])})")
    lines.append(found[0][1][:width])
    lines.append("... TAIL: " + found[0][1][-500:])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written")

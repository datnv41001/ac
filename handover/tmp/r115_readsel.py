"""Run 115: the part of the reading copy that carries rendered values: every word-span line of the changed ledger rows, the section 9
row's spans, the review block, the journal row and the measurement row of the archive (cut to <width> characters a line).
Usage: r115_readsel.py <reading copy> <out> <width>"""
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
width = int(sys.argv[3])
out, section, keep = [], "LEDGER", False
for line in lines:
    if line.startswith("##### "):
        head = line[:200]
        out.append(head)
        keep = any(k in line for k in ("| Lịch |", "| Lượt trước |", "| Việc kế |", "| Kế tiếp |", "| AD-59 |", "| Chờ chủ dự án |", "ra 32", "lượt 66", "Hạng mục của vòng tự động |"))
        continue
    if line.startswith(("**Review quản trị", "Phạm vi:", "1. **Giá trị", "2. **Thời gian", "3. **Vấn đề", "4. **Quá phức tạp", "5. **Đào sâu", "6. **Chức năng", "7. **Test chỉ", "8. **Đơn giản", "9. **Chuyển", "10. **Đổi cách",
                        "| 2026-12-15, 23:05 đến", "| Cửa sổ tám lượt của review quản trị lần thứ 14", "| 15/12/2026 | Chia `AD-59`", "| 15/12/2026 | Giá của ba gói", "| 15/12/2026 | Thuế là dữ liệu", "| 15/12/2026 | Tính tiền theo tỷ lệ mới",
                        "| 15/12/2026 | Cổng thanh toán là", "| 15/12/2026 | Nhắc nợ là lịch", "| 15/12/2026 | Hoàn tiền và tín dụng", "| 15/12/2026 | Mỗi phần của `AD-59`", "| 15/12/2026 | Tính tiền theo tỷ lệ và xem trước",
                        "| 15/12/2026 | Nhắc nợ và thử lại", "| 15/12/2026 | Hóa đơn thuế", "| 1. Task ID |", "| 5. Current baseline", "| 14. Required evidence", "| 15. Stop, rollback", "163. ", "162. ")):
        out.append(line[:width] + (f" …(+{len(line) - width})" if len(line) > width else ""))
        continue
    if line.startswith(("[insert]", "[delete]", "[replace]")) and keep:
        out.append(line[:width])
    elif line.startswith("|") and keep and not line.startswith(("|---",)):
        out.append("ROW HEAD: " + line[:300])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "lines;", sum(len(x) for x in out), "chars")

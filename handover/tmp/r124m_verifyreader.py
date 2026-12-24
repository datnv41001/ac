"""Run 124 (main session): verify by command the findings of the ledger reader that run 124 may act on (read-only).
Usage: r124m_verifyreader.py <repo>"""
import re
import sys
from pathlib import Path

led = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
print("split elements", len(led), "| last empty:", led[-1] == "")
L = {n: led[n - 1] for n in (15, 16, 17, 18, 21, 39, 193, 247, 254, 378, 405)}


def show(n, needle, width=170):
    line, at = L[n], L[n].find(needle)
    print(f"L{n} len {len(line)} | «{needle}» count {line.count(needle)} at {at}" + (f" :: …{line[max(0, at - 40):at + width]}…" if at >= 0 else ""))


show(378, "3 lượt làm việc liên tiếp của lượt 122 kết thúc không có khóa vì cùng lỗi môi trường")
show(17, "Phát hiện của lượt 123", 0)
show(17, "ghi ở trường 8 và trường 15 của phiếu")
show(17, "không lưu ở đâu", 0)
show(247, "Phát hiện của lượt 123", 0)
show(254, "Phát hiện của lượt 123 chưa sửa", 120)
print("L17 tail:", repr(L[17][-110:]))
show(405, "lần đạt sàn gần nhất", 260)
print("L405 parens ( =", L[405].count("("), ", ) =", L[405].count(")"))
show(405, "AD-60, nay ở lưu trữ phần E)", 60)
show(39, "Việc ưu tiên: lượt 124", 330)
show(16, "Việc kế: lượt 124", 200)
show(15, "Việc kế: lượt 124", 200)
show(193, "còn đột biến nhánh `except` của phần ba", 150)
show(18, "sau một lượt liên tiếp báo tạm dừng", 60)
show(39, "sau chuỗi 15 lượt 74..88 báo tạm dừng", 80)
for n in (386, 395):
    cells = len(re.sub(r"`[^`]*`", "", L.get(n, "")).strip().strip("|").split("|"))
    print(f"L{n} cells outside code spans: {cells}")
print("malformed blocker rows (4 cells):", [n for n in range(385, 396) if len(re.sub(r"`[^`]*`", "", led[n - 1]).strip().strip("|").split("|")) == 4])

"""Run 109: seed four errors into the ledger of a temporary clone (the working tree only; the caller commits them) so that the spot
check can be shown to fail on a wrong record. Each replacement must hit exactly once.
Usage: r109_seed.py <clone> <W>"""
import json
import sys
from pathlib import Path

clone, W = Path(sys.argv[1]), Path(sys.argv[2])
F = json.loads((W / "evidence" / "AD-60" / "closing-facts-109.json").read_text(encoding="utf-8"))
path = clone / "docs" / "AMC-AUTO-DEV-LEDGER.md"
data = path.read_bytes()
floor = F["floor"]
edits = [
    ("the label of run 98 back to its lock time", "và lượt 21:27 ngày 14/12/2026)".encode("utf-8"), "và lượt 18:51 ngày 14/12/2026)".encode("utf-8")),
    ("counter since ra 32 minus one", "| Lượt có tiến triển từ lần rà 32 gần nhất | 10 |".encode("utf-8"), "| Lượt có tiến triển từ lần rà 32 gần nhất | 9 |".encode("utf-8")),
    ("field 15 hands the button to the wrong run", f"Lượt {F['run'] + 1} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence` trên kết quả đang".encode("utf-8"),
     f"Lượt {F['run']} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence` trên kết quả đang".encode("utf-8")),
    ("one passed test missing in the new floor", f"sàn mới {floor[0]}, {floor[1]}, {floor[2]}, {floor[3]}.".encode("utf-8"), f"sàn mới {floor[0]}, {floor[1] - 1}, {floor[2]}, {floor[3]}.".encode("utf-8")),
]
for name, old, new in edits:
    assert data.count(old) == 1, (name, data.count(old))
    data = data.replace(old, new)
    print("seeded:", name)
path.write_bytes(data)

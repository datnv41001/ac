"""Run 112: seed four errors into the ledger of a temporary clone (the working tree only; the caller commits them) so that the spot
check can be shown to fail on a wrong record. Each replacement must hit exactly once.
Usage: r112_seed.py <clone>"""
import sys
from pathlib import Path

clone = Path(sys.argv[1])
path = clone / "docs" / "AMC-AUTO-DEV-LEDGER.md"
data = path.read_bytes()
edits = [
    ("counter since review 8 minus one", "| Lượt có tiến triển từ review 8 gần nhất | 5 |".encode("utf-8"), "| Lượt có tiến triển từ review 8 gần nhất | 4 |".encode("utf-8")),
    ("counter since ra 32 minus one", "| Lượt có tiến triển từ lần rà 32 gần nhất | 13 |".encode("utf-8"), "| Lượt có tiến triển từ lần rà 32 gần nhất | 12 |".encode("utf-8")),
    ("field 15 hands the closing to the wrong run", "Lượt 113 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (mẫu".encode("utf-8"),
     "Lượt 112 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (mẫu".encode("utf-8")),
    ("item row says the status line is still to do", "17 khẳng định đạt); còn đóng L3 | IN_PROGRESS |".encode("utf-8"), "17 khẳng định đạt); còn cập nhật dòng MKT-14 và đóng L3 | IN_PROGRESS |".encode("utf-8")),
]
for name, old, new in edits:
    assert data.count(old) == 1, (name, data.count(old))
    data = data.replace(old, new)
    print("seeded:", name)
path.write_bytes(data)

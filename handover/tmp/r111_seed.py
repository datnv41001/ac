"""Run 111: seed four errors into the ledger of a temporary clone (the working tree only; the caller commits them) so that the spot
check can be shown to fail on a wrong record. Each replacement must hit exactly once.
Usage: r111_seed.py <clone>"""
import sys
from pathlib import Path

clone = Path(sys.argv[1])
path = clone / "docs" / "AMC-AUTO-DEV-LEDGER.md"
data = path.read_bytes()
edits = [
    ("counter since review 8 minus one", "| Lượt có tiến triển từ review 8 gần nhất | 4 |".encode("utf-8"), "| Lượt có tiến triển từ review 8 gần nhất | 3 |".encode("utf-8")),
    ("counter since ra 32 minus one", "| Lượt có tiến triển từ lần rà 32 gần nhất | 12 |".encode("utf-8"), "| Lượt có tiến triển từ lần rà 32 gần nhất | 11 |".encode("utf-8")),
    ("field 15 hands the MKT-14 line to the wrong run", "Lượt 112 lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` theo mã đã có".encode("utf-8"),
     "Lượt 111 lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` theo mã đã có".encode("utf-8")),
    ("field 11 reports one failed statement of the document check", "26 khẳng định kiểm bằng lệnh đạt, 0 lỗi (bản vá đạt ngay lần đầu)".encode("utf-8"), "26 khẳng định kiểm bằng lệnh đạt, 1 lỗi (bản vá đạt ngay lần đầu)".encode("utf-8")),
]
for name, old, new in edits:
    assert data.count(old) == 1, (name, data.count(old))
    data = data.replace(old, new)
    print("seeded:", name)
path.write_bytes(data)

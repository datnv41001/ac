"""Run 110: seed four errors into the ledger of a temporary clone (the working tree only; the caller commits them) so that the spot
check can be shown to fail on a wrong record. Each replacement must hit exactly once.
Usage: r110_seed.py <clone>"""
import sys
from pathlib import Path

clone = Path(sys.argv[1])
path = clone / "docs" / "AMC-AUTO-DEV-LEDGER.md"
data = path.read_bytes()
edits = [
    ("counter since ra 32 minus one", "| Lượt có tiến triển từ lần rà 32 gần nhất | 11 |".encode("utf-8"), "| Lượt có tiến triển từ lần rà 32 gần nhất | 10 |".encode("utf-8")),
    ("counter since review 8 minus one", "| Lượt có tiến triển từ review 8 gần nhất | 3 |".encode("utf-8"), "| Lượt có tiến triển từ review 8 gần nhất | 2 |".encode("utf-8")),
    ("field 15 hands the module document to the wrong run", "Lượt 111 lấy khóa bằng mã `AD-60` và cập nhật `docs/INFLUENCE-OPERATIONS.md` cho lối rút lại (30 route,".encode("utf-8"),
     "Lượt 110 lấy khóa bằng mã `AD-60` và cập nhật `docs/INFLUENCE-OPERATIONS.md` cho lối rút lại (30 route,".encode("utf-8")),
    ("one passed test missing in the new floor", "ngoài bộ mặc định): 1238 phép thử thu thập, 761 đạt, 477 bỏ qua,".encode("utf-8"), "ngoài bộ mặc định): 1238 phép thử thu thập, 760 đạt, 477 bỏ qua,".encode("utf-8")),
]
for name, old, new in edits:
    assert data.count(old) == 1, (name, data.count(old))
    data = data.replace(old, new)
    print("seeded:", name)
path.write_bytes(data)

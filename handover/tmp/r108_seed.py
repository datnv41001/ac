"""Run 108: seed three errors into the ledger of a temporary clone (the working tree only; the caller commits them) so that the spot
check can be shown to fail on a wrong record. Each replacement must hit exactly once.
Usage: r108_seed.py <clone> <W>"""
import json
import sys
from pathlib import Path

clone, W = Path(sys.argv[1]), Path(sys.argv[2])
F = json.loads((W / "evidence" / "AD-60" / "closing-facts-108.json").read_text(encoding="utf-8"))
path = clone / "docs" / "AMC-AUTO-DEV-LEDGER.md"
data = path.read_bytes()
edits = [
    ("the wrong clause of run 107 again", f"`active` ở đầu lượt {F['facts']['prev']} và lượt {F['run']} (lượt {F['run']} mở lúc ".encode("utf-8"),
     f"`active` ở đầu lượt {F['facts']['lich_wrong']} và lượt {F['run']} (lượt {F['run']} mở lúc ".encode("utf-8")),
    ("checkpoint checked at the wrong run", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 109, không tự tạo lịch mới.".encode("utf-8"),
     "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 108, không tự tạo lịch mới.".encode("utf-8")),
    ("review counter plus one", "| Lượt có tiến triển từ review 8 gần nhất | 1 |".encode("utf-8"), "| Lượt có tiến triển từ review 8 gần nhất | 2 |".encode("utf-8")),
]
for name, old, new in edits:
    assert data.count(old) == 1, (name, data.count(old))
    data = data.replace(old, new)
    print("seeded:", name)
path.write_bytes(data)

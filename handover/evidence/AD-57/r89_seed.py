"""Run 89: prove r89_check.py catches seeded corruptions on a copy of the preview.
Usage: r89_seed.py <preview file> <check script>"""
import subprocess
import sys
import tempfile
from pathlib import Path

preview = Path(sys.argv[1]).read_text(encoding="utf-8")
checker = Path(sys.argv[2])
SEEDS = [
    ("corrupt counter 89", "| Lượt đã lấy khóa, tính dồn | 89 |", "| Lượt đã lấy khóa, tính dồn | 88 |"),
    ("corrupt counter 7", "| Lượt có tiến triển từ review 8 gần nhất | 7 |", "| Lượt có tiến triển từ review 8 gần nhất | 6 |"),
    ("corrupt floor", "1189 phép thử thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt", "1182 phép thử thu thập, 734 đạt, 448 bỏ qua"),
    ("corrupt support level", "dòng support desk ở mức 3", "dòng support desk ở mức 2"),
    ("corrupt active status", "`enabled` 1, trạng thái `active` ở đầu lượt 89", "`enabled` 0, trạng thái `paused` ở đầu lượt 89"),
    ("corrupt fingerprint", "`9e5565ce9e6b`", "`000000000000`"),
]
caught = 0
with tempfile.TemporaryDirectory() as td:
    for name, old, new in SEEDS:
        assert old in preview, name
        p = Path(td) / "seed.txt"
        p.write_text(preview.replace(old, new, 1), encoding="utf-8")
        run = subprocess.run([sys.executable, "-X", "utf8", str(checker), str(p), "-"], capture_output=True, text=True, encoding="utf-8")
        ok = run.returncode != 0
        if ok:
            caught += 1
        print(f"{'CAUGHT' if ok else 'MISSED'} | {name} | rc={run.returncode}")
print(f"SEED PROOF: {caught}/{len(SEEDS)} caught")
sys.exit(0 if caught == len(SEEDS) else 1)

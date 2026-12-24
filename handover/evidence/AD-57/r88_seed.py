"""Run 88: prove r88_check.py catches seeded corruptions on a copy of the preview.
Usage: r88_seed.py <preview file> <check script>"""
import subprocess
import sys
import tempfile
from pathlib import Path

preview = Path(sys.argv[1]).read_text(encoding="utf-8")
checker = Path(sys.argv[2])
SEEDS = [
    ("corrupt counter 88", "| Lượt đã lấy khóa, tính dồn | 88 |", "| Lượt đã lấy khóa, tính dồn | 87 |"),
    ("corrupt counter 6", "| Lượt có tiến triển từ review 8 gần nhất | 6 |", "| Lượt có tiến triển từ review 8 gần nhất | 5 |"),
    ("corrupt floor", "1182 phép thử thu thập, 734 đạt, 448 bỏ qua", "1171 phép thử thu thập, 729 đạt, 442 bỏ qua"),
    ("corrupt support level", "dòng support desk ở mức 2", "dòng support desk ở mức 1"),
    ("corrupt paused count", "mười lăm lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87 và 88 liên tiếp", "mười bốn lượt 74..87"),
    ("corrupt fingerprint", "`96f3d6353682`", "`000000000000`"),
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

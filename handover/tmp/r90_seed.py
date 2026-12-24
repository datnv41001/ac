"""Run 90: prove r90_check.py catches seeded corruptions on a copy of the preview (every occurrence replaced, so a check that
counts "at least" cannot be satisfied by a copy left elsewhere).
Usage: r90_seed.py <preview file> <check script>"""
import subprocess
import sys
import tempfile
from pathlib import Path

preview = Path(sys.argv[1]).read_text(encoding="utf-8")
checker = Path(sys.argv[2])
SEEDS = [
    ("corrupt counter without lock", "| Lượt BUSY hoặc BLOCKED: không có khóa | 17 |", "| Lượt BUSY hoặc BLOCKED: không có khóa | 16 |"),
    ("corrupt counter 90", "| Lượt đã lấy khóa, tính dồn | 90 |", "| Lượt đã lấy khóa, tính dồn | 89 |"),
    ("corrupt counter since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 0 |", "| Lượt có tiến triển từ review 8 gần nhất | 7 |"),
    ("corrupt floor everywhere", "1189 thu thập, 737 đạt, 452 bỏ qua", "1182 thu thập, 734 đạt, 448 bỏ qua"),
    ("corrupt first default run", "đỏ 1 phép thử", "đỏ 2 phép thử"),
    ("corrupt journey runs", "13 lần chạy trước commit", "12 lần chạy trước commit"),
    ("corrupt fix commit", "`9f537d1`", "`0000000`"),
    ("corrupt schedule status", "`enabled` 1, trạng thái `active` ở đầu lượt 90", "`enabled` 0, trạng thái `paused` ở đầu lượt 90"),
    ("corrupt fingerprint", "`9e5565ce9e6b`", "`000000000000`"),
    ("corrupt review number", "review quản trị lần thứ 11", "review quản trị lần thứ 10"),
]
caught = 0
with tempfile.TemporaryDirectory() as td:
    for name, old, new in SEEDS:
        assert old in preview, name
        p = Path(td) / "seed.txt"
        p.write_text(preview.replace(old, new), encoding="utf-8")
        run = subprocess.run([sys.executable, "-X", "utf8", str(checker), str(p), "-"], capture_output=True, text=True, encoding="utf-8")
        ok = run.returncode != 0
        if ok:
            caught += 1
        print(f"{'CAUGHT' if ok else 'MISSED'} | {name} | rc={run.returncode}")
print(f"SEED PROOF: {caught}/{len(SEEDS)} caught")
sys.exit(0 if caught == len(SEEDS) else 1)

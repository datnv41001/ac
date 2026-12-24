"""Run 91: prove r91_check.py catches seeded corruptions on a copy of the preview (every occurrence replaced, so a check that
counts "at least" cannot be satisfied by a copy left elsewhere).
Usage: r91_seed.py <preview file> <check script>"""
import subprocess
import sys
import tempfile
from pathlib import Path

preview = Path(sys.argv[1]).read_text(encoding="utf-8")
checker = Path(sys.argv[2])
SEEDS = [
    ("corrupt counter 91", "| Lượt đã lấy khóa, tính dồn | 91 |", "| Lượt đã lấy khóa, tính dồn | 90 |"),
    ("corrupt counter progressed", "| Trong đó có tiến triển | 90 |", "| Trong đó có tiến triển | 89 |"),
    ("corrupt counter since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 1 |", "| Lượt có tiến triển từ review 8 gần nhất | 0 |"),
    ("corrupt items", "DONE 23, OPEN 36, IN_PROGRESS 0, BLOCKED 3", "DONE 22, OPEN 36, IN_PROGRESS 1, BLOCKED 3"),
    ("item not closed", "phiếu và thách thức phản biện ở lưu trữ phần E | DONE |", "phiếu và thách thức phản biện ở lưu trữ phần E | IN_PROGRESS |"),
    ("corrupt SQLite re-run", "SQLite 12 đạt, 14 bỏ qua", "SQLite 12 đạt, 15 bỏ qua"),
    ("corrupt lab re-run", "PostgreSQL lab 26 đạt", "PostgreSQL lab 19 đạt"),
    ("corrupt cross-check", "47/47", "46/47"),
    ("corrupt floor", "1189 thu thập, 737 đạt, 452 bỏ qua, 43 subtest", "1182 thu thập, 734 đạt, 448 bỏ qua, 43 subtest"),
    ("corrupt document fix commit", "`0bf2a1c`", "`0000000`"),
    ("corrupt schedule pair", "ở đầu lượt 90 và lượt 91", "ở đầu lượt 89 và lượt 91"),
    ("corrupt ledger read count", "(397 dòng không trống)", "(396 dòng không trống)"),
    ("corrupt next run", "Lượt 92: mở `AD-60` bằng phiếu 15 trường", "Lượt 93: mở `AD-60` bằng phiếu 15 trường"),
    ("corrupt review number", "lần thứ 12 mở ở đầu lượt 98", "lần thứ 11 mở ở đầu lượt 98"),
]
caught = 0
with tempfile.TemporaryDirectory() as td:
    for name, old, new in SEEDS:
        assert old in preview, name
        p = Path(td) / "seed.txt"
        p.write_text(preview.replace(old, new), encoding="utf-8")
        run = subprocess.run([sys.executable, "-X", "utf8", str(checker), str(p)], capture_output=True, text=True, encoding="utf-8")
        ok = run.returncode != 0
        if ok:
            caught += 1
        print(f"{'CAUGHT' if ok else 'MISSED'} | {name} | rc={run.returncode}")
print(f"SEED PROOF: {caught}/{len(SEEDS)} caught")
sys.exit(0 if caught == len(SEEDS) else 1)

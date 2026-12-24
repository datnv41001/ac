"""Run 88: count every expected key phrase in the preview of r88.py before writing records.
Usage: r88_check.py <preview file> <expected json or ->"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
CHECKS = [
    ("AD-57 code commit 7ec5e98", "`7ec5e98`", 10),
    ("fingerprint 96f3d6353682", "`96f3d6353682`", 5),
    ("205 fingerprints", "205 fingerprint", 2),
    ("support_versions v2", "dòng support desk ở mức 2", 1),
    ("checkpoint support desk v2", "của support desk ở mức 2,", 1),
    ("default floor 1182/734/448", "1182 phép thử thu thập, 734 đạt, 448 bỏ qua", 1),
    ("default floor growth +5/+6", "thêm 5 đạt và 6 bỏ qua", 1),
    ("Kiểm thử 1182/734/448", "Mặc định 1182 phép thử trên SQLite: 734 đạt, 448 bỏ qua", 1),
    ("15th paused run", "mười lăm lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87 và 88 liên tiếp", 2),
    ("counter 88", "| Lượt đã lấy khóa, tính dồn | 88 |", 1),
    ("counter 87", "| Trong đó có tiến triển | 87 |", 1),
    ("counter 6 since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 6 |", 1),
    ("counter 22 since rà 32", "| Lượt có tiến triển từ lần rà 32 gần nhất | 22 |", 1),
    ("mutations 6/7", "6/7 đột biến", 5),
    ("27 varchar columns", "27 cột varchar", 3),
    ("next run 89", "lượt 89 lấy khóa bằng mã `AD-57`", 3),
]
bad = 0
for label, phrase, expected in CHECKS:
    found = text.count(phrase)
    ok = found >= expected if label in ("AD-57 code commit 7ec5e98", "fingerprint 96f3d6353682", "mutations 6/7", "27 varchar columns") else found == expected
    status = "ok" if ok else "BAD"
    if not ok:
        bad += 1
    print(f"{status:3s} | {label:32s} | found {found:2d} (expected {'>=' if label in ('AD-57 code commit 7ec5e98', 'fingerprint 96f3d6353682', 'mutations 6/7', '27 varchar columns') else '=='} {expected})")
assert not re.search(r"state after run 87|mười bốn lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86 và 87", text), "stale run-87 text in preview"
print(f"BAD checks: {bad}")
sys.exit(1 if bad else 0)

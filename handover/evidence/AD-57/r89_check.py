"""Run 89: count every expected key phrase in the preview of r89.py before writing records.
Usage: r89_check.py <preview file> <expected json or ->"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
CHECKS = [
    ("AD-57 part-two commit 5058d5b", "`5058d5b`", 10, True),
    ("fingerprint 9e5565ce9e6b", "`9e5565ce9e6b`", 5, True),
    ("206 fingerprints", "206 fingerprint", 2, False),
    ("support_versions v3", "dòng support desk ở mức 3", 1, False),
    ("checkpoint support desk v3", "của support desk ở mức 3,", 1, False),
    ("default floor 1189/737/452/43", "1189 phép thử thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt", 1, False),
    ("default floor growth +3/+4", "thêm 3 đạt và 4 bỏ qua", 1, False),
    ("Kiểm thử 1189/737/452/43", "Mặc định 1189 phép thử trên SQLite: 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt", 1, False),
    ("schedule active again", "`enabled` 1, trạng thái `active` ở đầu lượt 89", 1, False),
    ("counter 89", "| Lượt đã lấy khóa, tính dồn | 89 |", 1, False),
    ("counter 88", "| Trong đó có tiến triển | 88 |", 1, False),
    ("counter 7 since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 7 |", 1, False),
    ("counter 23 since rà 32", "| Lượt có tiến triển từ lần rà 32 gần nhất | 23 |", 1, False),
    ("mutations 4/4", "4/4 đột biến", 5, True),
    ("11 varchar columns", "11 cột varchar", 3, True),
    ("review 8 #11 at run 90", "review quản trị 8 lượt lần thứ 11", 4, True),
]
bad = 0
for label, phrase, expected, at_least in CHECKS:
    found = text.count(phrase)
    ok = found >= expected if at_least else found == expected
    if not ok:
        bad += 1
    print(f"{'ok ' if ok else 'BAD'} | {label:32s} | found {found:2d} (expected {'>=' if at_least else '=='} {expected})")
assert "lượt thứ mười sáu" not in text, "stale paused streak in preview"
print(f"BAD checks: {bad}")
sys.exit(1 if bad else 0)

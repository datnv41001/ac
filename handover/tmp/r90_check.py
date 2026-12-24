"""Run 90: count every expected key phrase in the preview of r90.py before writing records.
Usage: r90_check.py <preview file> <expected json or -> [--count]   (--count only prints the counts an expectation is derived from)"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
FLOOR = "1189 thu thập, 737 đạt, 452 bỏ qua"
CHECKS = [
    ("item commit e13a8cf", "`e13a8cf`", 8, True),
    ("fix commit 9f537d1", "`9f537d1`", 6, True),
    ("fingerprint 9e5565ce9e6b", "`9e5565ce9e6b`", 4, True),
    ("206 fingerprints", "206 fingerprint", 1, False),
    ("floor 1189/737/452 short form", FLOOR, 2, False),
    ("floor 1189/737/452/43 long form", "1189 phép thử thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt", 2, True),
    ("first default run red", "đỏ 1 phép thử", 4, True),
    ("first default run counts", "1 lỗi, 736 đạt, 452 bỏ qua (866,31 s)", 1, False),
    ("journey runs", "13 lần chạy trước commit", 4, True),
    ("journey failures", "11 lần lỗi (5 của trang, 6 của phép thử)", 4, True),
    ("review 8 #11 written at run 90 (either case)", ("review quản trị lần thứ 11", "Review quản trị lần thứ 11"), 5, True),
    ("review 8 #12 opens at run 98", "lần thứ 12 mở ở đầu lượt 98", 3, True),
    ("review-10 cap measured", "trường 11 nhiều nhất 345 ký tự", 1, False),
    ("counter 90", "| Lượt đã lấy khóa, tính dồn | 90 |", 1, False),
    ("counter 89 progressed", "| Trong đó có tiến triển | 89 |", 1, False),
    ("counter 0 since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 0 |", 1, False),
    ("counter 24 since rà 32", "| Lượt có tiến triển từ lần rà 32 gần nhất | 24 |", 1, False),
    ("counter 17 without lock after folding BUSY", "| Lượt BUSY hoặc BLOCKED: không có khóa | 17 |", 1, False),
    ("BUSY activations folded", "kích hoạt định kỳ tới trong lúc lượt này giữ khóa được ghi BUSY", 1, False),
    ("second suite run does not print subtests", "không in số subtest", 2, True),
    ("schedule active at run 90", "`enabled` 1, trạng thái `active` ở đầu lượt 90", 1, False),
    ("next run 91 closes AD-57", "Lượt 91: tài liệu `docs/SUPPORT-OPERATIONS.md`", 1, False),
    ("lessons 138 and 139", "Lượt 90.", 2, False),
]
bad = 0
for label, phrase, expected, at_least in CHECKS:
    found = sum(text.count(one) for one in (phrase if isinstance(phrase, tuple) else (phrase,)))
    ok = found >= expected if at_least else found == expected
    if not ok:
        bad += 1
    print(f"{'ok ' if ok else 'BAD'} | {label:34s} | found {found:2d} (expected {'>=' if at_least else '=='} {expected})")
SHAPES = [("no empty parentheses after a space", r"\s\(\)"), ("no inline fact hack", r"c\.values"), ("no builtins import", r"__import__"), ("no placeholder seconds", r"380,00 s"),
          ("stale review-10 wording", r"review 8 lượt lần thứ 11")]
for label, pattern in SHAPES:
    ok = not re.search(pattern, text)
    if not ok:
        bad += 1
    print(f"{'ok ' if ok else 'BAD'} | {label:34s} | pattern {pattern!r} absent")
print(f"BAD checks: {bad}")
sys.exit(1 if bad else 0)

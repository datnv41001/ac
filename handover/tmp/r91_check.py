"""Run 91: count every expected key phrase in the preview of r91.py before writing records (and after the write, on the same
preview file, which is rewritten by the real run).
Usage: r91_check.py <preview file> [--count]   (--count only prints the counts an expectation is derived from)"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
COUNT = "--count" in sys.argv[2:]
LEDGER_READ = "trọn 474 dòng bọc (397 dòng không trống)"
CHECKS = [
    # expectations come from the counting pass on the dry-run preview (never typed before counting)
    ("item commit 8e5b88c", "`8e5b88c`", 10, False),
    ("document fix commit 0bf2a1c", "`0bf2a1c`", 12, False),
    ("floor commit 9f537d1", "`9f537d1`", 14, False),
    ("fingerprint 9e5565ce9e6b", "`9e5565ce9e6b`", 7, False),
    ("206 fingerprints", "206 khóa", 2, False),
    ("SQLite re-run 12 passed 14 skipped", "SQLite 12 đạt, 14 bỏ qua", 6, False),
    ("lab re-run 26 passed", "PostgreSQL lab 26 đạt", 6, False),
    ("cross-check 47/47", "47/47", 6, False),
    ("document names 171/171", "171/171", 3, False),
    ("default suite not re-run", "Bộ mặc định không chạy lại", 3, False),
    ("floor 1189/737/452/43", "1189 thu thập, 737 đạt, 452 bỏ qua, 43 subtest", 5, False),
    ("counter 91", "| Lượt đã lấy khóa, tính dồn | 91 |", 1, False),
    ("counter 90 progressed", "| Trong đó có tiến triển | 90 |", 1, False),
    ("counter 1 since review 8", "| Lượt có tiến triển từ review 8 gần nhất | 1 |", 1, False),
    ("counter 25 since rà 32", "| Lượt có tiến triển từ lần rà 32 gần nhất | 25 |", 1, False),
    ("items DONE 23", "DONE 23, OPEN 36, IN_PROGRESS 0, BLOCKED 3", 1, False),
    ("AD-57 row DONE", "phiếu và thách thức phản biện ở lưu trữ phần E | DONE |", 1, False),
    ("no row IN_PROGRESS left", "| IN_PROGRESS |", 0, False),
    ("review 8 #12 opens at run 98", "lần thứ 12 mở ở đầu lượt 98", 2, False),
    ("review 8 #12 in the checkpoint", "Lần review 8 kế (lần thứ 12) ở đầu lượt 98, lần rà 32 kế ở đầu lượt 97", 1, False),
    ("schedule sentence", "ở đầu lượt 90 và lượt 91 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 92", 1, False),
    ("third consecutive active run", "lượt thứ ba liên tiếp báo hoạt động trở lại", 1, False),
    ("ledger read by a read-only agent", LEDGER_READ, 1, False),
    ("next run 92 opens AD-60", "Lượt 92: mở `AD-60` bằng phiếu 15 trường ở mục 8 trước khi viết mã |", 1, False),
    ("checkpoint opens AD-60 by sheet", "lượt 92 lấy khóa bằng mã `AD-60` (không còn hạng mục IN_PROGRESS; `AD-57` đóng ở mức L3 trong lab", 1, False),
    ("result paragraph", "**Kết quả.** Đóng ở mức L3 trong lab sau năm lượt của hạng mục", 1, False),
    ("challenge paragraph", "(6) Sổ của lượt 91 do một tác tử chỉ đọc đọc thay phiên chính", 1, False),
    ("closing paragraph", "Phiếu mở ở commit `d7cc59b`", 1, False),
    ("lesson 140", "140. Khi đóng một hạng mục bằng tài liệu", 1, False),
    ("test pointer moved to archive E", "trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E", 1, False),
    ("old test pointer gone", "trường 11 của phiếu AD-57 ở mục 8", 0, False),
    ("gap row of section 11", "thông báo khi vỡ hạn chưa có hạng mục riêng, chờ chủ dự án xếp", 1, False),
]
bad = 0
for label, phrase, expected, at_least in CHECKS:
    found = text.count(phrase)
    ok = found >= expected if at_least else found == expected
    if not ok:
        bad += 1
    print(f"{'ok ' if ok else 'BAD'} | {label:34s} | found {found:2d} (expected {'>=' if at_least else '=='} {expected})")
SHAPES = [("no empty parentheses after a space", r"\s\(\)"), ("no inline fact hack", r"c\.values"), ("no builtins import", r"__import__"), ("no placeholder seconds", r"00,00 s"),
          ("no stale wording of the ledger read", r"đọc đọc trọn"), ("no wrong schedule pair", r"ở đầu lượt 89 và lượt 91"), ("no old ordinal of the schedule", r"lượt thứ hai liên tiếp báo hoạt động trở lại")]
for label, pattern in SHAPES:
    ok = not re.search(pattern, text)
    if not ok:
        bad += 1
    print(f"{'ok ' if ok else 'BAD'} | {label:34s} | pattern {pattern!r} absent")
print(f"BAD checks: {bad}")
sys.exit(1 if (bad and not COUNT) else 0)

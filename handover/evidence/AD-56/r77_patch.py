"""Run 77: patch of the closing script after its first complete dry run (ten lint findings): the comma form of the seconds and the
collected count become facts, and the five texts appended to the sheet lose their leading space.
Usage: r77_patch.py <r77.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
PAIRS = [
    ('f" Chốt ở lượt {RUN}: cài đặt giao dịch', 'f"Chốt ở lượt {RUN}: cài đặt giao dịch'),
    ('f" Tiến độ lượt {AT} ngày {DAY}: chuỗi nghiệm thu', 'f"Tiến độ lượt {AT} ngày {DAY}: chuỗi nghiệm thu'),
    ('f" Kết quả lượt {RUN}: `tests/test_webhooks.py` có 5 hàm', 'f"Kết quả lượt {RUN}: `tests/test_webhooks.py` có 5 hàm'),
    ('f" Thêm lượt {RUN}: `$W/evidence/AD-56/`', 'f"Thêm lượt {RUN}: `$W/evidence/AD-56/`'),
    ('f" Bàn giao từ lượt {RUN}: mã ở `{CODE}`', 'f"Bàn giao từ lượt {RUN}: mã ở `{CODE}`'),
    ('SECS = D["seconds"].replace(".", ",")', 'SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]'),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (old[:50], text.count(old))
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
print("patched", path.name, len(PAIRS), "edits")

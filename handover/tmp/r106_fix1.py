"""Run 106: counted corrections of the closing script before its first run (typos in subscripts, the gap in one unit, numbers made facts).
Usage: r106_fix1.py <r106.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ("{FLOOR[3']}", "{FLOOR[3]}", 2), ("{FLOOR[1']}", "{FLOOR[1]}", 2), ("{FLOOR[2']}", "{FLOOR[2]}", 2),
    ('GAP = c.fact(gap=(int(LOCKFULL.group(2)[3:5]) * 60 + int(LOCKFULL.group(2)[6:8]) - (int(PREV_RELEASE[:2]) * 60 + int(PREV_RELEASE[3:5]))) // 60)["gap"]',
     'GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]', 1),
    ("def comma(value):\n    return value.replace(\".\", \",\")\n",
     "def comma(value):\n    return value.replace(\".\", \",\")\n\n\ndef seconds(hhmmss):\n    hour, minute, second = (int(x) for x in hhmmss.split(\":\"))\n    return hour * 3600 + minute * 60 + second\n", 1),
    ('SETUP_N = c.fact(setup_errors=1)', 'SETUP_N = c.fact(setup_errors=int(re.search(r"(\d+) error in", SETUP).group(1)), reason_min=1, reason_max=240)', 1),
    ("N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, next_review_run=int(sched.group(5)), next_r32=131,",
     "N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, next_next_run=RUN + 2, next_review_run=int(sched.group(5)), next_r32=131,", 1),
    ("lượt {N['next_run'] + 1}: mã của lối rút lại", "lượt {N['next_next_run']}: mã của lối rút lại", 1),
    ('f"| {DAY} | AD-60: xử lý một kết quả đo đã khai mà số bị sai thế nào (câu hỏi còn nợ từ lượt 97, trả lời trước khi vẽ giao diện phần năm) | "',
     'f"| {DAY} | AD-60: xử lý một kết quả đo đã khai mà số bị sai thế nào (câu hỏi còn nợ từ lượt viết mã phần năm, trả lời trước khi vẽ giao diện phần năm) | "', 1),
    ('"Vòng tự động (quyết định kỹ thuật ở lượt 106, phiếu ghi trước mã; mã ở lượt sau) |")', 'f"Vòng tự động (quyết định kỹ thuật ở lượt {RUN}, phiếu ghi trước mã; mã ở lượt sau) |")', 1),
    ('(viết theo số của script, mô hình `$W/tmp/r90.py` cho review kèm việc của hạng mục) rồi lấy khóa',
     '(viết theo số của script; mô hình `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục, `$W/tmp/r91.py` cho lượt chỉ có tài liệu) rồi lấy khóa', 1),
    ("`$W/tmp/r90.py` (lượt có review 8 kèm việc của hạng mục), `$W/tmp/r78.py`", "`$W/tmp/r90.py` (lượt có review 8 kèm giao diện của hạng mục), `$W/tmp/r78.py`", 1),
]
for old, new, count in SWAPS:
    assert text.count(old) >= 1, (old[:70], text.count(old))
    print("x", text.count(old), "(expected", str(count) + ")", old[:44])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_text(text, encoding="utf-8", newline="\n")
print("swaps applied:", len(SWAPS))

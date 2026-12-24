"""Run 106: counted corrections of the closing script before its first run (typos in subscripts, the gap in one unit, numbers made facts).
Every replacement must match at least once; the real count is printed. Usage: r106_fix2.py <r106.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text, n = re.subn(r"\{FLOOR\[(\d)'\]\}", r"{FLOOR[\1]}", text)
print("subscript typos fixed:", n)
SECONDS = 'def seconds(hhmmss):\n    hour, minute, second = (int(x) for x in hhmmss.split(":"))\n    return hour * 3600 + minute * 60 + second\n'
SWAPS = [
    (re.compile(r'GAP = c\.fact\(gap=.*?\)\["gap"\]\n'), 'GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]\n'),
    (re.compile(r'    return value\.replace\("\.", "\,"\)\n'), '    return value.replace(".", ",")\n\n\n' + SECONDS),
    (re.compile(r'SETUP_N = c\.fact\(setup_errors=\d+\)'), 'SETUP_N = c.fact(setup_errors=int(re.search(r"(\d+) error in", SETUP).group(1)), reason_min=1, reason_max=240)'),
    (re.compile(r"next_run=RUN \+ 1, next_review_run="), "next_run=RUN + 1, next_next_run=RUN + 2, next_review_run="),
    (re.compile(re.escape("lượt {N['next_run'] + 1}: mã của lối rút lại")), "lượt {N['next_next_run']}: mã của lối rút lại"),
    (re.compile(re.escape('f"| {DAY} | AD-60: xử lý một kết quả đo đã khai mà số bị sai thế nào (câu hỏi còn nợ từ lượt 97,')), 'f"| {DAY} | AD-60: xử lý một kết quả đo đã khai mà số bị sai thế nào (câu hỏi còn nợ từ lượt viết mã phần năm,'),
    (re.compile(re.escape('"Vòng tự động (quyết định kỹ thuật ở lượt 106, phiếu ghi trước mã; mã ở lượt sau) |")')), 'f"Vòng tự động (quyết định kỹ thuật ở lượt {RUN}, phiếu ghi trước mã; mã ở lượt sau) |")'),
    (re.compile(re.escape("(viết theo số của script, mô hình `$W/tmp/r90.py` cho review kèm việc của hạng mục) rồi lấy khóa")), "(viết theo số của script; mô hình `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục, `$W/tmp/r91.py` cho lượt chỉ có tài liệu) rồi lấy khóa"),
    (re.compile(re.escape("`$W/tmp/r90.py` (lượt có review 8 kèm việc của hạng mục), `$W/tmp/r78.py`")), "`$W/tmp/r90.py` (lượt có review 8 kèm giao diện của hạng mục), `$W/tmp/r78.py`"),
]
for pattern, new in SWAPS:
    text, n = pattern.subn(new.replace("\\", "\\\\") if isinstance(new, str) else new, text)
    assert n >= 1, pattern.pattern[:60]
    print("x", n, pattern.pattern[:50])
compile(text, str(path), "exec")
path.write_text(text, encoding="utf-8", newline="\n")
print("compiled and written")

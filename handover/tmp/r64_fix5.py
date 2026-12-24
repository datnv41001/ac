"""r64 closing script, after reading the preview: remove a doubled bracket, replace the stale tail of the AD-06 row instead of
adding a sentence next to it, and reword one sentence of lesson 98."""
import sys
from pathlib import Path

path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:60], text.count(old))
    text = text.replace(old, new)


swap('của `$W/tmp/run_close.py` ({NEW_MODELS});', 'của `$W/tmp/run_close.py` {NEW_MODELS};')
swap('c.swap("| AD-06 |", " | IN_PROGRESS",\n       f"; lượt {AT} ngày {DAY[\'day\']}: giao diện trong workspace',
     'c.swap("| AD-06 |", "xem bảng lượt; còn giao diện, phép thử cổng khởi động và tài liệu | IN_PROGRESS",\n       f"xem bảng lượt; lượt {AT} ngày {DAY[\'day\']}: giao diện trong workspace')
swap("Tìm nguyên nhân gốc (ai đã ghi kết nối đang dùng) trước khi sửa fixture chung.",
     "Trước khi sửa fixture chung, tìm xem kết nối đang được ai dùng: in ra lớp của pool và các kết nối đang được mượn.")
path.write_bytes(text.encode("utf-8"))
print("patched 3 places")

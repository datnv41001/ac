"""Run 102: two wording repairs of the closing script found while reading every change of the provisional preview.
(1) the checkpoint sentence dropped the two parentheticals that name the run whose fault taught each browser rule; they return;
(2) «đọc hết bản xem trước trước khi ghi» reads as a stutter; it becomes «… rồi mới ghi».
Every substitution is counted. Usage: r102_patch_close.py <r102.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)


sub("đọc bằng `text_content`; nút nằm trong `<details>` đóng không được tính là đang hiện khi trả tiêu điểm. ",
    "đọc bằng `text_content` (lỗi của lượt 101); nút nằm trong `<details>` đóng không được tính là đang hiện khi trả tiêu điểm (lỗi của lượt 100). ")
sub("rồi đọc hết bản xem trước trước khi ghi (lỗi của lượt 101:", "rồi đọc hết bản xem trước rồi mới ghi (lỗi của lượt 101:")
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script patched: two sentences")

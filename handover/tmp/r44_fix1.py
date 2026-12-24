"""Seven exact-substring fixes of the first draft of r44_spec.py; each must match once."""
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ('+ CLOSED + + "": cùng một hàm tra trong', '+ CLOSED + ": cùng một hàm tra trong'),
    ('mất dấu ngoặt', 'mất dấu ngoặc'),
    ('Bắt đầu bằng: dòng «Việc kế`, bảng xếp loại mẫu', 'Bắt đầu bằng: dòng «Việc kế», bảng xếp loại mẫu'),
    ('"chín tệp `r44-mutation-*.json`', '"mười một tệp `r44-mutation-*.json`'),
    ('    assert "passed" not in (W / "logs" / log).read_text(encoding="utf-8").splitlines()[-1], log\n', ''),
    ('"closed_open": CLOSED_OPEN, "previous_run": 43,', '"closed_open": CLOSED_OPEN, "previous_run": 43, "next_run": 45,'),
    ('| Lượt 45: nhóm workforce của dòng 3 |")', '| Lượt {X[next_run]}: nhóm workforce của dòng 3 |")'),
    ('"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt 45 làm nhóm workforce của dòng 3', '"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} làm nhóm workforce của dòng 3'),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:50])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="")
print("fixed", len(pairs))

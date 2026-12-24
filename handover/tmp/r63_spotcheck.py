"""Read-only: the three spots of the run-63 preview that the lint does not see. Usage: r63_spotcheck.py <preview>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
checks = {
    "two backticks left": text.count("``"),
    "space before semicolon": text.count(" ; lượt"),
    "awkward phrase": text.count("sự thật đóng sổ"),
    "AD-06 row join": text.count("xác nhận khôi phục; lượt"),
    "commit in Lượt trước": text.count("AD-57 (`fd33159`); phần dữ liệu"),
    "dict repr": text.count("{'"),
}
print(checks)
row = [line for line in text.split("\n") if line.startswith("| AD-06 |")][0]
print("AD-06 row head:", row[:110])
print("AD-06 row tail:", row[-60:])

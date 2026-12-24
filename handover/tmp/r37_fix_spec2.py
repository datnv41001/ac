import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "hành động không thuộc campaign này"
assert text.count(old) == 5, text.count(old)
text = text.replace(old, "hành động không có trong campaign này")
marker = " Dòng 3 sau lượt {T[run]}: còn {X[remaining]} thao tác theo kiểm kê (sản xuất studio), cộng việc kiểm kê lại."
assert text.count(marker) == 1, text.count(marker)
text = text.replace(marker, " Chưa thử: mã hành động thật của campaign khác và `deliverable_id` của campaign khác (cần tài liệu đã sản xuất); phép thử dùng một mã hành động không tồn tại ở campaign này." + marker)
json.loads(text)
path.write_text(text, encoding="utf-8", newline="")
print("spec fixed")

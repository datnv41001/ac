"""Two wording fixes in the run 36 closing spec; each old text must occur exactly once."""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    (" Ghi chú của lượt trước («chưa thấy phép thử API nào cho route product-guide») sai do tìm quá hẹp: hai route đã có nhiều phép thử dương trong bộ mặc định.",
     " Hai route đã có nhiều phép thử dương trong bộ mặc định; phép thử âm với mã của scope khác chưa có, ở route biên nhận chỉ có phép thử với mã ngẫu nhiên."),
    (" Sửa ghi chú sai của lượt trước: hai route đã có nhiều phép thử dương trong bộ mặc định.",
     " Hai route đã có nhiều phép thử dương trong bộ mặc định; phép thử âm với mã của scope khác chưa có."),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:50])
    text = text.replace(old, new)
json.loads(text)
path.write_text(text, encoding="utf-8", newline="")
print("fixed", len(pairs))

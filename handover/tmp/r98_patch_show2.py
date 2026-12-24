import sys
from pathlib import Path
p = Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
old = 'b = cp.index("không kết thúc phiên khi còn giữ khóa", a)'
assert t.count(old) == 1
p.write_text(t.replace(old, 'b = cp.index("Điều kiện thời gian", a)'), encoding="utf-8"); print("patched")

import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = '+ CLOSED + ": cùng một hàm tra trong'
new = '+ sentence(CLOSED) + ": cùng một hàm tra trong'
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8", newline="")
print("fixed")

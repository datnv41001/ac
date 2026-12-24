import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = 'm2[0].count("AD-36 đóng ở lượt 00:10 ngày 12/12/2026") == 1'
new = 'm2[0].count("`AD-36` đóng ở lượt 00:10 ngày 12/12/2026") == 1'
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8")
print("patched")

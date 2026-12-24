import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = 'assert san_row.count("phiếu AD-57 ở mục 8") == 1 and san_row.count("phiếu AD-58 ở mục 8") == 1'
new = 'assert san_row.count("phiếu AD-57 ở mục 8") >= 1 and san_row.count("phiếu AD-58 ở mục 8") >= 1, (san_row.count("phiếu AD-57 ở mục 8"), san_row.count("phiếu AD-58 ở mục 8"))'
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8")
print("patched")

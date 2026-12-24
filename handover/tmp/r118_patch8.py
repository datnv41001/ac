import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
old = "    + READNOTE +\n    + (f\"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập"
new = "    + READNOTE\n    + (f\"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập"
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("r118.py patched: the read note joins the chain of the previous-run row")

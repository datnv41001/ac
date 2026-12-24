"""End the read transaction before the one that holds a partial state (r64)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")
old = "                owner.begin()\n                owner.execute(text(statement))\n"
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, "                owner.rollback()\n                owner.begin()\n                owner.execute(text(statement))\n").encode("utf-8"))
print("fixed")

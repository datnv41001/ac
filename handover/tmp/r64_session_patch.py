"""Add the pool checkout count to the debug record (r64)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_text(encoding="utf-8")
old = '"pool_checked_out": sorted(CHECKOUTS.values()),'
assert text.count(old) == 1
text = text.replace(old, '"pool_checked_out": getattr(db.get_bind().pool, "checkedout", lambda: None)(),')
path.write_text(text, encoding="utf-8", newline="\n"); print("patched")

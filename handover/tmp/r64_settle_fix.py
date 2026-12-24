"""Pass the stage to the settle helper (r64)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")
for old, new in (("            def settled(page):\n", "            def settled(page, stage):\n"), ("                        settled(page)\n", "                        settled(page, stage)\n")):
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)
path.write_bytes(text.encode("utf-8")); print("fixed")

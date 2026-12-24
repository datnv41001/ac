"""Run 105: make the pre-write check tool from the one of run 104 by counted substitutions.
Usage: r105_make_prewrite.py <r104_prewrite.py> <r105_prewrite.py>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
for old, new, count in (("Run 104: read-only checks", "Run 105: read-only checks", 1), ("Usage: r104_prewrite.py", "Usage: r105_prewrite.py", 1),
                        ("AD-54b-run-begin.out", "AD-60l-run-begin.out", 1), ('lock_items.get("item") == "AD-54"', 'lock_items.get("item") == "AD-60"', 1)):
    assert text.count(old) == count, (old, text.count(old), count)
    text = text.replace(old, new)
assert "AD-54" not in text, "a name of the item of run 104 is left"
Path(sys.argv[2]).write_text(text, encoding="utf-8", newline="")
compile(text, sys.argv[2], "exec")
print("ok")

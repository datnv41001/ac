import sys
from pathlib import Path
old = "== [\"Starter (sandbox)\", \"Team (sandbox)\"]"
for name in sys.argv[1:]:
    p = Path(name); raw = p.read_bytes(); text = raw.decode("utf-8")
    assert text.count(old) == 1, (p.name, text.count(old))
    p.write_bytes(text.replace(old, "== [\"Starter (sandbox)\"]").encode("utf-8"))
    print(p.name, "replaced 1")

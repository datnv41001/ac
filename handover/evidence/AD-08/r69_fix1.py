import sys
from pathlib import Path
for name in sys.argv[1:]:
    p = Path(name); raw = p.read_bytes(); text = raw.decode("utf-8")
    old = "get_by_label(\"G\u00f3i\", exact=True)"
    assert text.count(old) == 3, (p.name, text.count(old))
    assert b"\r" not in raw
    p.write_bytes(text.replace(old, "get_by_label(\"G\u00f3i\")").encode("utf-8"))
    print(p.name, "replaced 3")

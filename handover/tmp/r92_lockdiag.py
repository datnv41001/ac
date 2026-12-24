"""Run 92: explain a mismatch between the real lock file and its masked copy WITHOUT printing any value.
Prints, per line: the key, the value length, and whether the two files agree on the non-token lines."""
import sys
from pathlib import Path

real = Path(sys.argv[1]).read_text(encoding="utf-8")
copy = Path(sys.argv[2]).read_text(encoding="utf-8")
r, c = real.splitlines(), copy.splitlines()
print("lines real/copy:", len(r), len(c), "| real has CR:", "\r" in real, "| copy has CR:", "\r" in copy)
for n in range(max(len(r), len(c))):
    a = r[n] if n < len(r) else None
    b = c[n] if n < len(c) else None
    ka = a.split("=", 1)[0] if a is not None and "=" in a else None
    kb = b.split("=", 1)[0] if b is not None and "=" in b else None
    va = a.split("=", 1)[1] if a is not None and "=" in a else ""
    vb = b.split("=", 1)[1] if b is not None and "=" in b else ""
    secret = (ka or "") == "token" or (kb or "") == "token"
    same_key = ka == kb
    same_value = va == vb
    print(f"line {n + 1}: key real={ka!r} copy={kb!r} | len real={len(va)} copy={len(vb)} | same key {same_key} |" + (" value compared: hidden (token line)" if secret else f" same value {same_value}"))

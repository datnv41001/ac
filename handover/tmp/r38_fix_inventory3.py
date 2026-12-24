import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "                yield label, method.lower(), route.path, context.dependant if context is not None else route.dependant"
new = ("                # A route included through another router keeps a relative path on the original; the context holds the effective one.\n"
       "                full = (getattr(context, \"path\", None) or route.path) if context is not None else route.path\n"
       "                yield label, method.lower(), full, context.dependant if context is not None else route.dependant")
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8", newline="")
print("inventory script fixed")

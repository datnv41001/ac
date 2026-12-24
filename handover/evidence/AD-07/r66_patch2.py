"""Run 66, second patch: the first patch script wrote two plans for app/main.py from the same original text, so its second
write dropped the import line the first one had added. This adds the import in sorted order; it refuses if the import is
already there or the router is not included.
Usage: r66_patch2.py <repo>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "app" / "main.py"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
assert not any(line.startswith("from .commercial import") for line in lines) and "app.include_router(commercial_router)" in lines, "not the state this patch expects"
imports = [n for n, line in enumerate(lines) if line.startswith("from .") and " import router as " in line]
after = next(n for n in imports if lines[n].split()[1] > ".commercial")
lines.insert(after, "from .commercial import router as commercial_router")
path.write_bytes(eol.join(lines).encode("utf-8"))
print("import inserted at line", after + 1, "before:", lines[after + 1][:60])

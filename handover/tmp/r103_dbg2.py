"""Run 103: where the second patch's search string and the closing script diverge (the shell mangles backslashes and
backticks in an inline -c string). Usage: r103_dbg2.py <r103.py> <r103_patch2.py>"""
import sys
from pathlib import Path

t = Path(sys.argv[1]).read_text(encoding="utf-8")
p = Path(sys.argv[2]).read_text(encoding="utf-8")
out = []
for needle in ("`: (\\d+) đạt", "`: \\d+ đạt", "trên cây `[0-9a-f]{7}`", "KHEAD.group("):
    out.append(f"{needle!r}: {t.count(needle)}")
i = t.index("KHEAD = re.search")
out.append("SCRIPT: " + t[i:t.index("\n", i)].encode("unicode_escape").decode("ascii"))
# the second sub() call of the patch, evaluated the way Python reads the file
start = p.index('sub("trên cây')
end = p.index("\n", start)
call = p[start:end]
out.append("PATCH LINE: " + call.encode("unicode_escape").decode("ascii"))
old = call[len('sub("'):call.index('", kt)') + 1]
old = old.encode("utf-8").decode("unicode_escape")
out.append(f"OLD ({len(old)}): " + old.encode("unicode_escape").decode("ascii"))
out.append(f"count in script: {t.count(old)}")
Path(sys.argv[1]).with_name("r103_dbg2.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

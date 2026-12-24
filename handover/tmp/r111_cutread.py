"""Run 111: a reading copy of the reading file: lines over 1500 chars (whole sheet rows whose text was read before) keep their last 1500 chars."""
import sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
out = []
for line in src.read_text(encoding="utf-8").split("\n"):
    if len(line) > 1500 and line.startswith("|"):
        out.append(f"[{len(line)} chars; last 1500] " + line[-1500:])
    else:
        out.append(line)
dst.write_text("\n".join(out), encoding="utf-8", newline="\n")
print("lines", len(out), "| chars", sum(len(x) for x in out))

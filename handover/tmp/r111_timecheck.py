"""Run 111: the reading file of the real write against the reading file of the last read dry run: list every difference after the write time is normalised."""
import difflib, sys
from pathlib import Path
dry, real = Path(sys.argv[1]).read_text(encoding="utf-8"), Path(sys.argv[2]).read_text(encoding="utf-8")
a = [x.replace("11:42", "11:43") for x in dry.split("\n")]
b = real.split("\n")
out = [f"lines dry {len(a)} | real {len(b)}"]
for line in difflib.unified_diff(a, b, lineterm="", n=0):
    if line.startswith(("---", "+++", "@@")):
        continue
    out.append(line[:230])
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"lines dry {len(a)} | real {len(b)} | differing lines after normalising the write time: {len(out) - 1}")

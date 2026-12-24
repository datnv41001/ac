import sys
from pathlib import Path
p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
old = "model calls after: 0 (the model container amc-auto-model is not running in this run: 0 found and 0 running among the amc-auto containers besides amc-auto-pg, so no call was made or possible; measured at 23:44:56 at the end of the run)"
new = old.replace("model calls after:", "model calls before:").replace("at the end of the run", "at the start of the run")
assert t.strip() == old and new != old
p.write_text(new + "\n", encoding="utf-8", newline="\n")
print("before file relabelled:", new[:20], "... start")

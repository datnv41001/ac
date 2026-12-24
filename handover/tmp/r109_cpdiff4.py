"""Run 109: evaluate the two startswith conditions of the fingerprint-row check exactly as the spot check spells them.
Usage: r109_cpdiff4.py <repo> <W> <spot check script>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, script = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
facts = json.loads((W / "evidence" / "AD-60" / "closing-facts-109.json").read_text(encoding="utf-8"))
head_arc = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
prev_arc = subprocess.run(["git", "-C", str(repo), "show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
added = [r for r in head_arc if r not in set(prev_arc)]
fp_rows = [r for r in added if re.match(r"\| 21[56] \| ", r)]
namespace = {"facts": facts, "CODE": "aa8953a", "fp_rows": fp_rows, "head_arc": head_arc, "prev_arc": prev_arc}
fi = next(i for i, r in enumerate(head_arc) if r == fp_rows[0])
namespace["fi"] = fi
lines = script.read_text(encoding="utf-8").split("\n")
block = "\n".join(lines[n] for n in range(213, 217) if n < len(lines))
start = block.index("head_arc[fi - 1] ==")
end = block.index(",\n      (head_arc[fi - 1]")
condition = block[start:end].replace("\n", " ")
try:
    print("whole condition:", eval(condition, namespace))
except Exception as exc:
    print("could not evaluate:", type(exc).__name__, exc)
for part in re.split(r"\s+and\s+", condition):
    try:
        print(eval(part, namespace), "|", part[:110])
    except Exception as exc:
        print("ERR", type(exc).__name__, "|", part[:110])

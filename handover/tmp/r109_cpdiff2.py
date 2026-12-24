"""Run 109: compare the expected text typed in the spot check (and in the facts script) with the committed row, code point by code point.
Usage: r109_cpdiff2.py <repo> <W> <spotcheck script> <out>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W, script, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
facts = json.loads((W / "evidence" / "AD-60" / "closing-facts-109.json").read_text(encoding="utf-8"))
head_arc = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
row = next(r for r in head_arc if r.startswith("| 215 | bản nháp"))
lines = script.read_text(encoding="utf-8").split("\n")
L = []
for n, line in enumerate(lines, 1):
    if "bản nháp của lối rút lại trước khi vào lab" in line:
        # evaluate the f-string of that line in a namespace holding the facts
        start = line.index("f\"| {facts") if "f\"| {facts" in line else None
        L.append(f"line {n}: {line.strip()[:230]!r}")
        namespace = {"facts": facts, "CODE": "aa8953a"}
        try:
            begin = line.index("f\"| ")
            end = line.index("\"", begin + 3)
            # find the closing quote of this f-string: the next double quote that is followed by `)` or `,` and not preceded by a backtick expression
            value = eval(line[begin:end + 1], namespace)  # the text of this script only
            L.append(f"   evaluates to {value!r}")
            L.append(f"   row startswith it: {row.startswith(value)}")
            for i, (a, b) in enumerate(zip(row, value)):
                if a != b:
                    L.append(f"   first difference at {i}: row {row[max(0, i - 10):i + 10]!r} {[hex(ord(c)) for c in row[i - 1:i + 3]]} vs value {value[max(0, i - 10):i + 10]!r} {[hex(ord(c)) for c in value[i - 1:i + 3]]}")
                    break
        except Exception as exc:  # report only
            L.append(f"   could not evaluate the first f-string here: {type(exc).__name__}: {exc}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L)[:3000])

"""Run 113: map the progress characters of a running `pytest -q` log to the collected test ids.

usage: r113_progress.py <pytest -q log> <collect-only -q output of the same selection> [<out>]
Prints the number of characters read, the percentage label, and every character that is not a pass or a skip with its id.
"""
import re
import sys

log, collected = sys.argv[1], sys.argv[2]
out = sys.argv[3] if len(sys.argv) > 3 else None
text = open(log, encoding="utf-8", errors="replace").read().replace("\r", "")
ids = [line.strip().replace("\\", "/") for line in open(collected, encoding="utf-8", errors="replace")
       if "::" in line and line.strip().startswith("tests/")]
progress = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", text, re.M))
lines = [f"collected ids {len(ids)}; progress characters {len(progress)} ({100 * len(progress) // max(1, len(ids))} %); "
         f"pass {progress.count('.')} skip {progress.count('s')} fail {progress.count('F')} error {progress.count('E')} xfail {progress.count('x')}"]
for index, char in enumerate(progress):
    if char not in ".sx":
        lines.append(f"char {index + 1} = {char}: {ids[index] if index < len(ids) else '?? beyond the collected list'}")
result = "\n".join(lines) + "\n"
sys.stdout.write(result)
if out:
    open(out, "w", encoding="utf-8", newline="\n").write(result)

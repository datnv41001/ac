"""Run 113: name the skipped tests of a finished `pytest -q` log by mapping its skip characters to the collected ids.
usage: r113_skips.py <pytest -q log> <collect-only -q output> [<out>]"""
import re
import sys

log, collected = sys.argv[1], sys.argv[2]
text = open(log, encoding="utf-8", errors="replace").read().replace("\r", "")
ids = [line.strip().replace("\\", "/") for line in open(collected, encoding="utf-8", errors="replace") if "::" in line and line.strip().startswith("tests/")]
progress = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", text, re.M))
lines = [f"collected ids {len(ids)}; progress characters {len(progress)}; equal: {len(ids) == len(progress)}",
         f"pass {progress.count('.')} skip {progress.count('s')} fail {progress.count('F')} error {progress.count('E')} xfail {progress.count('x')}"]
lines += [f"skip at {i + 1}: {ids[i]}" for i, ch in enumerate(progress) if ch == "s"]
lines += [f"fail at {i + 1}: {ids[i]}" for i, ch in enumerate(progress) if ch in "FE"]
out = "\n".join(lines) + "\n"
sys.stdout.write(out)
if len(sys.argv) > 3:
    open(sys.argv[3], "w", encoding="utf-8", newline="\n").write(out)

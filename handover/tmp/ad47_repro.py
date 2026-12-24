"""Reproduce the AD-47 trigger against the real tool: a python process whose command line holds the folder name
and Vietnamese text, then `run-status` called with and without Python's UTF-8 mode. Read-only for the repository.

Usage: ad47_repro.py <repo> <env file> <out file>
"""

import subprocess
import sys
from pathlib import Path

repo, env, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
decoy = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(12)", "AMC-STRATEGY-PROVENANCE-01 lượt dữ kiện thứ tự · tạm dừng"])
lines = []
try:
    for mode in (["-X", "utf8"], []):
        found = subprocess.run([sys.executable, *mode, "scripts/auto_lab.py", "run-status", "--env-file", env], cwd=repo, capture_output=True)
        text = found.stdout.decode("utf-8", "replace")
        shown = [line[:150] for line in text.splitlines() if "lượt dữ kiện" in line or "AMC-STRATEGY-PROVENANCE-01 l" in line]
        lines.append(f"mode {' '.join(mode) or 'default'}: exit {found.returncode}; lock line: {text.splitlines()[0] if text else ''}; decoy listed: {len(shown) > 0}; stderr {len(found.stderr)} bytes")
        lines.extend("   " + line for line in shown[:1])
finally:
    decoy.wait()
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

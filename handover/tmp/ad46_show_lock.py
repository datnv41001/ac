"""Shape of the runtime lock file and of archive part D. Read-only. Usage: ad46_show_lock.py <repo>"""
import json, sys
from pathlib import Path
repo = Path(sys.argv[1])
lock = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
print("lock type:", type(lock).__name__, "| keys:" if isinstance(lock, dict) else "| length:", sorted(lock) if isinstance(lock, dict) else len(lock))
entries = lock if isinstance(lock, list) else next(v for v in lock.values() if isinstance(v, list))
print("entries:", len(entries), "| last entry keys:", sorted(entries[-1]))
last = entries[-1]
print({k: (v if not isinstance(v, (dict, list)) else type(v).__name__) for k, v in last.items()})
rows = (repo / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
start = next(i for i, line in enumerate(rows) if line.startswith("## D."))
for i in range(start, start + 52):
    line = rows[i]
    if line.startswith(("| ", "### ", "**")) and not line.startswith(("| 5 |", "| 4 |", "| 3 |", "| 2 |", "| 1 |", "| 0 |")):
        print(f"{i + 1}: {line[:150]}")

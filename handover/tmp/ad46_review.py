"""Print chosen rebuilt rows in full (UTF-8) for a read before committing. Read-only. Usage: ad46_review.py <repo> <prefix> [<prefix> ...]"""
import sys
from pathlib import Path
rows = (Path(sys.argv[1]) / "docs/AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
for prefix in sys.argv[2:]:
    hits = [line for line in rows if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    print(f"## {prefix}\n{hits[0]}\n")

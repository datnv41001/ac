"""Run 80: where does the lint take the number «0,5» of a decision row from? Read-only.
Usage: r80_probe.py <W> <repo>"""
import sys
from pathlib import Path

W, repo = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import NUMBER, Closing  # noqa: E402
from run_docs_lib import num  # noqa: E402

print("num of 0..12:", [num(i) for i in range(13)])
c = Closing(repo, W, True, "probe")
for n, row in enumerate(c.rows):
    hits = [m.group(0) for m in NUMBER.finditer(row)]
    if "0,5" in hits:
        at = next(m.start() for m in NUMBER.finditer(row) if m.group(0) == "0,5")
        print(f"ledger line {n + 1} ({row[:28]}…): …{row[max(0, at - 60):at + 30]}…")
print("probe done")

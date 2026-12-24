"""Run 111: print the start and the tail of the section-11 risk row the reader named (characters, not bytes)."""
import subprocess, sys
from pathlib import Path
repo, OUT = sys.argv[1], Path(sys.argv[2])
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
rows = led.split("\n")
needle = "(trang đọc cả năm phần đã có mã)"
hits = [i for i, r in enumerate(rows) if needle in r]
out = [f"rows holding the needle: {len(hits)} | ledger row index {hits}"]
r = rows[hits[0]]
cells = r.split(" | ")
out.append("row start [0:90]: " + r[:90])
out.append(f"cells: {len(cells)}")
for k, cell in enumerate(cells):
    out.append(f"  cell {k} [{len(cell)}]: " + (cell[:230] if k != 1 else cell[-330:]))
section = [int(x.split(".")[0]) for x in (" ".join(rows[:hits[0]])[-0:])] if False else None
heads = [int(m[1]) for i, rr in enumerate(rows[:hits[0]]) for m in [__import__('re').match(r"## (\d+)\.", rr)] if m]
out.append(f"section of the row: {heads[-1]}")
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written", len(out))

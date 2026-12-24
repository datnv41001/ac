"""Run 96: extract the AD-60 sheet fields 6, 8, 9 and 12 from the ledger and the design decisions of AD-60 from the archive,
raw and wrapped. Usage: r96_extract.py <repo> <W>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
lines = ledger.split("\n")
start = next(n for n, line in enumerate(lines) if line.startswith("### AD-60 · "))
end = next(n for n in range(start + 1, len(lines)) if lines[n].startswith(("### ", "## ")))
sheet = [line for line in lines[start:end] if re.match(r"^\| (6|8|9|12)\. ", line)]
assert len(sheet) == 4, len(sheet)
decisions = [line for line in archive.split("\n") if line.startswith("| 2026-12-1") and "AD-60" in line and line.count(" | ") == 5]
assert len(decisions) >= 7, len(decisions)
for name, rows in (("r96-sheet-raw.txt", sheet), ("r96-decisions-raw.txt", decisions)):
    raw = W / "tmp" / name
    raw.write_text("\n\n".join(rows) + "\n", encoding="utf-8")
    out = W / "tmp" / name.replace("-raw", "")
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r42_wrap_generic.py"), str(raw), str(out), "1500"], capture_output=True, text=True, encoding="utf-8")
    print(name, "->", out.name, "| wrapped lines:", len(out.read_text(encoding="utf-8").splitlines()), "| exit", run.returncode)
print("sheet chars:", [len(row) for row in sheet], "| decisions:", len(decisions))

"""Run 97: locate the design decision of AD-60 that holds the closing journey of each part; write it raw and wrapped.
Usage: r96_decisions.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
rows = [line for line in archive.split("\n") if line.startswith("| ") and line.count(" | ") == 5 and "Phần năm" in line and "Phần một" in line]
assert len(rows) == 1, len(rows)
raw = W / "tmp" / "r97-closing-raw.txt"
raw.write_text(rows[0] + "\n", encoding="utf-8")
out = W / "tmp" / "r97-closing.txt"
subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r42_wrap_generic.py"), str(raw), str(out), "1500"], check=True)
print("row chars:", len(rows[0]), "| wrapped lines:", len(out.read_text(encoding="utf-8").splitlines()))

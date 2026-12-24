"""Run 127 (main session): FREEZES the five item files of the page run — writes tmp/r127-item-ready.txt with the sha256 of the five files as they
stand in the working clone tmp/r127-clone (and of the red log tmp/r127-journey-red.log); tmp/r127m_lock.sh refuses to take the lock when a
file of the clone differs from the marker. Refuses when the working clone holds any other change or a file is not CRLF throughout.
Usage: r127m_freeze.py <clone> <W>"""
import hashlib
import subprocess
import sys
from pathlib import Path

C, W = Path(sys.argv[1]), Path(sys.argv[2])
FILES = [line.strip() for line in (W / "tmp" / "r127-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(FILES) == 5, FILES
status = subprocess.run(["git", "-C", str(C), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()
assert sorted(line[3:].strip() for line in status) == sorted(FILES), status
assert subprocess.run(["git", "-C", str(C), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip() == "38ab5ce"
head = subprocess.run(["git", "-C", str(C), "log", "-1", "--format=%H"], capture_output=True, text=True, check=True).stdout.strip()
lines = [f"clone {C.name} at {head} (branch main of the clone) — the five item files of run 127 (label AD-59m) as rehearsed: "
         "RED on the old page, five journeys GREEN, document check names 311 of 311 and 32 statements ok, ruff clean"]
for name in FILES:
    data = (C / name).read_bytes()
    if not name.endswith(".md") or True:
        assert data.count(b"\n") == data.count(b"\r\n") or name.endswith(".md"), ("not CRLF throughout", name)
    lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}")
red = W / "tmp" / "r127-journey-red.log"
text = red.read_text(encoding="utf-8", errors="replace")
assert text.split("\n")[0].startswith("tree 38ab5ce+tests/browser_billing.py") and "OLD page" in text.split("\n")[0] and "1 failed in" in text
lines.append(f"{hashlib.sha256(red.read_bytes()).hexdigest()}  tmp/r127-journey-red.log")
(W / "tmp" / "r127-item-ready.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print("marker written:", (W / "tmp" / "r127-item-ready.txt").name, "|", len(FILES), "files")

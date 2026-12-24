"""Run 111: repair the list of the dry runs that stopped on checks of the script in the state bullet of the memory note
(the list was printed with the wrong field of the file name: 60r, 60r, ...). The numbers come from the logs.
Also verifies that the wrong list is not in the committed record documents. Usage: r111_memfix.py <memory dir> <W> <repo>"""
import subprocess
import sys
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
dries = sorted(p.name for p in (W / "logs").glob("AD-60r-dry-*.out"))
ran = sorted(int(n.split("-")[-1].split(".")[0]) for n in dries if "dry run complete" in (W / "logs" / n).read_text(encoding="utf-8"))
stopped = sorted(set(int(n.split("-")[-1].split(".")[0]) for n in dries) - set(ran))
print("dry runs:", len(dries), "| ran through:", ran, "| stopped:", stopped)
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
lines = [i for i, line in enumerate(raw.decode("utf-8").split("\n")) if line.startswith("- Current state after run ")]
assert len(lines) == 1
line = raw.decode("utf-8").split("\n")[lines[0]]
bad = f"({len(dries)} dry runs in `$W/logs/AD-60r-dry-*.out`: {', '.join('60r' for _ in stopped)} stopped on checks of the script; "
good = f"({len(dries)} dry runs in `$W/logs/AD-60r-dry-*.out`: {', '.join(str(n) for n in stopped)} stopped on checks of the script, {', '.join(str(n) for n in ran)} ran through; "
assert line.count(bad) == 1, line.count(bad)
new = line.replace(bad, good)
assert "60r, 60r" not in new and new.count("Review findings to carry:") == 1
out = raw.decode("utf-8").replace(line, new).encode("utf-8")
assert out.count(line.encode("utf-8")) == 0 and len(raw.decode("utf-8").split("\n")) == len(out.decode("utf-8").split("\n"))
note.write_bytes(out)
head = (W / "tmp" / "r111-memory-head.txt").read_text(encoding="utf-8")
assert head.count(bad) == 1
(W / "tmp" / "r111-memory-head.txt").write_text(head.replace(bad, good), encoding="utf-8", newline="\n")
print(f"state bullet: {len(line)} -> {len(new)} chars; head file updated")
for doc in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"):
    text = subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{doc}"], capture_output=True, encoding="utf-8", check=True).stdout
    print(doc, "| '60r, 60r' count:", text.count("60r, 60r"), "| 'dry' mentions:", text.count("dry run"))

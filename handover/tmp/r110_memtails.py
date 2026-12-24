"""Run 110: print the tail lines of the memory notes to extend (UTF-8 to a file; the console mangles it).
Usage: r110_memtails.py <memory dir> <out file>"""
import sys
from pathlib import Path

MEM, OUT = Path(sys.argv[1]), Path(sys.argv[2])
names = ["derive-counters-and-silent-checks.md", "feedback/amc-closing-library-gotchas.md", "feedback/amc-browser-journey-import-file-client-fixture.md",
         "feedback/amc-browser-journey-reduced-motion-measurement.md", "feedback/amc-schedule-arrivals-stall-a-running-turn.md", "feedback/amc-read-the-preview-not-only-the-lint.md"]
out = []
for name in names:
    raw = (MEM / name).read_bytes()
    eol = "CRLF" if b"\r\n" in raw else "LF"
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    out.append(f"=== {name}: {len(raw)} bytes, {len(lines)} lines, {eol}, ends with newline: {raw.endswith(b'\n')}, 'Run 110' already: {'Run 110' in raw.decode('utf-8')}")
    for line in lines[-3:]:
        out.append("   " + (line[:520] + ("…" if len(line) > 520 else "")))
index = (MEM / "MEMORY.md").read_bytes().decode("utf-8")
out.append(f"=== MEMORY.md: {len(index.encode('utf-8'))} bytes")
for line in index.split("\n"):
    if any(k in line for k in ("derive-counters", "closing-library-gotchas", "browser-journey-import-file", "browser-journey-reduced", "schedule-arrivals", "read-the-preview")):
        out.append(f"   [{len(line)}] " + line[:60] + " … " + line[-110:])
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written", len(out), "lines")

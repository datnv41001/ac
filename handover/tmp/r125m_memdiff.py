"""Run 125 (main session): the changes the memory patch rehearsal made, as whole lines (added / removed) per file, into a file
to be read (never `cut -c`). Usage: r125m_memdiff.py <before dir> <after dir> <out>"""
import difflib
import sys
from pathlib import Path

before, after, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []
for new in sorted(p for p in after.rglob("*") if p.is_file()):
    rel = new.relative_to(after)
    old = before / rel
    a = old.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") if old.exists() else []
    b = new.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
    if a == b:
        continue
    crlf = b"\r\n" in new.read_bytes()
    lines.append(f"=== {rel.as_posix()} ({'CRLF' if crlf else 'LF'}, before {len(a)} lines -> after {len(b)} lines)")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for line in a[i1:i2]:
            lines.append(f"  - {line}")
        for line in b[j1:j2]:
            lines.append(f"  + {line}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(len(lines), "lines ->", out.name)

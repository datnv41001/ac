"""Adds the tools of a run to the hash list, or only verifies it. Usage: r41_hashes.py <evidence dir> [--write] [name ...]
One line per file: `<sha256> *<name>` (the shape of sha256sum). Without names nothing is added; with names and without --write
the planned lines are printed and nothing is written. A listed file whose content changed gets its line replaced, not doubled."""
import hashlib, sys
from pathlib import Path
args = sys.argv[1:]
evidence, write = Path(args[0]), "--write" in args
names = [arg for arg in args[1:] if arg != "--write"]
listing = evidence / "tools-sha256.txt"
digest = lambda name: hashlib.sha256((evidence / name).read_bytes()).hexdigest()
raw = listing.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = [line for line in raw.decode("utf-8").split(eol) if line]
known = {}
for line in lines:
    value, star, name = line.partition(" *")
    assert star and len(value) == 64 and name not in known, line
    known[name] = value
stale = sorted(name for name, value in known.items() if (evidence / name).exists() and digest(name) != value)
absent = [name for name in known if not (evidence / name).exists()]
print("listed", len(lines), "| listed but changed:", stale, "| listed but absent:", absent)
for name in names:
    assert (evidence / name).exists(), name
if not names:
    sys.exit(0)
out = list(lines)
for name in names:
    value = digest(name)
    if name not in known:
        out.append(f"{value} *{name}")
        print("added  ", value[:16], name)
    elif known[name] == value:
        print("kept   ", value[:16], name)
    else:
        out = [f"{value} *{name}" if line.endswith(" *" + name) else line for line in out]
        print("updated", known[name][:16], "->", value[:16], name)
if write:
    listing.write_bytes((eol.join(out) + eol).encode("utf-8"))
    print("written:", len(out), "lines")

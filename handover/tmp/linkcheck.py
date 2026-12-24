"""List relative links and backticked repo paths in the governance docs that do not resolve."""
import re, sys
from pathlib import Path

root = Path(sys.argv[1])
docs = [Path(p) for p in sys.argv[2:]]
link = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
ticks = re.compile(r"`((?:docs|research|tests|scripts|app|migrations|catalog|\.github)/[A-Za-z0-9_./-]+)`")
for doc in docs:
    text = doc.read_text(encoding="utf-8")
    missing = sorted({t for t in link.findall(text) if not t.startswith(("http", "codex:")) and not (doc.parent / t).exists()})
    gone = sorted({t.rstrip("/") for t in ticks.findall(text) if not (root / t.rstrip("/")).exists()})
    print(f"{doc.name}: {len(missing)} broken links, {len(gone)} missing paths")
    for t in missing:
        print("   link ->", t)
    for t in gone:
        print("   path ->", t)

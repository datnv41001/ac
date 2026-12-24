"""Run 109: (1) what the module document says about versions, routes and the startup test (it is stale for the withdrawal path);
(2) the adjacent doubled word the reading tool flags in «Việc kế», in the committed row and in the preview row.
Usage: r109_docstale.py <repo> <ledger at HEAD (tmp copy)> <preview> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, committed, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
doc = (repo / "docs" / "INFLUENCE-OPERATIONS.md").read_text(encoding="utf-8")
lines = [f"module document: withdraw mentions {len(re.findall('withdraw', doc))}; 'at_version_6' {doc.count('at_version_6')}; 'at_version_7' {doc.count('at_version_7')}; "
         f"'[1, 2, 3, 4, 5, 6]' {doc.count('[1, 2, 3, 4, 5, 6]')}; ' 6]' {len(re.findall(r'(?<!\d)6\]', doc))}; 'phiên bản 6' {doc.count('phiên bản 6')}; 'version 6' {doc.count('version 6')}; "
         f"'29' {len(re.findall(r'(?<!\d)29(?!\d)', doc))}; '30' {len(re.findall(r'(?<!\d)30(?!\d)', doc))}; 'route' {doc.count('route')}"]
for needle in ("29", "phiên bản 6", "1, 2, 3, 4, 5, 6"):
    for m in list(re.finditer(re.escape(needle), doc))[:4]:
        lines.append(f"  «{needle}» at {m.start()}: …{doc[max(0, m.start() - 90):m.end() + 90]!r}…")
pattern = re.compile(r"\b(\S+(?: \S+)?)\s+\1\b", re.I)


def doubled(row):
    return [f"match {m.group(0)!r} at {m.start()}: …{row[max(0, m.start() - 60):m.end() + 60]}…" for m in pattern.finditer(row)]


label = "| Việc kế |"
for name, path in (("committed", committed), ("preview", preview)):
    rows = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    hits = [r for r in rows if r.startswith(label)]
    lines.append(f"{name}: rows starting with «Việc kế»: {len(hits)}")
    for r in hits:
        lines += doubled(r)
head = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
for name, text in (("HEAD", head), ("HEAD~1", old)):
    rows = [r for r in text.replace("\r\n", "\n").split("\n") if r.startswith(label)]
    lines.append(f"{name} by git: rows {len(rows)}")
    for r in rows:
        lines += doubled(r)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")

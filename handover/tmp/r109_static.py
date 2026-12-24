"""Run 109: where the word «withdraw» and the influence outcomes block live in app/static (to aim the command check of «Chưa làm»).
Usage: r109_static.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []
for p in sorted((repo / "app" / "static").rglob("*")):
    if p.is_file() and p.suffix in (".js", ".html"):
        text = p.read_text(encoding="utf-8")
        lines.append(f"{p.relative_to(repo).as_posix()}: withdraw={len(re.findall('withdraw', text))} outcomes={text.count('/outcomes')} reconcile={len(re.findall('reconcile', text))} bytes={len(text)}")
html = (repo / "app" / "static" / "index.html")
if html.exists():
    lines.append("index.html script tags: " + " | ".join(re.findall(r'<script[^>]*src="([^"]+)"', html.read_text(encoding="utf-8"))))
for name in ("IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md"):
    for i, line in enumerate((repo / "docs" / name).read_text(encoding="utf-8").split("\n")):
        if "MKT-14" in line:
            lines.append(f"{name}:{i + 1} len={len(line)} withdraw={len(re.findall('withdraw|rút lại', line, re.I))} :: {line[:160]}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")

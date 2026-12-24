"""Run 70, read-only: the sources of module MKT-14 (PR & Influence) for the sheet of AD-09 — the row of the work breakdown and its
workflow, the roles that mention it, the product spec, the Master Instructions, the two status documents and the rule of the sheet.
Usage: r70_sources.py <repo> <out>"""
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def wrapped(label, line, width=900):
    lines.append(f"{label}:")
    for k in range(0, len(line), width):
        lines.append(("  " if k == 0 else "    ") + line[k:k + width])


def rows(name):
    raw = (repo / name).read_bytes()
    return raw.decode("utf-8").replace("\r\n", "\n").split("\n"), "CRLF" if b"\r\n" in raw else "LF"


NEEDLES = ("MKT-14", "PR & Influence", "PR &amp; Influence", "KOL", "influenc", "phát ngôn", "quyền hình ảnh", "nhận diện", "người ảnh hưởng", "WF-15")
for name in ("docs/AMC-WORK-BREAKDOWN.md", "docs/PRODUCT_SPEC_V1.md", "docs/PR9-TRACEABILITY.md", "docs/IMPLEMENTATION_STATUS.md", "docs/AMC-MASTER-INSTRUCTIONS.md",
             "docs/AMC-ROADMAP.md", "AGENTS.md"):
    if not (repo / name).exists():
        lines.append(f"=== {name}: ABSENT ===")
        continue
    text, eol = rows(name)
    hits = [n for n, line in enumerate(text, 1) if any(needle in line for needle in NEEDLES)]
    lines.append(f"=== {name}: {len(text)} lines, {eol}, {len(hits)} lines hold a needle ===")
    for n in hits[:40]:
        wrapped(f"{n}", text[n - 1])
    if len(hits) > 40:
        lines.append(f"  … {len(hits) - 40} more")
for name, key in (("catalog/workflows.json", "WF-15"), ("catalog/agent_roles.json", None)):
    data = json.loads((repo / name).read_text(encoding="utf-8"))
    lines.append(f"=== {name}: type {type(data).__name__}, {len(data)} entries ===")
    items = data if isinstance(data, list) else data.get("workflows" if key else "roles", data)
    if isinstance(items, dict):
        items = [dict(value, _key=k) if isinstance(value, dict) else {"_key": k, "value": value} for k, value in items.items()]
    for item in items:
        text = json.dumps(item, ensure_ascii=False)
        if (key and key in text) or (not key and re.search(r"PR|influenc|KOL|legal|compliance|brand", text, re.I)):
            wrapped("entry", text)
# The headings of the Master Instructions, to find parts E and F.
mi, _ = rows("docs/AMC-MASTER-INSTRUCTIONS.md")
lines.append("=== headings of AMC-MASTER-INSTRUCTIONS.md ===")
lines += [f"{n}: {line[:160]}" for n, line in enumerate(mi, 1) if line.startswith("#") or re.match(r"^\*\*[A-N]\.", line) or re.match(r"^[A-N]\. ", line)]
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(lines)} lines written to {out.name}")

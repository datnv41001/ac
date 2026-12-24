"""Run 91, read-only: every backticked name of docs/SUPPORT-OPERATIONS.md must exist verbatim in the repository
(a file path must exist; an identifier or a quoted message must appear in app/, migrations/ or tests/).
Usage: r91_docnames.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
doc = (repo / "docs" / "SUPPORT-OPERATIONS.md").read_text(encoding="utf-8")
sources = {}
for folder in ("app", "migrations", "tests"):
    for path in (repo / folder).rglob("*"):
        if path.suffix in (".py", ".sql", ".js", ".css", ".html", ".json") and path.is_file():
            sources[path.relative_to(repo).as_posix()] = path.read_text(encoding="utf-8", errors="replace")
ALL = "\n".join(sources.values())
others = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (repo / "docs").glob("*.md") if p.name != "SUPPORT-OPERATIONS.md")

REPORT, ok = [], 0
seen = []
for span in re.findall(r"`([^`\n]+)`", doc):
    if span not in seen:
        seen.append(span)
for span in seen:
    if span in ALL or span in others:  # a whole form that appears verbatim (a version list, a message)
        ok += 1
        REPORT.append(f"ok | {span} | {'code' if span in ALL else 'docs'}")
        continue
    parts = re.split(r"\s*[,;→()]+\s*", span)
    good = True
    where = []
    for part in parts:
        part = part.strip(" ,;")
        if not part:
            continue
        if "/" in part and " " not in part and (repo / part).exists():
            where.append("path")
            continue
        if part in ("GET", "POST", "PUT", "UPDATE", "DELETE", "SELECT", "INSERT"):
            where.append("sql")
            continue
        if part in ALL or part in others:
            where.append("code" if part in ALL else "docs")
            continue
        # routes (`POST /articles/{article_id}/publish`, a bare `/archive`), page routes (`#/support-ops`)
        verb = re.fullmatch(r"(GET|POST|PUT|DELETE) ?(/.*)?", part)
        route = f'("{part.partition(" ")[2] or ""}")' if verb else f'("{part}")'
        if (verb and route in ALL) or (part.startswith("#/") and f'data-route="{part[2:]}"' in ALL):
            where.append("route")
            continue
        if re.fullmatch(r"\[(\d|, ()+)\]", part):
            where.append("list")
            continue
        # compound forms: `table.column`, a pytest node id `file::function`
        column = re.fullmatch(r"(\w+)\.(\w+)", part)
        if column and column.group(1) in ALL and column.group(2) in ALL:
            where.append("table.column")
            continue
        node = re.fullmatch(r"(tests/\S+\.py)::(test_\w+)", part)
        if node and (repo / node.group(1)).exists() and f"def {node.group(2)}(" in sources.get(node.group(1), ""):
            where.append("node id")
            continue
        good = False
        where.append("MISSING")
    ok += good
    REPORT.append(f"{'ok' if good else 'FAIL'} | {span} | {', '.join(where)}")
out.write_text("\n".join(REPORT) + f"\nRESULT: {ok} of {len(REPORT)} names found\n", encoding="utf-8")
print(f"RESULT: {ok} of {len(REPORT)} names found")
for line in REPORT:
    if line.startswith("FAIL"):
        print(line)

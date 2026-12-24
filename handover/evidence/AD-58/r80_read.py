"""Run 80: the sources of the item AD-58 in one UTF-8 file for reading — the work breakdown of AGY-03, the module document of
AGY-03, the closed sheet of AD-07 in archive part E, the decisions of archive part B about AGY-03, the routers, models, migration and
tests of the commercial module (names only), and the model script of a run that opens an item by its sheet.
Usage: r80_read.py <repo> <W> <out>"""
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []


def show(title, rows, limit=700):
    lines.append(f"===== {title} ({len(rows)} lines)")
    lines.extend(f"{n}\t{row[:limit]}" for n, row in rows)


def file_rows(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


docs = sorted(p.name for p in (repo / "docs").iterdir() if p.is_file())
lines.append("===== docs/ files: " + ", ".join(docs))
wb = file_rows(repo / "docs" / "AMC-WORK-BREAKDOWN.md")
hits = [n for n, row in enumerate(wb) if "AGY-03" in row]
lines.append(f"===== WORK BREAKDOWN: AGY-03 occurs at lines {[n + 1 for n in hits][:20]} of {len(wb)}; headings:")
heads = [(n + 1, row) for n, row in enumerate(wb) if row.startswith("#")]
lines.append(str(heads[:60]))
start = next((n for n, row in enumerate(wb) if row.startswith("#") and "AGY-03" in row), None)
if start is not None:
    end = next((n for n in range(start + 1, len(wb)) if wb[n].startswith("## ")), len(wb))
    show("WORK BREAKDOWN, the section of AGY-03 (whole)", list(enumerate(wb[start:end], start + 1)), 900)
for name in docs:
    if "AGY" in name or "COMMERC" in name or "SOW" in name.upper():
        show(f"docs/{name} (whole file)", list(enumerate(file_rows(repo / "docs" / name), 1)), 700)
ar = file_rows(repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md")
sheets = [n for n, row in enumerate(ar) if row.startswith("### AD-07 · ")]
if sheets:
    s = sheets[0]
    e = next(n for n in range(s + 1, len(ar)) if ar[n].startswith(("### ", "## ")))
    show("ARCHIVE part E, the closed sheet of AD-07 (whole)", list(enumerate(ar[s:e], s + 1)), 2600)
dec_head = next(n for n, row in enumerate(ar) if row.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
show("ARCHIVE part B, decision rows naming AGY-03 or thương mại or AD-07", [(n + 1, row) for n, row in enumerate(ar) if n > dec_head and row.startswith("| 2026-12-1") and re.search(r"AGY-03|thương mại|AD-07|AD-58", row)][:12], 1500)
runs = next(n for n, row in enumerate(ar) if row.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
show("ARCHIVE part A, the latest run row", [(runs + 3, ar[runs + 2])], 3200)
for name in ("app/commercial.py", "app/commercial_models.py", "migrations/commercial/001_sow.sql", "tests/test_commercial.py", "tests/browser_commercial.py", "app/static/commercial-desk.js"):
    path = repo / name
    if path.exists():
        rows = file_rows(path)
        show(f"{name}: {len(rows)} lines; headings, routes, classes, tables, policies, tests",
             [(n + 1, row) for n, row in enumerate(rows) if re.match(r"^(class |def |async def |@router|@manage|@router\.|CREATE (TABLE|POLICY|FUNCTION|TRIGGER|INDEX|UNIQUE INDEX)|ALTER TABLE|GRANT|REVOKE|export |const \w+ ?=|function )", row) or "APIRouter(" in row], 220)
    else:
        lines.append(f"===== {name}: ABSENT")
static = sorted(p.name for p in (repo / "app" / "static").iterdir() if p.is_file())
lines.append("===== app/static files: " + ", ".join(static))
show("$W/tmp/r76.py (whole file)", list(enumerate(file_rows(W / "tmp" / "r76.py"), 1)), 900)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")

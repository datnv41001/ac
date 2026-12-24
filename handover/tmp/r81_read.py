"""Run 81: the code the quote module has to mirror — read-only excerpts of the commercial and webhook lines, the registration places,
the tests and the identifier inventory. Written to one UTF-8 file for the Read tool.
Usage: r81_read.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def whole(name, limit=None):
    rows = (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    lines.append(f"===== {name} ({len(rows)} lines)")
    lines.extend(f"{n + 1}\t{row}" for n, row in enumerate(rows[:limit] if limit else rows))


def part(name, start, end):
    rows = (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    lines.append(f"===== {name} lines {start}-{min(end, len(rows))} of {len(rows)}")
    lines.extend(f"{n + 1}\t{rows[n]}" for n in range(start - 1, min(end, len(rows))))


def grep(title, name, pattern, width=220):
    rows = (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    hits = [(n + 1, row) for n, row in enumerate(rows) if re.search(pattern, row)]
    lines.append(f"===== {title}: {len(hits)} line(s) in {name}")
    lines.extend(f"{n}\t{row[:width]}" for n, row in hits)


whole("app/commercial_models.py")
whole("migrations/commercial_contract.py")
whole("migrations/webhooks_contract.py")
part("migrations/apply.py", 200, 262)
part("app/database.py", 165, 210)
grep("app/main.py routers", "app/main.py", r"include_router.*(commercial|webhooks|billing)|import.*(commercial|webhooks)")
part("tests/test_commercial.py", 1, 118)
for path in sorted((repo / "tests").glob("*.py")):
    rows = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    hits = [(n + 1, row) for n, row in enumerate(rows) if re.search(r"commercial_installed|webhooks_installed|commercial_versions|webhooks_versions", row)]
    if hits:
        lines.append(f"===== {path.name}: {len(hits)} line(s)")
        lines.extend(f"{n}\t{row[:240]}" for n, row in hits)
part("tests/test_body_identifier_inventory.py", 1, 70)
grep("PINNED entries of the inventory", "tests/test_body_identifier_inventory.py", r"commercial|webhooks")
whole("tests/conftest.py", 60)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")

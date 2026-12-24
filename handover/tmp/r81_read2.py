"""Run 81, second read: the fixtures, the tenant guard, the SQL functions for role and client scope, the audit model and the tests of
the identifier inventory. Read-only; written to one UTF-8 file for the Read tool.
Usage: r81_read2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def rows_of(name):
    return (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def part(name, start, end, width=None):
    rows = rows_of(name)
    lines.append(f"===== {name} lines {start}-{min(end, len(rows))} of {len(rows)}")
    for n in range(start - 1, min(end, len(rows))):
        lines.append(f"{n + 1}\t{rows[n] if width is None else rows[n][:width]}")


def around(name, pattern, before, after):
    rows = rows_of(name)
    hits = [n for n, row in enumerate(rows) if re.search(pattern, row)]
    lines.append(f"===== {name} /{pattern}/: hits at {[h + 1 for h in hits]}")
    for h in hits[:2]:
        lines.extend(f"{n + 1}\t{rows[n]}" for n in range(max(0, h - before), min(len(rows), h + after)))


part("tests/agency_fixtures.py", 1, 400)
around("app/security.py", r"^def require_tenant", 0, 34)
for name in sorted(p.name for p in (repo / "migrations").glob("*.sql")):
    rows = (repo / "migrations" / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    for n, row in enumerate(rows):
        if re.search(r"FUNCTION amc_acl\.(member_role|client_scope)\(", row):
            lines.append(f"===== migrations/{name} line {n + 1}")
            lines.extend(f"{k + 1}\t{rows[k]}" for k in range(n, min(len(rows), n + 22)))
around("app/models.py", r"^class AuditEvent", 0, 14)
part("tests/test_body_identifier_inventory.py", 132, 316, width=210)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")

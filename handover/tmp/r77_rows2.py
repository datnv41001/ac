"""Run 77, read-only, second dump: the fixtures, the inventory test's pinned list, the startup gate, the router registration, the
security helpers, the audit model, and one existing policy for a write that has no user session.
Usage: r77_rows2.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def read(name):
    return (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def show(label, text, width=400):
    out_lines.append(f"{label} | {text[:width]}")


def block(name, start, end, width=400):
    lines = read(name)
    out_lines.append(f"##### {name} lines {start}-{min(end, len(lines))} of {len(lines)}")
    for n in range(start - 1, min(end, len(lines))):
        if lines[n].strip():
            show(f"{n + 1:>4}", lines[n], width)


def grep(pattern, *folders):
    text = subprocess.run(["git", "-C", str(repo), "grep", "-n", "-E", pattern, "--", *folders], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    return [line for line in text.split("\n") if line]


block("tests/agency_fixtures.py", 1, 150, 330)
block("tests/test_body_identifier_inventory.py", 1, 40, 330)
out_lines.append("##### inventory: the entries of the support desk, commercial, billing and influence lines")
for line in read("tests/test_body_identifier_inventory.py"):
    if re.search(r"support/incidents|sow|subscription|influence|briefs", line):
        show("inv", line, 330)
block("tests/test_body_identifier_inventory.py", 280, 315, 330)
block("app/database.py", 1, 60, 300)
block("app/database.py", 140, 206, 300)
out_lines.append("##### app/main.py: router imports, includes, the audit helper, the raw-body helpers if any")
for n, line in enumerate(read("app/main.py")):
    if re.search(r"include_router|import router|^def audit|request\.body|Body\(|async def|support_router|influence_router", line):
        show(f"{n + 1:>4}", line, 300)
block("app/security.py", 55, 125, 300)
out_lines.append("##### app/models.py: AuditEvent, Membership, new_id, utcnow")
lines = read("app/models.py")
for n, line in enumerate(lines):
    if re.search(r"^def new_id|^def utcnow|^class AuditEvent|^class Membership|^class User\b|^class Tenant\b", line):
        for k in range(n, min(len(lines), n + 22)):
            if lines[k].strip():
                show(f"{k + 1:>4}", lines[k], 260)
            if k > n and re.match(r"^\S", lines[k]) and not lines[k].startswith(("def ", "class ")):
                break
        out_lines.append("   ---")
out_lines.append("##### policies of writes that have no user session (worker settings) in the migrations")
for line in grep("worker_campaign|worker_client", "migrations")[:40]:
    show("pol", line[:400], 330)
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)

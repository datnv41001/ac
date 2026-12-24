"""Run 77, read-only: what the first webhook receiver (AD-56) needs from the latest module with code (support desk), the registration
points, the inventory test, the request context, the worker protocol migrations, the fixtures and the contracts. Capped per item.
Usage: r77_rows.py <repo> <out>"""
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


def block(name, start, end, width=400, step=1):
    lines = read(name)
    out_lines.append(f"##### {name} lines {start}-{min(end, len(lines))} of {len(lines)}")
    for n in range(start - 1, min(end, len(lines)), step):
        if lines[n].strip():
            show(f"{n + 1:>4}", lines[n], width)


def grep(pattern, *folders):
    text = subprocess.run(["git", "-C", str(repo), "grep", "-n", "-E", pattern, "--", *folders], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    return [line for line in text.split("\n") if line]


out_lines.append("##### A. where the latest module is registered")
for line in grep("support_desk|SupportIncident|support_installed|incident_versions", "app", "migrations", "tests/conftest.py", "tests/test_body_identifier_inventory.py", "tests/test_support_desk.py", "scripts/auto_lab.py"):
    show("A", line, 260)
block("migrations/apply.py", 190, 240)
block("migrations/support_desk/001_incidents.sql", 1, 179, 330)
for name in sorted(p.name for p in (repo / "migrations").glob("*_contract.py")):
    out_lines.append(f"##### contract file {name}")
block("migrations/influence_contract.py", 1, 80, 300)
block("app/access.py", 1, 52, 300)
block("migrations/025_c3_writer_protocol.sql", 1, 24, 400)
block("migrations/026_campaign_sandbox_writer.sql", 1, 16, 400)
block("tests/conftest.py", 1, 28, 400)
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)

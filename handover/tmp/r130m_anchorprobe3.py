"""Run 130 (main session): third read-only probe — the sheet's claims that r130.py does not assert by command (severity levels,
the options A and C of G-9, extra=forbid of the support desk bodies, the function around the two clock lines of 004, the
closed_at rule). Every line comes from Git at 7dbd3be. Nothing is written.
Usage: r130m_anchorprobe3.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def show(name):
    return subprocess.run(["git", "-C", str(repo), "show", f"7dbd3be:{name}"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")


tm = show("docs/AMC-THREAT-MODEL-STAGE3.md")
for n in (139, 142):
    print(f"--- threat model line {n}, cells:")
    for cell in tm[n - 1].split(" | "):
        print("   ", cell[:160])
print("--- threat model: the header of the table holding lines 139 and 142")
heads = [(n + 1, l[:170]) for n, l in enumerate(tm[:139]) if l.startswith("| ") and "T-0" not in l and "|" in l[2:]][-2:]
for n, l in heads:
    print("   ", n, l)
arc = show("docs/AMC-AUTO-DEV-ARCHIVE.md")
print("--- archive lines 1912-1926 (the options of G-9)")
for n in range(1911, 1926):
    print(f"   {n + 1}: {arc[n][:420]}")
app = show("app/support_desk.py")
print("--- app/support_desk.py: extra= lines and fields ending in _at")
for n, l in enumerate(app):
    if re.search(r"extra\s*=|_at\s*:", l):
        print(f"   {n + 1}: {l.strip()[:150]}")
v = show("migrations/billing/004_payments.sql")
fn = None
for n, l in enumerate(v):
    m = re.search(r"CREATE (OR REPLACE )?FUNCTION\s+([\w.]+)\(", l, re.I)
    if m:
        fn = (n + 1, m.group(2))
    if n + 1 in (911, 913):
        print(f"--- 004_payments.sql line {n + 1} sits in function {fn}: {l.strip()[:150]}")
tb = show("tests/test_billing.py")
print("--- tests/test_billing.py lines 344-358")
for n in range(343, 358):
    print(f"   {n + 1}: {tb[n][:200]}")
b1 = show("migrations/billing/001_subscription.sql")
print("--- migrations/billing/001_subscription.sql: lines holding closed_at")
for n, l in enumerate(b1):
    if "closed_at" in l:
        print(f"   {n + 1}: {l.strip()[:190]}")

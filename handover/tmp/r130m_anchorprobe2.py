"""Run 130 (main session): second read-only probe of the sheet's anchors (the first probe left these open). Nothing is written.
Usage: r130m_anchorprobe2.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")


names = git("ls-tree", "-r", "--name-only", "7dbd3be", "tests").split("\n")
print("--- files under tests/ at 7dbd3be:", len([n for n in names if n.strip()]))
for needle in ("def raw_sqlstate", "def raw_update"):
    hits = []
    for name in names:
        if not name.endswith(".py"):
            continue
        for n, line in enumerate(git("show", f"7dbd3be:{name}").split("\n")):
            if needle in line:
                hits.append(f"{name}:{n + 1}: {line.strip()[:150]}")
    say = hits if hits else [f"NO DEFINITION OF {needle}"]
    print(f"--- {needle}")
    for line in say[:6]:
        print("   ", line)
for name in ("tests/test_commercial.py", "tests/test_influence.py"):
    src = git("show", f"7dbd3be:{name}").split("\n")
    cur = None
    found = {}
    for n, line in enumerate(src):
        m = re.match(r"def (test_\w+)\(", line)
        if m:
            cur = m.group(1)
        if cur and ("55000" in line or "current_revision" in line) and ("execute" in "\n".join(src[max(0, n - 6):n + 1]) or "sqlstate" in line):
            found.setdefault(cur, []).append(n + 1)
    print(f"--- {name}: tests holding current_revision or 55000 together with raw SQL near by")
    for k, v in list(found.items())[:10]:
        print("   ", k, v)
led = git("show", "7dbd3be:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
row = next(l for l in led if l.startswith("| AD-61 |"))
print("--- the AD-61 row, full, in cells")
for cell in row.split(" | "):
    print("   ", cell[:900])
ad19 = next(l for l in led if l.startswith("| AD-19 |"))
print("--- the AD-19 row: clauses with L3 or 22:09")
for m in re.finditer(r"[^;]*(L3|22:09)[^;]*", ad19):
    print("   ", m.group(0).strip()[:400])
mx = git("show", "7dbd3be:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").split("\n")
print("--- matrix line 13 (first 700 chars)")
print("   ", mx[12][:700])
print("--- matrix line 19 (first 700 chars)")
print("   ", mx[18][:700])
arc = git("show", "7dbd3be:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
print("--- archive: sheets of AD-59 and AD-60")
for n, l in enumerate(arc):
    if l.startswith("### AD-59 · ") or l.startswith("### AD-60 · "):
        print("   ", n + 1, l[:80])
print("--- archive: part heads")
for n, l in enumerate(arc):
    if l.startswith("## ") and re.match(r"## [A-G]\.", l):
        print("   ", n + 1, l[:70])

# r122m_len.py — run 122: measure the three sheet texts of tmp/r122-design.md with the regex of the sheet tool of run 119
# (the same line shape), and the growth they cause against the committed rows 9 and 11. Read-only.
# Usage: r122m_len.py <repo> <design.md>
import re, subprocess, sys
from pathlib import Path

repo, design = Path(sys.argv[1]), Path(sys.argv[2])
text = design.read_text(encoding="utf-8")
found = {}
for number, body in re.findall(r"^(FIELD \d+)[^\n:]*: « (.*) »$", text, re.M):
    found[int(number.split()[1])] = body
    print(f"FIELD {number.split()[1]}: {len(body)} characters, {body.count('{TIME}')} TIME placeholder")
ledger = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
i = ledger.index("### AD-59 · ")
j = ledger.find("\n### ", i + 1)
sheet = ledger[i:j]
for line in sheet.split("\n"):
    m = re.match(r"\| (\d+)\. [^|]+ \| (.*) \|$", line)
    if m and int(m.group(1)) in (8, 9, 10, 11):
        n = int(m.group(1))
        print(f"row {n}: {len(m.group(2))} characters now; +{len(found.get(n, ''))} -> {len(m.group(2)) + len(found.get(n, ''))}")
print("note room left on row 11 under the cap of 500:", 500 - len(found.get(11, "")))

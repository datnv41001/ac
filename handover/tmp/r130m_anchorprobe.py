"""Run 130 (main session): read-only probe of the anchors the sheet of AD-61 cites that r130.py does NOT assert by command
(every line comes from Git at 7dbd3be; nothing is written). Output is cut to KEEP characters a line.
Usage: r130m_anchorprobe.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
KEEP = 230


def show(rev, name):
    return subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{name}"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")


def say(label, lines):
    print(f"--- {label}")
    for line in lines[:12]:
        print("   ", line[:KEEP])


hyg = show("7dbd3be", "tests/test_error_response_hygiene.py")
say("tests/test_error_response_hygiene.py: lines holding ROUTES", [f"{n + 1}: {l}" for n, l in enumerate(hyg) if "ROUTES" in l])
rb = show("7dbd3be", "migrations/runtime_bundle.py")
say("migrations/runtime_bundle.py lines 19-37", [f"{n + 1}: {rb[n]}" for n in range(18, 37)])
fx = show("7dbd3be", "tests/agency_fixtures.py")
say("tests/agency_fixtures.py: fixtures and raw helpers", [f"{n + 1}: {l}" for n, l in enumerate(fx) if re.match(r"\s*(def (api|agency|account|create|raw_sqlstate|raw_update)\b|@pytest\.fixture)", l)][:24])
for name in ("tests/test_commercial.py", "tests/test_influence.py"):
    src = show("7dbd3be", name)
    hits = [f"{n + 1}: {l.strip()}" for n, l in enumerate(src) if l.lstrip().startswith("def test_") and "raw" in l.lower()]
    say(f"{name}: tests whose name says raw", hits)
led = show("7dbd3be", "docs/AMC-AUTO-DEV-LEDGER.md")
say("ledger: section heads with line numbers", [f"{n + 1}: {l}" for n, l in enumerate(led) if l.startswith("## ")])
say("ledger: the AD-61 row", [f"{n + 1}: {l}" for n, l in enumerate(led) if l.startswith("| AD-61 |")])
ad19 = [l for l in led if l.startswith("| AD-19 |")]
say("ledger: the AD-19 row (first 600 chars)", [ad19[0][:600]] if ad19 else ["NO AD-19 ROW"])
sec = {}
cur = "preamble"
for n, l in enumerate(led):
    if l.startswith("## "):
        cur = l
    sec.setdefault(cur, []).append((n + 1, l))
for head, rows in sec.items():
    if head.startswith("## 11."):
        say("ledger section 11: rows naming T-03 or T-06", [f"{n}: {l}" for n, l in rows if re.search(r"\bT-0[36]\b", l)])
tm = show("7dbd3be", "docs/AMC-THREAT-MODEL-STAGE3.md")
say("threat model lines 139 and 142", [f"139: {tm[138]}", f"142: {tm[141]}"])
mx = show("7dbd3be", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
say("matrix lines 3 and 8", [f"3: {mx[2]}", f"8: {mx[7]}"])
say("matrix lines 235 and 254", [f"235: {mx[234]}", f"254: {mx[253]}"])
arc = show("7dbd3be", "docs/AMC-AUTO-DEV-ARCHIVE.md")
part = "preamble"
parts = []
for n, l in enumerate(arc):
    if l.startswith("## "):
        part = l
    if l.startswith("### AD-") and " · " in l:
        parts.append((n + 1, part[:40], l[:50]))
say("archive: sheets «### AD-… ·» with their part", parts)
say("archive: the G-9 reading B sentence", [f"{n + 1}: {l}" for n, l in enumerate(arc) if "Vòng tự động làm ngay, không chờ: phương án B" in l])

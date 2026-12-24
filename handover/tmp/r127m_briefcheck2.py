"""Run 127 (main session, read-only): the second print for the records brief — the full _note of the records texts, the checkpoint's
priority span, the totals of the «Lịch» row, the reader's chars line, the red log's result line."""
import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1])
repo = W / "main"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")


lines = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
texts = json.loads((W / "tmp" / "r127-texts.json").read_text(encoding="utf-8"))
print("=== _note of r127-texts.json")
print(texts["_note"])
print("=== every placeholder of every text")
ph = {}
for key, value in texts.items():
    if key == "_note":
        continue
    names = sorted(set(re.findall(r"\{([A-Z0-9_]+)\}", value)))
    ph[key] = names
    print(f"  {key} ({len(value)} chars): {names}")
print("=== L39 Việc ưu tiên span")
line = lines[38]
j = line.find("Việc ưu tiên:")
print(line[j: j + 700])
print("=== L39 head (first 500)")
print(line[:500])
print("=== L18 totals (around 'Một trăm hai mươi sáu')")
line = lines[17]
for m in re.finditer("Một trăm hai mươi sáu", line):
    print(line[max(0, m.start() - 300): m.start() + 500])
    print("  ...")
print("L18 chars", len(lines[17]), "L17 chars", len(lines[16]), "L39 chars", len(lines[38]))
print("=== reader lines with chars / CR / LF")
read = (W / "tmp" / "agent-127-read.txt").read_text(encoding="utf-8", errors="replace")
for ln in read.split("\n"):
    if re.search(r"\bCR\b|\bLF\b|chars excluding|content chars", ln):
        print("  ", ln.strip()[:700])
print("=== red log")
red = (W / "tmp" / "r127-journey-red.log").read_text(encoding="utf-8", errors="replace").split("\n")
print("  lines", len(red))
for ln in red:
    if re.search(r"\d+ (failed|passed)|^E   Actual value|^tree |pytest exit", ln):
        print("  ", ln[:260])
print("=== r126.py reader regexes (lines mentioning LINES READ / chars)")
src = (W / "tmp" / "r126.py").read_text(encoding="utf-8").split("\n")
for i, ln in enumerate(src):
    if "LINES READ" in ln or "CR and" in ln or "content chars" in ln or "No owner request" in ln:
        print(f"  r126.py:{i + 1}: {ln.strip()[:300]}")

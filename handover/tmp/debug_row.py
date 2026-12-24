"""Debug helper: why a ledger row is not found verbatim in the HEAD blob. Usage: debug_row.py <repo>"""

import difflib
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
name = "docs/AMC-AUTO-DEV-LEDGER.md"
old = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout.decode("utf-8")
with open(repo / name, newline="") as handle:
    new = handle.read()
prefix = "| AD-42 |"
old_line = next(line for line in old.split("\n") if line.startswith(prefix))
new_line = next(line for line in new.split("\r\n") if line.startswith(prefix))
print("same:", old_line == new_line, "| in old:", new_line in old, "| lens", len(old_line), len(new_line))
for i, (a, b) in enumerate(zip(old_line, new_line)):
    if a != b:
        print("first difference at", i, repr(old_line[i - 20:i + 20]), "|", repr(new_line[i - 20:i + 20]))
        break
print("old count of CR in blob:", old.count("\r"), "| git eol attr:", subprocess.run(["git", "-C", str(repo), "ls-files", "--eol", name], capture_output=True, text=True).stdout.strip())
print("similarity:", round(difflib.SequenceMatcher(None, old_line, new_line).ratio(), 4))

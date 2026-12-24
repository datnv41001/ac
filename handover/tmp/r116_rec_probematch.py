"""r116 helper: locate the doubled word pair the readdelta flagged in the Việc kế row (read-only)."""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
text = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
vk = next(r for r in text.split("\n") if r.startswith("| Việc kế |"))
for m in re.finditer(r"\b(\S+(?: \S+)?)\s+\1\b", vk, re.I):
    print(repr(vk[max(0, m.start() - 60):m.end() + 60]))

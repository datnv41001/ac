"""Run 129 (main session, read-only): the passages of the three documents of AD-59 that speak of the item's state.
Prints, for each line holding a needle, the line number and a window of characters around every hit.
Usage: r129m_doclines.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
NEEDLES = ["AD-59", "SAA-05", "chưa đóng", "đang làm", "đang đóng", "chưa chạy lại", "lượt đóng", "BILLING-OPERATIONS"]
for name in ("BILLING-OPERATIONS.md", "IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md"):
    raw = (repo / "docs" / name).read_bytes()
    eol = "CRLF" if b"\r\n" in raw else "LF"
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    print(f"=== {name}: {len(lines)} lines, eol {eol}")
    for number, line in enumerate(lines, 1):
        hits = [(m.start(), needle) for needle in NEEDLES for m in re.finditer(re.escape(needle), line)]
        if not hits:
            continue
        print(f"L{number} ({len(line)} chars): {len(hits)} hit(s)")
        shown = []
        for position, needle in sorted(hits):
            if any(abs(position - p) < 160 for p in shown):
                continue
            shown.append(position)
            print(f"   @{position} «{needle}»: …{line[max(0, position - 150):position + 230]}…")

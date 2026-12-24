"""Report the shape of the markdown tables: rows, pipe endings, line endings, placeholders.

Usage: doc_shape_check.py <repo> <file> [<file> ...]
"""

import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z_0-9]*(\[[^\]]*\])?(:[^}]*)?\}")


def shape(text):
    rows = [line for line in text.split("\n") if line.startswith("|")]
    return {
        "rows": len(rows),
        "unterminated": sum(line.rstrip("\r").rstrip().endswith("|") is False for line in rows),
        "cr": text.count("\r"),
        "placeholders": len(PLACEHOLDER.findall(text)),
    }


for name in sys.argv[2:]:
    with open(repo / name, newline="") as handle:
        now = handle.read()
    head = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout
    with_head = head.decode("utf-8")
    before, after = shape(with_head), shape(now)
    print(name, "HEAD", before, "now", after)
    live = [line for line in now.split("\n") if line.startswith("|") and not line.rstrip("\r").rstrip().endswith("|")]
    for line in live[:5]:
        print("  UNTERMINATED:", line[:160])
    hits = PLACEHOLDER.findall(now)
    for line in now.split("\n"):
        if PLACEHOLDER.search(line):
            print("  PLACEHOLDER:", PLACEHOLDER.search(line).group(0), "in:", line[:120])
    # A cell count that differs from the header marks a broken table row.
    for marker in ("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |",):
        lines = now.split("\n")
        index = next((i for i, line in enumerate(lines) if line.rstrip("\r") == marker), None)
        if index is not None:
            cells = now.split("\n")[index + 2].count(" | ") + 1
            print("  new A row cells:", cells)

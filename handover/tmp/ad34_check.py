"""Check the benchmark design document of AD-34 against the repository. Read-only.

Usage: ad34_check.py <repo>
1. The 21 criteria named in part H of the Master Instructions appear in the design table verbatim, in the same order.
2. Every backticked path of the design document exists in the repository.
3. Every table row of the design document ends with its closing pipe.
"""

import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
DOC = repo / "docs" / "AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md"


def criteria():
    text = (repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md").read_text(encoding="utf-8")
    line = next(line for line in text.splitlines() if line.startswith("Mỗi vai trò được đánh giá theo 21 tiêu chí"))
    names = [name.strip() for name in line.split("Benchmark:", 1)[1].split(". Kiểm kê", 1)[0].split(";")]
    assert len(names) == 21 and line.count("21 tiêu chí") == 1, names
    return names


expected = criteria()
doc = DOC.read_text(encoding="utf-8")
rows = [line for line in doc.splitlines() if re.match(r"^\| \d+\. ", line)]
found = [re.match(r"^\| \d+\. (.+?) \|", line).group(1).strip() for line in rows]
assert found == expected, [(i, a, b) for i, (a, b) in enumerate(zip(found, expected)) if a != b] or (len(found), len(expected))
bad_rows = [line[:80] for line in doc.splitlines() if line.startswith("|") and not line.endswith("|")]
assert not bad_rows, bad_rows
cells = {len(line.strip("|").split("|")) for line in rows}
missing = []
for token in sorted(set(re.findall(r"`([^`\n]+)`", doc))):
    if any(mark in token for mark in ("*", "<", ">", "$", "…", " ")) or not (("/" in token) or token.endswith((".md", ".py", ".json", ".yml"))):
        continue  # commands, globs and placeholders are not paths
    path = token.split("#", 1)[0]
    if (repo / path).exists() or (repo / "docs" / path).exists():
        continue
    missing.append(token)
print("criteria rows:", len(rows), "| cells per row:", sorted(cells), "| table rows without closing pipe:", len(bad_rows))
print("backticked paths checked:", len(set(re.findall(r"`([^`\n]+)`", doc))), "| missing:", missing)
assert not missing and cells == {5}, (missing, cells)
print("AD-34 design document: OK")

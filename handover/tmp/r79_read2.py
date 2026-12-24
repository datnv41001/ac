"""Run 79: every line of the threat model and of the matrix that speaks of webhooks, row 5 or AD-56, and the two reading tests
in full — the places that go stale when AD-56 closes.
Usage: r79_read2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def show(title, rows, limit):
    lines.append(f"===== {title} ({len(rows)} lines)")
    lines.extend(f"{n}\t{row[:limit]}" for n, row in rows)


def file_rows(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


tm = file_rows(repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md")
show("THREAT MODEL: headings", [(n, row) for n, row in enumerate(tm, 1) if row.startswith("#")], 200)
show("THREAT MODEL: lines naming webhook, AD-56 or row 5",
     [(n, row) for n, row in enumerate(tm, 1)
      if re.search(r"webhook|AD-56|^\| 5 \|", row, re.I)], 2000)
mx = file_rows(repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
show("MATRIX: headings", [(n, row) for n, row in enumerate(mx, 1) if row.startswith("#")], 200)
show("MATRIX: lines outside lines 9-18 naming webhook, AD-56 or «dòng 5»",
     [(n, row) for n, row in enumerate(mx, 1)
      if not 9 <= n <= 18 and re.search(r"webhook|AD-56|dòng 5", row, re.I)], 500)
show("tests/test_threat_model_stage3.py (whole file)", list(enumerate(file_rows(repo / "tests" / "test_threat_model_stage3.py"), 1)), 500)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written")

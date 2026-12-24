"""Run 79: the sources of the closing work in one UTF-8 file for reading — the model of the module document, the mandatory-rows
table of the negative-test matrix and its row 5, the reading test of the matrix, the writer script of the matrix, the last closed
sheet of archive part E (head and the result and challenge parts), and the ledger rows that name AD-56 outside section 8.
Usage: r79_read.py <repo> <W> <out>"""
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []


def show(title, rows, limit=600):
    lines.append(f"===== {title} ({len(rows)} lines)")
    lines.extend(f"{n}\t{row[:limit]}" for n, row in rows)


def file_rows(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


pr = file_rows(repo / "docs" / "PR16-ONBOARDING.md")
show("docs/PR16-ONBOARDING.md (whole file)", list(enumerate(pr, 1)), 900)
mx = file_rows(repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
heads = [(n, row) for n, row in enumerate(mx, 1) if row.startswith("#")]
lines.append(f"===== MATRIX headings: {heads}")
lines.append(f"===== MATRIX rows mentioning 'dòng 5' or starting with '| 5': " + str([(n, row[:80]) for n, row in enumerate(mx, 1) if row.startswith("| 5 ") or "dòng 5" in row.lower()][:12]))
first_table = next(n for n, row in enumerate(mx) if row.startswith("|---"))
show("MATRIX from the first table to the line before the first heading after it", [(n + 1, mx[n]) for n in range(max(0, first_table - 4), next(h[0] - 1 for h in heads if h[0] - 1 > first_table))], 700)
ad19 = next((n for n, row in enumerate(mx) if row.startswith("#") and "AD-19" in row), None)
show("MATRIX section «Dòng thêm bởi AD-19» (first 8 rows)", [(n + 1, mx[n]) for n in range(ad19, min(ad19 + 11, len(mx)))] if ad19 is not None else [], 700)
tt = file_rows(repo / "tests" / "test_threat_model_stage3.py")
show("tests/test_threat_model_stage3.py (whole file)", list(enumerate(tt, 1)), 400)
wr = file_rows(W / "tmp" / "r60_matrix.py")
show("$W/tmp/r60_matrix.py (whole file)", list(enumerate(wr, 1)), 400)
ar = file_rows(repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md")
e = [n for n, row in enumerate(ar) if row.startswith("## E.")]
sheets = [n for n, row in enumerate(ar) if row.startswith("### AD-")]
last = sheets[-1]
nxt = next((n for n in range(last + 1, len(ar)) if ar[n].startswith("### ") or ar[n].startswith("## ")), len(ar))
block = ar[last:nxt]
lines.append(f"===== ARCHIVE part E: heading at {e[0] + 1 if e else None}; sheets at {[n + 1 for n in sheets]}; the last sheet {block[0][:90]} has {len(block)} lines")
show("ARCHIVE part E, the last closed sheet: its first 8 lines and every line that starts a result or challenge part",
     [(last + 1 + n, row) for n, row in enumerate(block) if n < 8 or not row.startswith("| ")][:40], 500)
show("ARCHIVE part E, the last closed sheet: lines after its table", [(last + 1 + n, row) for n, row in enumerate(block) if n > 8 and not re.match(r"^\| \d+\. ", row)][:30], 1400)
L = file_rows(repo / "docs" / "AMC-AUTO-DEV-LEDGER.md")
show("LEDGER rows outside the sheet of AD-56 that name AD-56 or dòng 5", [(n, row) for n, row in enumerate(L, 1) if ("AD-56" in row or "dòng 5" in row) and not re.match(r"^\| \d+\. ", row)][:30], 700)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", len(lines) and sum(len(x) for x in lines), "chars")

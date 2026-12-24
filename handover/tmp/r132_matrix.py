"""Run 132: append the TWO matrix rows of part two of AD-61 (the lines of the main session's
W/tmp/r132-matrix-row.txt that start with a pipe; a prose preamble is NOT copied) under
«## Dòng thêm bởi AD-19» of docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md, right after the last existing row of that section
and before the blank line and «## Kiểm lại». The file is CRLF throughout: the rows are inserted byte for byte with CRLF,
everything that was there stays byte for byte. {COMMIT} in every row is replaced by the short hash of the item commit of this
run (an argument, never typed in a text). Each row is checked the way the reader of the matrix
(tests/test_threat_model_stage3.py) checks it at every default-suite run: it starts with «| 132 |», carries 7 pipes (7 cells),
names ONE test of ONE of the four module files with a function that exists in the repo, the SQLite cell is «đạt» or «bỏ qua»,
the lab cell is «đạt»; the requirement cell is «8 (T-06, phần hai)» (the matrix maps the audit listing of AD-05 to line 8).
Nothing is written with --dry.
Usage: r132_matrix.py <repo> <row file> <item commit short> [--dry]"""
import re
import sys
from pathlib import Path

repo, rowfile, commit = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
DRY = "--dry" in sys.argv[4:]
assert re.fullmatch(r"[0-9a-f]{7}", commit), commit
MODULE_FILES = ("tests/test_support_desk.py", "tests/test_commercial.py", "tests/test_billing.py", "tests/test_influence.py")  # MODULE_TESTS of the reader
REQUIREMENT = "8 (T-06, phần hai)"
MATRIX = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = MATRIX.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n") and raw.count(b"\r\n") > 0 and raw.endswith(b"\r\n"), \
    (raw.count(b"\r\n"), raw.count(b"\n"))  # CRLF throughout, last byte a LF
L = raw.decode("utf-8").split("\r\n")
sec = [i for i, ln in enumerate(L) if ln.startswith("## Dòng thêm bởi AD-19")]
assert len(sec) == 1, sec
i0 = sec[0]
j = i0 + 1
while j < len(L) and not L[j].startswith("## "):
    j += 1
assert L[j].startswith("## Kiểm lại") and L[j - 1] == "", (L[j][:40], L[j - 1][:40])
assert not any(L[k].startswith("| 132 |") for k in range(i0, j)), "the section already holds a row of run 132: the rows must close exactly once"
lastrow = max(k for k in range(i0, j) if L[k].startswith("| "))
assert L[lastrow].startswith("| 131 | `45abeb3` | 3 (T-03, phần một) |"), L[lastrow][:70]  # the rows of run 131 are the last ones: the new rows follow them
ROWS = [ln for ln in rowfile.read_text(encoding="utf-8").splitlines() if ln.startswith("| ")]
assert len(ROWS) == 2, len(ROWS)
cited = []
for k, row in enumerate(ROWS):
    assert "{COMMIT}" in row, f"row {k + 1} carries no {{COMMIT}}"
    row = row.replace("{COMMIT}", commit)
    cells = [cell.strip() for cell in row[1:-1].split(" | ")]
    assert row.startswith(f"| 132 | `{commit}` |") and row.endswith(" |") and len(cells) == 7 and "||" not in row, row[:80]
    run, commits, line_no, test, sqlite, lab, checked = cells
    assert run == "132" and commits == f"`{commit}`" and line_no == REQUIREMENT and sqlite in ("đạt", "bỏ qua") and lab == "đạt" and checked, cells[:6]
    found = re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", test)
    assert len(found) == 1 and test == f"`{found[0][0]}::{found[0][1]}`", test[:80]
    path, func = found[0]
    assert path in MODULE_FILES, path  # the reader of the matrix refuses any other file
    body = (repo / path).read_text(encoding="utf-8")
    assert re.search(rf"^def {func}\(", body, re.M), f"{path} has no function {func}"
    cited.append(func)
    ROWS[k] = row
assert len(set(cited)) == 2, cited  # one row per new test
new = L[:lastrow + 1] + ROWS + L[lastrow + 1:]
assert len(new) == len(L) + 2
assert "\n" not in "".join(ROWS)
if DRY:
    print(f"dry run: 2 rows after the section row of line {lastrow + 1}; nothing written")
    for row in ROWS:
        print(row[:160])
    sys.exit(0)
MATRIX.write_bytes("\r\n".join(new).encode("utf-8"))
check = MATRIX.read_bytes()
assert check.count(b"\r\n") == check.count(b"\n") and check.endswith(b"\r\n")
print(f"matrix written: 2 rows appended after the line {lastrow + 1} of the section «Dòng thêm bởi AD-19», commit {commit}, CRLF kept")

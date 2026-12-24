"""Run 131 (records agent): append the THREE matrix rows of part one of AD-61 (the lines of the tests agent's
W/tmp/r131-matrix-row.txt that start with a pipe; lines 1-2 are a prose preamble and are NOT copied) under
«## Dòng thêm bởi AD-19» of docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md, right after the last existing row of that section
and before the blank line and «## Kiểm lại». The file is CRLF throughout (255 CRLF line ends, 0 bare LF, last byte a LF):
the rows are inserted byte for byte with CRLF, everything that was there stays byte for byte. {COMMIT} in every row is
replaced by the short hash of the item commit of this run (an argument, never typed in a text). Each row is checked: it
starts with «| 131 |», carries 8 pipes (7 cells), names one test of the three item files with a function that exists in
the repo. Nothing is written with --dry.
Usage: r131_matrix.py <repo> <row file> <item commit short> [--dry]"""
import re
import sys
from pathlib import Path

repo, rowfile, commit = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
DRY = "--dry" in sys.argv[4:]
assert re.fullmatch(r"[0-9a-f]{7}", commit), commit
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
lastrow = max(k for k in range(i0, j) if L[k].startswith("| "))
ROWS = [ln for ln in rowfile.read_text(encoding="utf-8").splitlines() if ln.startswith("| ")]
assert len(ROWS) == 3, len(ROWS)
for k, row in enumerate(ROWS):
    assert "{COMMIT}" in row, f"row {k + 1} carries no {{COMMIT}}"
    row = row.replace("{COMMIT}", commit)
    assert row.startswith(f"| 131 | `{commit}` |") and row.count("|") == 8 and row.endswith("|") and "||" not in row, row[:80]
    test = re.search(r"\| `([^`]+)::([A-Za-z_0-9]+)` \|", row)
    assert test, row[:120]
    path, func = test.group(1), test.group(2)
    assert path in ("tests/test_commercial.py", "tests/test_influence.py", "tests/test_support_desk.py"), path
    body = (repo / path).read_text(encoding="utf-8")
    assert re.search(rf"^def {func}\(", body, re.M), f"{path} has no function {func}"
    ROWS[k] = row
new = L[:lastrow + 1] + ROWS + L[lastrow + 1:]
assert len(new) == len(L) + 3
assert "\n" not in "".join(ROWS)
if DRY:
    print(f"dry run: 3 rows after the section row of line {lastrow + 1}; nothing written")
    for row in ROWS:
        print(row[:160])
    sys.exit(0)
MATRIX.write_bytes("\r\n".join(new).encode("utf-8"))
check = MATRIX.read_bytes()
assert check.count(b"\r\n") == check.count(b"\n") and check.endswith(b"\r\n")
print(f"matrix written: 3 rows appended after the line {lastrow + 1} of the section «Dòng thêm bởi AD-19», commit {commit}, CRLF kept")

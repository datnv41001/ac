"""Run 131 (main session): repair of tmp/r131_c.sh after the own rehearsal (green-item attempt 3, 16:01:47): the write stage
wrote the three matrix rows FIRST and then started the closing tool, whose own assertion demands a clean tree — under the lock
the write would have stopped right after touching the matrix (C12). New order in the write stage: the closing write (it starts
from the clean tree), THEN the matrix rows (they cite the item commit = HEAD), then the dupe check, the doc shape of the four
documents, the guard, the commit. The dry stage now checks the matrix rows with --dry (item shape) and that nothing was written.
Usage: r131m_fix_c.py <tmp dir>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_c.sh"
raw = path.read_bytes()
CRLF = b"\r\n" in raw
text = raw.decode("utf-8").replace("\r\n", "\n")
OLD_MATRIX = ('# ---- with WRITE=1: the matrix rows first (item shape only), then the real write\n'
              'if [ "$HAS_ITEM" = "1" ]; then\n'
              '  CODE7="$(git rev-parse --short HEAD)"\n'
              '  "$PY" -X utf8 "$MT/r131_matrix.py" "$RM" "$MT/r131-matrix-row.txt" "$CODE7" || { echo "MATRIX ROWS FAILED"; exit 1; }\n'
              'else\n'
              '  [ -z "$(git status --porcelain)" ] || { echo "THE NO-ITEM SHAPE MUST NOT TOUCH THE MATRIX"; exit 1; }\n'
              'fi\n')
NEW_HEAD = '# ---- with WRITE=1: the real write first (the closing starts from the clean tree it asserts)\n'
OLD_WRITE_END = ('grep -q "^written$" "$L/$LB-write.out" || { echo "THE WRITE DID NOT COMPLETE"; tail -4 "$L/$LB-write.out" | cut -c1-200; exit 1; }\n')
NEW_WRITE_END = OLD_WRITE_END + (
    '# ---- then the matrix rows (item shape only): they cite the item commit = HEAD; a stop here leaves the three record documents modified and uncommitted\n'
    'if [ "$HAS_ITEM" = "1" ]; then\n'
    '  "$PY" -X utf8 "$MT/r131_matrix.py" "$RM" "$MT/r131-matrix-row.txt" "$(git rev-parse --short HEAD)" || { echo "MATRIX ROWS FAILED (the three record documents stand modified and uncommitted: restore them with git checkout before any release)"; exit 1; }\n'
    'else\n'
    '  [ -z "$(git status --porcelain -- docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md)" ] || { echo "THE NO-ITEM SHAPE MUST NOT TOUCH THE MATRIX"; exit 1; }\n'
    'fi\n')
OLD_DRY_END = ('  [ -z "$(git status --porcelain)" ] || { echo "THE DRY RUN WROTE SOMETHING"; git status --short; exit 1; }\n')
NEW_DRY_END = OLD_DRY_END + (
    'if [ "$HAS_ITEM" = "1" ]; then\n'
    '  "$PY" -X utf8 "$MT/r131_matrix.py" "$RM" "$MT/r131-matrix-row.txt" "$(git rev-parse --short HEAD)" --dry || { echo "MATRIX ROWS (DRY) FAILED"; exit 1; }\n'
    '  [ -z "$(git status --porcelain)" ] || { echo "THE MATRIX DRY RUN WROTE SOMETHING"; git status --short; exit 1; }\n'
    'fi\n')
for old in (OLD_MATRIX, OLD_WRITE_END, OLD_DRY_END):
    assert text.count(old) == 1, (text.count(old), old[:70])
assert text.index(OLD_MATRIX) < text.index(OLD_WRITE_END)
text = text.replace(OLD_MATRIX, NEW_HEAD).replace(OLD_WRITE_END, NEW_WRITE_END).replace(OLD_DRY_END, NEW_DRY_END)
path.write_bytes(text.replace("\n", "\r\n").encode("utf-8") if CRLF else text.encode("utf-8"))
print(f"r131_c.sh repaired: {len(text.splitlines())} lines (CRLF={CRLF})")

"""The guard accepts any subset of the four documents the loop may change, as long as the ledger and the archive are among them."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "run_guard.py"
text = open(path, encoding="utf-8", newline="").read()
old = "assert sorted(changed) in (sorted([LEDGER, ARCHIVE]), sorted([LEDGER, ARCHIVE, LESSONS]), sorted([LEDGER, ARCHIVE, PACKAGES])), changed"
assert text.count(old) == 1, text.count(old)
new = 'MATRIX = "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"  # the negative test matrix changes with AD-05\n' \
      "assert LEDGER in changed and ARCHIVE in changed and set(changed) <= {LEDGER, ARCHIVE, LESSONS, PACKAGES, MATRIX}, changed"
open(path, "w", encoding="utf-8", newline="").write(text.replace(old, new))
print("patched run_guard.py")

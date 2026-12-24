"""Apply the two wording fixes of the AD-03 ledger script to the already written documents. EOL is preserved.

Usage: ad03_patch.py <repo>
"""

import sys
from pathlib import Path

REPO = Path(sys.argv[1])
EDITS = {
    "docs/AMC-AUTO-DEV-LEDGER.md": [("`app/` Lượt AD-03 lúc 14:07: không gọi mô hình", "`app/`. Lượt AD-03 lúc 14:07: không gọi mô hình")],
    "docs/AMC-AUTO-DEV-ARCHIVE.md": [("đến lúc 14:17, 14:17, 14:19 gặp khóa", "đến lúc 14:17:21, 14:17:54, 14:19:21 gặp khóa")],
}
for name, pairs in EDITS.items():
    path = REPO / name
    with open(path, newline="") as handle:
        text = handle.read()
    for old, new in pairs:
        assert text.count(old) == 1, (name, old, text.count(old))
        text = text.replace(old, new)
    with open(path, "w", newline="") as handle:
        handle.write(text)
    print("patched", name, len(pairs))

"""Wording only: the run-status defect was recorded at 19:37, a few minutes after it was first met. Usage: ad25_fix5.py <repo>"""

import sys
from pathlib import Path

path = Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md"
with open(path, newline="") as handle:
    text = handle.read()
for old, new in (
    ("Phát hiện lúc 19:37 ngày 11/12/2026 khi nhả khóa của lượt AD-25", "Ghi nhận lúc 19:37 ngày 11/12/2026, vài phút sau khi gặp lần đầu khi nhả khóa của lượt AD-25"),
    ("(phát hiện 19:37 ngày 11/12/2026, tái hiện được,", "(ghi nhận 19:37 ngày 11/12/2026, vài phút sau khi gặp lần đầu; tái hiện được,"),
):
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)
with open(path, "w", newline="") as handle:
    handle.write(text)
print("wording fixed")

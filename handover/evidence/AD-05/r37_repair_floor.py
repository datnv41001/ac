"""Restore the standard closing sentence of the section 0 test-floor row; the closing tool uses it as the end anchor of the floor block."""
import sys
from pathlib import Path

path = Path(sys.argv[1])
with open(path, encoding="utf-8", newline="") as handle:
    text = handle.read()
old = "(lý do ở trường 11 của phiếu AD-05), đo riêng trên lab (1 đạt)."
new = old + " Lý do ghi ở trường 11 của phiếu AD-05."
assert text.count(old) == 1, text.count(old)
with open(path, "w", encoding="utf-8", newline="") as handle:
    handle.write(text.replace(old, new))
print("floor row repaired")

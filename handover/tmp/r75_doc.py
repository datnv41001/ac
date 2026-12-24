"""Run 75, AD-19: the two gap rows of the threat model that pointed at the item itself (T-03, T-06) now point at the item opened for the
missing tests (AD-61). Three exact replacements on the bytes of the file (LF line endings, as the file has them); nothing else changes.
Usage: r75_doc.py <repo> <new item code> [--dry]"""
import sys
from pathlib import Path

repo, NEW = Path(sys.argv[1]), sys.argv[2]
DRY = "--dry" in sys.argv[3:]
DOC = repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md"
assert len(NEW) == 5 and NEW.startswith("AD-"), NEW
raw = DOC.read_bytes()
assert b"\r" not in raw, "the threat model uses LF line endings"
text = raw.decode("utf-8")
PAIRS = [("| AD-19 · trung bình |", f"| {NEW} · trung bình |"), ("| AD-19 · thấp |", f"| {NEW} · thấp |"), ("(AD-19, chỗ thiếu T-06 ở mục 7)", f"({NEW}, chỗ thiếu T-06 ở mục 7)")]
for old, new in PAIRS:
    assert text.count(old) == 1, (old, text.count(old))
for old, new in PAIRS:
    text = text.replace(old, new)
assert f"`{NEW}`" not in text and text.count("AD-19") >= 3, "the document still names its own item in the other places"
print(f"replaced {len(PAIRS)} | bytes {len(raw)} -> {len(text.encode('utf-8'))} | {NEW} named {text.count(NEW)} times")
if not DRY:
    DOC.write_bytes(text.encode("utf-8"))
    print("written")

"""Restore the right row prefix of section 12 in the run-64 closing script (a hand-typed escape had turned «Kế» into «Kệ»)."""
import sys
from pathlib import Path

path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")
wrong, right = 'c.tail("| Kệ tiếp |"', 'c.tail("| Kế tiếp |"'
assert text.count(wrong) == 1, text.count(wrong)
text = text.replace(wrong, right)
path.write_bytes(text.encode("utf-8"))
print("restored | wrong prefixes left:", text.count("Kệ tiếp"))

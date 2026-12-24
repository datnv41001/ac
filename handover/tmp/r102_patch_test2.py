"""Run 102: the fee constants of the agreement journey took the names FEE, FEE2, FEE3, which the journey of part one already uses
(its first assertion then read 20000000 for «20 triệu»). They are renamed inside the third journey only.
Usage: r102_patch_test2.py <tests/browser_influence_execution.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text
old = 'FEE, FEE2, FEE3 = "20000000", "18000000", "15000000"\n'
assert text.count(old) == 1
text = text.replace(old, 'LINE_FEE, LINE_FEE2, LINE_FEE3 = "20000000", "18000000", "15000000"\n')
marker = "def test_staff_record_an_agreement_line_and_the_client_approves_the_revision_they_read"
assert text.count(marker) == 1
head, tail = text.split(marker)
assert not re.search(r"\bLINE_FEE", tail)
tail, n = re.subn(r"\bFEE([23])?\b", lambda m: "LINE_FEE" + (m.group(1) or ""), tail)
assert n == 8 and tail.count("LINE_FEE") == 8, (n, tail.count("LINE_FEE"))
assert 'FEE, OTHER_FEE = "20 triệu", "25 triệu"' in head and 'LINE_FEE, LINE_FEE2, LINE_FEE3 = "20000000", "18000000", "15000000"' in head
text = head + marker + tail
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("patched: constant line and", n, "uses inside the third journey")

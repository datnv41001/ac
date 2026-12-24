"""Run 77: patch of the spot check only — the number of test functions is read from field 11 of the committed sheet, not from a
key the facts file never held.
Usage: r77_patch3.py <r77_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
OLD = 'len(re.findall(r"^def test_", tests, re.M)) == FACTS["tests_file"]'
NEW = 'len(re.findall(r"^def test_", tests, re.M)) == int(re.search(r"`tests/test_webhooks.py` có (\\d+) hàm", fields[11]).group(1))'
assert text.count(OLD) == 1, text.count(OLD)
text = text.replace(OLD, NEW).replace('check("the test file has the five functions and the module its constants",', 'check("the test file has as many functions as field 11 of the sheet says, and the module and its migration carry the system actor",')
path.write_text(text, encoding="utf-8")
print("patched", path.name)

"""Run 105: the journey of part four read the deadline in a format typed from memory; the page writes dates as «09:30 20/12/26»
(the format of every other block), so the expectation takes that format. Counted substitution; the file keeps its line endings.
Usage: r105_patch_test2.py <tests/browser_influence_execution.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
old = '            assert re.search(r"Hạn: 20/12/2026,? 09:30", first.inner_text()), first.inner_text()\n'
new = ('            /* The deadline reads in the time zone of the browser, in the date format of every block of the page. */\n'
       '            expect(first).to_contain_text("Người phụ trách: Tôi · Hạn: 09:30 20/12/26")\n').replace("/*", "#").replace(" */", "")
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("journey expectation of the deadline corrected")

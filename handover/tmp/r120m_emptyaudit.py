"""Run 120 (main session): the first step of the third journey audits the page too, so the subscribe form with its new trial
field is checked at three widths, light and dark (before: only the states after subscribing were audited). Keeps CRLF.
Usage: r120m_emptyaudit.py <file>"""
import sys
from pathlib import Path
path = Path(sys.argv[1])
raw = path.read_bytes()
text = raw.decode("utf-8").replace("\r\n", "\n")
old = ('            expect(desk.locator("#billing-preview")).to_be_hidden()\n'
       '            expect(desk.locator("#billing-credits")).to_be_hidden()\n')
assert text.count(old) == 1, text.count(old)
new = old + '            # The subscribe form with its trial field is audited too: three widths, light and dark.\n            audit(manager, "balance-empty")\n'
path.write_bytes(text.replace(old, new).replace("\n", "\r\n").encode("utf-8"))
print("audit of the empty page added")

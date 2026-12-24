"""Run 101: (1) the new assertion about the two blocks of the panel sat before the panel was opened (a fault of the test, run 3);
it moves after the first assertion that waits for the panel. (2) The page reads the two lists one after the other: no pair of
parallel requests is added to a page whose database is one file.
Usage: r101_patch3.py <tests/browser_influence_execution.py> <influence-desk.js>"""
import sys
from pathlib import Path

test, js = Path(sys.argv[1]), Path(sys.argv[2])
text = test.read_bytes().decode("utf-8")
assert chr(13) not in text
H3 = '            expect(card.locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo"])\n'
WAIT = '            expect(panel(worker)).to_contain_text("Chưa có ứng viên nào.")\n'
assert text.count(H3) == 1 and text.count(WAIT) == 1
at_open, at_wait = text.index(H3), text.index(WAIT)
assert at_open < text.index("            open_panel(worker)\n") < at_wait, "the assertion is expected before the panel is opened"
text = text.replace(H3, "", 1).replace(WAIT, WAIT + H3, 1)
test.write_bytes(text.encode("utf-8"))
page = js.read_bytes().decode("utf-8")
old = "      const [found, written]=await Promise.all([api(base+'/prospects'), api(base+'/drafts')]);\n"
assert page.count(old) == 1
page = page.replace(old, "      const found=await api(base+'/prospects'), written=await api(base+'/drafts');\n")
js.write_bytes(page.encode("utf-8"))
print("patched: assertion moved after the wait; the two lists are read one after the other")

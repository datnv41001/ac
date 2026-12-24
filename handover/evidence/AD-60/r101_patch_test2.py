"""Run 101: the shared helpers of the journey file take the local API origin as a parameter (the first red run stopped on a
NameError of the refactor, not on the page). Usage: r101_patch_test2.py <tests/browser_influence_execution.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)


sub("def tools(browser, problems, out, readings, title, tenant):", "def tools(browser, origin, problems, out, readings, title, tenant):")
sub('tools(browser, problems, out, readings, TITLE, owner["tenant"])', 'tools(browser, origin, problems, out, readings, TITLE, owner["tenant"])')
sub('tools(browser, problems, out, readings, DRAFT_BRIEF, owner["tenant"])', 'tools(browser, origin, problems, out, readings, DRAFT_BRIEF, owner["tenant"])')
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("patched: 3 swaps")

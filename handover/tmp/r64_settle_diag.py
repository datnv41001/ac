"""r64: make the settle step of the support desk journey report what animation is left when it times out."""
import sys
from pathlib import Path

path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:60], text.count(old))
    text = text.replace(old, new)


swap("from playwright.sync_api import expect, sync_playwright\n",
     "from playwright.sync_api import Error, expect, sync_playwright\n")
swap('''            def audit(page, card, stage, history):
''', '''            def settled(page):
                try:
                    page.wait_for_function("() => !document.getAnimations().length", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def audit(page, card, stage, history):
''')
swap('''                        page.wait_for_function("() => !document.getAnimations().length")
''', '''                        settled(page)
''')
path.write_bytes(text.encode("utf-8"))
print("patched")

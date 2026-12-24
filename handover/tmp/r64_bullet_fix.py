"""Conditions carry their number in the text, so the list drops the bullet (r64)."""
import sys
from pathlib import Path

css = Path(sys.argv[1]); text = css.read_text(encoding="utf-8")
old = ".support-card ul,.support-card ol{margin:0;padding-left:1.25rem}\n"
assert text.count(old) == 1
css.write_text(text.replace(old, ".support-card ul{margin:0;padding:0;list-style:none}\n.support-card ol{margin:0;padding-left:1.25rem}\n"), encoding="utf-8", newline="\n")

js = Path(sys.argv[2]); text = js.read_text(encoding="utf-8")
old = "      const items=node(article,'ul');\n"
assert text.count(old) == 1
js.write_text(text.replace(old, "      const items=node(article,'ul');items.setAttribute('role','list');\n"), encoding="utf-8", newline="\n")
print("fixed")

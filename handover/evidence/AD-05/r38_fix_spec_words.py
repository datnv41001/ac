"""Run 38: wording of the closing spec — no claim that the two routes are «small» (only the Studio group is known to need
the heavy `pool` fixture). Each replacement must be found exactly once.
Usage: r38_fix_spec_words.py <spec json> [--write]"""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
write = "--write" in sys.argv
spec = json.loads(path.read_text(encoding="utf-8"))
EDITS = [
    ("hai route nhỏ trước rồi nhóm nặng:", "hai route đứng riêng trước rồi nhóm sản xuất studio:"),
    ("bắt đầu bằng hai route nhỏ (`marketing/clarifications/propose`, `business-desk/<role>/decisions`) rồi nhóm sản xuất studio;",
     "bắt đầu bằng `marketing/clarifications/propose` và `business-desk/<role>/decisions`, rồi nhóm sản xuất studio;"),
    ("(hai route nhỏ `clarifications/propose` và `business-desk/<role>/decisions` trước, rồi năm thao tác sản xuất studio)",
     "(`clarifications/propose` và `business-desk/<role>/decisions` trước, rồi năm thao tác sản xuất studio)"),
]


def texts(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from texts(value)
    elif isinstance(node, str):
        yield node


before = list(texts(spec))
for old, new in EDITS:
    assert sum(text.count(old) for text in before) == 1, old
assert sum(text.count("route nhỏ") for text in before) == len(EDITS), "a «route nhỏ» the edits do not cover"
fixed = json.loads(json.dumps(spec, ensure_ascii=False))
for holder in (fixed["replace"], fixed["brief"]):
    for key, value in holder.items():
        for old, new in EDITS:
            holder[key] = holder[key].replace(old, new)
after = list(texts(fixed))
print("edits:", len(EDITS), "| «route nhỏ» left:", sum(text.count("route nhỏ") for text in after))
if write:
    path.write_text(json.dumps(fixed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
    print("written")
else:
    print("nothing written")

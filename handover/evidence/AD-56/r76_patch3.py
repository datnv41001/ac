"""Run 76: third patch, on the spot check only — four conditions that rested on typed assumptions instead of the files.
Usage: r76_patch3.py <r76_spotcheck.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
PAIRS = [
    ('and not A[dt + 8].startswith(f"| {DMY} | ")', "and not any(key in A[dt + 8] for key in keys)"),
    ('and not A[st + 5].startswith(f"| {DMY} | ")', "and not any(key in A[st + 5] for key in skeys)"),
    ('and shape.count("PLACEHOLDER") == 4', 'and re.findall(r"\'placeholders\': (\\d+)", shape)[0::2] == re.findall(r"\'placeholders\': (\\d+)", shape)[1::2]'),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)
PATTERN = re.compile(r'LEDGER\.index\("## 8\. [^"]+"\) < h\[0\] and LEDGER\.index\("### AD-35 "\) < h\[0\]')
assert len(PATTERN.findall(text)) == 1
text = PATTERN.sub('L.index("## 8. Phiếu hạng mục đang làm") < h[0] and next(n for n, line in enumerate(L) if line.startswith("### AD-35 ")) < h[0]', text)
assert text.count('L.index("## 8.') == 1 and text.count('enumerate(L) if line.startswith("### AD-35 ")') == 1
path.write_text(text, encoding="utf-8")
print("patched", path.name, len(PAIRS) + 1, "edits")

"""Run 118: read in the real preview before writing — the sentence «Ứng dụng báo lịch …» follows a semicolon at the end of the
agents text (since run 118's text ends with «; »), so its first letter is lower-case. One character.
Usage: r118_patch14.py <path of tmp/r118.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
old, new = 'f"Ứng dụng báo lịch `enabled` {EN}', 'f"ứng dụng báo lịch `enabled` {EN}'
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("r118.py patched: lower-case after the semicolon")

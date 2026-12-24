"""Run 109: put the short hash of the item commit into the closing script in place of the placeholder, then compile it.
Usage: r109_setcode.py <closing script> <short hash>"""
import py_compile
import sys
from pathlib import Path

script, code = Path(sys.argv[1]), sys.argv[2]
text = script.read_text(encoding="utf-8")
before = text.count("CODE105")
assert before >= 1 and "PREFIX, PREV, CODE" in text, before
script.write_text(text.replace("CODE105", code), encoding="utf-8", newline="")
py_compile.compile(str(script), doraise=True)
print(f"placeholder occurrences replaced: {before} | hash now in the script: {script.read_text(encoding='utf-8').count(code)} | COMPILED")

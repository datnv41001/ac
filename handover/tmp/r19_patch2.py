"""Allow a hyphen between the vendor and the version in model names (GPT-6.2)."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "run_close.py"
text = open(path, encoding="utf-8", newline="").read()
old = 'r"\\b(?:GPT|Gemini) ?\\d(?:\\.\\d)?\\b"'
assert text.count(old) == 1, text.count(old)
open(path, "w", encoding="utf-8", newline="").write(text.replace(old, 'r"\\b(?:GPT|Gemini)[- ]?\\d(?:\\.\\d+)?\\b"'))
print("patched run_close.py")

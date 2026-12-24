"""Run-19 patches by exact context: model version numbers are an allowed shape; no double space after the replaced sentence."""
import sys
from pathlib import Path

tmp = Path(sys.argv[1])


def patch(name, pairs):
    path = tmp / name
    text = open(path, encoding="utf-8", newline="").read()
    for old, new in pairs:
        assert text.count(old) == 1, (name, old[:60], text.count(old))
        text = text.replace(old, new)
    open(path, "w", encoding="utf-8", newline="").write(text)
    print("patched", name)


patch("run_close.py", [('r"\\bRTX A?\\d{4}\\b"]', 'r"\\bRTX A?\\d{4}\\b", r"\\b(?:GPT|Gemini) ?\\d(?:\\.\\d)?\\b"]')])
patch("r19.py", [('trang ghi giá khác từ {T[\'stop\']} ở một số model. ")', 'trang ghi giá khác từ {T[\'stop\']} ở một số model.")')])

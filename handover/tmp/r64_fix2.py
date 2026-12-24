"""Shorten the evidence sentence of the AD-06 brief (the five fields must grow by at most 1500 characters)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")
old = "({V['shots']} \u1ea3nh ch\u1ee5p th\u1ebb \u1edf ba giai \u0111o\u1ea1n, ba \u0111\u1ed9 r\u1ed9ng, hai n\u1ec1n v\u00e0 `browser-observations.json`, danh s\u00e1ch hash \u1edf `{C['manifest']}`)"
assert text.count(old) == 1, text.count(old)
new = "({V['shots']} \u1ea3nh ch\u1ee5p th\u1ebb \u1edf ba giai \u0111o\u1ea1n, ba \u0111\u1ed9 r\u1ed9ng, hai n\u1ec1n, c\u00f9ng `browser-observations.json`; danh s\u00e1ch hash \u1edf `{C['manifest']}`)"
path.write_bytes(text.replace(old, new).encode("utf-8")); print("patched", len(old), "->", len(new))

"""Run 115: save the reader's report from its first required line (the reader may write a preamble before «LINES READ»).
Usage: r115_reportcut.py <agent output file> <out>"""
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_text(encoding="utf-8")
assert raw.count("LINES READ:") == 1, raw.count("LINES READ:")
cut = raw[raw.index("LINES READ:"):]
assert cut.startswith("LINES READ: 475") and "NOTES FOR THE NEXT WRITER" in cut and "NUMBERS THAT LOOK WRONG" in cut
Path(sys.argv[2]).write_text(cut, encoding="utf-8", newline="\n")
print(f"report saved from «LINES READ:»: {len(raw)} -> {len(cut)} chars; preamble dropped: {raw[:raw.index('LINES READ:')][:80]!r}")

"""Run 111: save the reader's report from its first required line (the agent wrote one sentence of preamble before «LINES READ»)."""
import sys
from pathlib import Path
raw = Path(sys.argv[1]).read_text(encoding="utf-8")
cut = raw[raw.index("LINES READ:"):]
assert cut.startswith("LINES READ: 516") and "NOTES FOR THE NEXT WRITER" in cut and raw.count("LINES READ:") == 1
Path(sys.argv[2]).write_text(cut, encoding="utf-8", newline="\n")
print(f"report saved from «LINES READ:»: {len(raw)} -> {len(cut)} chars; preamble dropped: {raw[:raw.index('LINES READ:')]!r}")

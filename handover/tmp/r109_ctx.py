"""Print every occurrence of a needle in a UTF-8 file with a context window on each side (for anchors read before a dry run).
Usage: r109_ctx.py <file> <out> <before> <after> <needle> [<needle> ...]"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
before, after = int(sys.argv[3]), int(sys.argv[4])
out = []
for needle in sys.argv[5:]:
    starts, index = [], text.find(needle)
    while index != -1:
        starts.append(index)
        index = text.find(needle, index + 1)
    out.append(f"=== needle occurrences: {len(starts)} at {starts}")
    for start in starts:
        out.append("…" + text[max(0, start - before):start] + "【" + needle + "】" + text[start + len(needle):start + len(needle) + after] + "…")
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("occurrences:", [line for line in out if line.startswith("===")])

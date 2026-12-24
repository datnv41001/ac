# r123m_ctx.py — run 123 (main session): print every occurrence of a needle in a UTF-8 file with <before>/<after> CHARACTERS
# of context. Read-only. Usage: r123m_ctx.py <file> <needle> <before> <after> [<max hits>]
import sys
path, needle, before, after = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
limit = int(sys.argv[5]) if len(sys.argv) > 5 else 12
text = open(path, encoding="utf-8").read()
hits, i = [], text.find(needle)
while i >= 0 and len(hits) < limit:
    hits.append(i)
    i = text.find(needle, i + len(needle))
line = text.count("\n", 0, hits[0]) + 1 if hits else 0
print(f"hits shown {len(hits)} (first on line {line})")
for i in hits:
    print(f"--- …{text[max(0, i - before):i]}⟦{needle}⟧{text[i + len(needle):i + len(needle) + after]}…")

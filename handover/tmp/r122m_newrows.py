# r122m_newrows.py — run 122 (main session): print WHOLE new rows of a preview (the rows the dry run adds) by their prefixes,
# wrapped for proofreading. Usage: r122m_newrows.py <preview file> <out file> <prefix> [<prefix> ...]
import sys

text = open(sys.argv[1], encoding="utf-8").read()
out = []
for prefix in sys.argv[3:]:
    hits = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    out.append(f"##### {prefix} ({len(hits[0])} chars)\n{hits[0]}\n")
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out))
print("rows", len(out), "| chars", sum(len(x) for x in out))

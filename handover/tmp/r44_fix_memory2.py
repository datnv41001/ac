import ast, sys
from pathlib import Path
path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").split("\n")
hits = [i for i, row in enumerate(lines) if row.startswith('    print("written: state bullet at line"')]
assert len(hits) == 1, hits
lines[hits[0]] = '    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")'
text = "\n".join(lines)
ast.parse(text)
path.write_text(text, encoding="utf-8", newline="")
print("patched; syntax ok; release placeholder present:", "{{release}}" in text)

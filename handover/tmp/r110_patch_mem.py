import sys
from pathlib import Path
path = Path(sys.argv[1])
data = path.read_text(encoding="utf-8")
old = 'assert old.count("Review findings to carry:") == 1 and old.count("Owner decisions still open:") == 1\n'
new = old + 'PARTS = re.search(r"code of five parts \([^)]*\)", old).group(0)  # the five code commits copied from the state of run 109, never typed\nassert PARTS in text and "089d402" not in text, PARTS\n'
assert data.count(old) == 1, data.count(old)
path.write_text(data.replace(old, new), encoding="utf-8", newline="\n")
print("patched")

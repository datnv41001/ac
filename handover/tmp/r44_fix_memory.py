import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ("Usage: r44_memory.py <memory dir> <ledger close HH:MM> <HEAD commit> <records commit> <test commit> [--write]",
     "Usage: r44_memory.py <memory dir> <ledger close HH:MM> <HEAD commit> <records commit> <test commit> <release time HH:MM:SS> [--write]"),
    ("folder, close, head, records, test = (Path(sys.argv[1]), *sys.argv[2:6])", "folder, close, head, records, test, release = (Path(sys.argv[1]), *sys.argv[2:7])"),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="")
print("patched", len(pairs))

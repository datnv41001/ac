"""Run 118: patch of the agent's lab script (applied after the agent finished). The mutations run on the tree that holds the
item's test file UNCOMMITTED (the item commit follows part LAB), so the check after the mutations must expect exactly the item
files — the agent's script demanded a clean tree there and would have stopped the lock phase.
Usage: r118_patch2.py <path of tmp/r118_lab.sh>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ('mapfile -t TESTS < "$T/r118-item-tests.txt"\n',
     'mapfile -t TESTS < "$T/r118-item-tests.txt"\nmapfile -t FILES < "$T/r118-item-files.txt"\n'),
    ('[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE MUTATIONS"; git status --short; exit 1; }\n',
     r'''# the item's test file is uncommitted here by design (the item commit follows part LAB): the tree must hold exactly the item files
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "TREE CHANGED BY THE MUTATIONS"; git status --short; exit 1; }
'''),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
path.write_bytes(text.encode("utf-8"))
print("r118_lab.sh patched: the tree after the mutations must hold exactly the item files")

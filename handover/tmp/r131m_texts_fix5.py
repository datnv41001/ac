"""Run 131 (main session): fifth exact-match correction of the texts — {c.new_tests} is the number of newly COLLECTED test
items (6 = 3 passed + 3 skipped), not the number of new test functions (3, one per file); the closing facts of r131.py gain
new_functions (read from Git). The drafts and the final texts file get the same replacement so that no later `write` reverts it.
Usage: r131m_texts_fix5.py <tmp dir>"""
import hashlib
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
EDITS = [("{c.new_tests} hàm phép thử", "{c.new_functions} hàm phép thử")]
for name in ("r131m-texts-draft-2.json", "r131-texts.json"):
    path = T / name
    text = path.read_text(encoding="utf-8")
    for old, new in EDITS:
        n = text.count(old)
        assert n == 2, (name, n, old)  # the journal cell and the checkpoint notes (both live in draft-2 and in the final file)
        text = text.replace(old, new)
    assert "{c.new_tests}" not in text, name
    json.loads(text)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: 1 replacement; sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
for name in ("r131m-texts-draft.json", "r131m-texts-draft-3.json"):
    assert "{c.new_tests}" not in (T / name).read_text(encoding="utf-8"), name
tx = json.loads((T / "r131-texts.json").read_text(encoding="utf-8"))
print("journal has new_functions:", "{c.new_functions} hàm phép thử mới" in tx["journal"], "| checkpoint_notes:", "{c.new_functions} hàm phép thử:" in tx["checkpoint_notes"])

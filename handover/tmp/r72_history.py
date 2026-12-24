"""Run 72: the history of an item lists the text of every revision (the contact reads each one), so the four history expectations of
the journey draft name the text after the state of the revision. The needles live in this file because they hold Vietnamese letters.
Usage: r72_history.py <draft journey>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ('audit(worker, card, "written", "image", ["Bản 1 · Bản hiện tại · chưa duyệt"])',
     'audit(worker, card, "written", "image", ["Bản 1 · Bản hiện tại · chưa duyệt · " + FIRST])'),
    ('["Bản 1 · Đã bị thay · chưa duyệt", "Bản 2 · Bản hiện tại · chưa duyệt"])',
     '["Bản 1 · Đã bị thay · chưa duyệt · " + FIRST, "Bản 2 · Bản hiện tại · chưa duyệt · " + SECOND])'),
    ('["Bản 1 · Bản hiện tại · đã duyệt bởi " + alice["id"][:8]])',
     '["Bản 1 · Bản hiện tại · đã duyệt bởi " + alice["id"][:8] + " · " + CLAIM])'),
    ('["Bản 1 · Đã bị thay · chưa duyệt", "Bản 2 · Bản hiện tại · đã duyệt bởi " + alice["id"][:8]])',
     '["Bản 1 · Đã bị thay · chưa duyệt · " + FIRST, "Bản 2 · Bản hiện tại · đã duyệt bởi " + alice["id"][:8] + " · " + SECOND])'),
]
for old, new in pairs:
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("replaced", len(pairs))

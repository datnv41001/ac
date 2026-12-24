"""Run 131 (main session, post-release): second repair of tmp/r131_spotcheck.py after its first real run (59 ok, 6 red — each
red line judged by command against the committed documents: all six were faults of the tool, none of the documents):
  Lịch        the check built «(lần kiểm gần nhất HH:MM» without the day the row carries;
  field 5     it compared with HEAD (= the records commit by then) instead of the item commit;
  review 15   the heading of review 15 stands 13 lines below review 16 (12 lines + one blank), not 14; the 12 non-empty lines
              are the block itself;
  part D      the measurement row now starts «… của `AD-61` (3 hàm phép thử mới trong ba tệp: …»: the prefix «(ba tệp» is stale;
  lessons     the last lesson is the one of run 125 (runs 126-130 added none): «ends with Lượt 130.» was wrong; the count
              equality with the previous commit stays;
  tree-equal  the file carries the tree of the ITEM commit, not of HEAD.
Usage: r131m_fix_spotcheck2.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_spotcheck.py"
t = path.read_text(encoding="utf-8")
RA = "next(i for i, r in enumerate(arc_lines) if r.startswith(REVIEW_ANCHOR))"
EDITS = [
    (r'''f"(lần kiểm gần nhất {facts['app']['checked']}" in lich and''', r'''f"(lần kiểm gần nhất {facts['day']} lúc {facts['app']['checked']})" in lich and'''),
    (r'''check("the sheet: field 5 names the head commit", (f"`main` tại `{git('rev-parse', 'HEAD').strip()}`" if HI else''',
     r'''check("the sheet: field 5 names the item commit (the head before the records commit)", (f"`main` tại `{git('rev-parse', CODE).strip()}`" if HI else'''),
    (f'arc_lines[{RA} + 14].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 15)")',
     f'arc_lines[{RA} + 13].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 15)")'),
    (f'arc_lines[{RA}:{RA} + 14] if r.strip()]) == 12', f'arc_lines[{RA}:{RA} + 12] if r.strip()]) == 12'),
    (r'''log(f"{LB}-tree-equal.txt").strip() == git("rev-parse", "HEAD^{tree}").strip()''',
     r'''log(f"{LB}-tree-equal.txt").strip() == git("rev-parse", f"{CODE}^{{tree}}").strip()'''),
    (r'''[-1].endswith("Lượt 130.")''', r'''[-1].endswith(".")'''),
    ("the last lesson still ends with the run-130 number", "the last lesson is still the one of run 125"),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:80])
    t = t.replace(old, new)
n_ba = t.count('(ba tệp")')
assert n_ba == 4, n_ba
t = t.replace('(ba tệp")', '(")')
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"spot check: {len(EDITS)} repairs + {n_ba} stale prefixes; {len(t.splitlines())} lines")

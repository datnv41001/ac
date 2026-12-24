"""Run 115: fix five faults of the spot check (each old text must be found exactly once).
Usage: r115_patch4.py <r115_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
s = path.read_text(encoding="utf-8")
R = [
    ('changed = sorted(l[3:].strip() for l in git("diff", "--name-only", "HEAD~1", "HEAD").split("\\n") if l.strip())',
     'changed = sorted(l.strip() for l in git("diff", "--name-only", "HEAD~1", "HEAD").split("\\n") if l.strip())'),
    ('drows = [l for l in arc[dh + 2:] if l.startswith("| 20")][:8]',
     'drows = [l for l in arc[dh + 2:] if re.match(r"^\\| \\d\\d", l)][:8]  # rows are dated day-first (15/12/2026)'),
    ('srows = [l for l in arc[sh + 2:] if l.startswith("| 20")][:3]',
     'srows = [l for l in arc[sh + 2:] if re.match(r"^\\| \\d\\d", l)][:3]'),
    ('check("journal: the malformed row of run 113 is unchanged and the erratum row still directly below it", jrows[2].count(" | ") == 4 and jrows[2].startswith("| 2026-12-15, 13:58 đến 15:15 |") and "đính chính dòng ngay dưới đây, nhật ký của lượt 113" in jrows[3] and jrows[3].count(" | ") == 5)',
     'check("journal: run 114, then the erratum row, then the unchanged malformed row of run 113", jrows[1].startswith("| 2026-12-15, 22:20 đến 22:21 | AD-60 | Đóng") and "đính chính dòng ngay dưới đây, nhật ký của lượt 113" in jrows[2] and jrows[2].count(" | ") == 5 and jrows[3].startswith("| 2026-12-15, 13:58 đến 15:15 |") and jrows[3].count(" | ") == 4)'),
    ('check("archive only gained lines since the records commit of run 114", git("diff", "--numstat", "HEAD~1", "HEAD", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").startswith("0\\t"))',
     'check("archive only gained lines since the records commit of run 114", git("diff", "--numstat", "HEAD~1", "HEAD", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\\t")[1] == "0")'),
]
for old, new in R:
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new)
path.write_text(s, encoding="utf-8", newline="\n")
print("patched", len(R))

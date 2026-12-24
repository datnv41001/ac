"""Run 80: the positive side of the lint of the closing library after the fix. The closing script runs in memory as a dry run, then one
number without a fact is seeded into a new row of each of the three files and write() itself (still in dry mode: it only rewrites the
preview) must report one problem per file. Read-only for the repository.
Usage: r80_seed.py <W> <repo>"""
import runpy
import sys
from pathlib import Path

W, repo = Path(sys.argv[1]), Path(sys.argv[2])
sys.argv = [str(W / "tmp" / "r80.py"), str(repo), str(W), "--dry"]
g = runpy.run_path(str(W / "tmp" / "r80.py"), run_name="__main__")
c = g["c"]
assert len(c.lessons) == 3 and c.dry, (len(c.lessons), c.dry)
SEED = "987654"
assert SEED not in c.values and SEED not in c.trusted
ledger_before, archive_before, lessons_before = list(c.rows), list(c.arows), list(c.lessons)
# The seeds sit away from any number of an allowed shape: the lint accepts a number that stands within its 24-character window
# after an item code, a date, a time, a commit or a list marker, so a seed right after the date of a row or the marker of a lesson
# would pass for that reason alone (the first attempt of this probe did).
c.rows.append(f"| Gieo lỗi | {SEED} |")
c.arows.append(f"| x | Gieo lỗi đủ dài để ra khỏi cửa sổ | {SEED} | x | y | Vòng tự động |")
c.lessons.append(f"Gieo lỗi đủ dài để ra khỏi cửa sổ của số đánh dấu bài học rồi mới tới số gieo {SEED}.")
c.write()
preview = (W / "tmp" / "r80_preview.txt").read_text(encoding="utf-8")
head, problems = preview.split("\n")[0], preview[preview.index("\nPROBLEMS\n"):]
hits = [line for line in problems.split("\n") if SEED in line]
print("first line:", head)
print("problems naming the seeded number:", len(hits))
for line in hits:
    print("  ", line)
assert head.endswith("problems 3") and len(hits) == 3 and all("NUMBER NOT A FACT" in line for line in hits), (head, hits)
assert (c.rows, c.arows, c.lessons) != (ledger_before, archive_before, lessons_before)
print("write() reports the seeded number once in the ledger, once in the archive and once in the lessons")

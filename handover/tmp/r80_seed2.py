"""Run 80: the positive side of the fix of the closing library, measured on the committed files. A number without a fact is seeded
into a new row of the ledger, of the archive and of the lessons of a Closing in dry mode, and write() must report one problem per
file. The seeds sit away from any number of an allowed shape: the lint accepts a number that stands within its 24-character window
after an item code, a date, a time, a commit or a list marker, so a seed right after the date of a row or the marker of a lesson
would pass for that reason alone (the first attempt of this probe did). Dry mode writes only the preview file.
Usage: r80_seed2.py <repo> <W>"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

c = Closing(repo, W, True, "r80seed")
assert c.dry and (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").exists()
SEED = "987654"
assert SEED not in c.values and SEED not in c.trusted
c.rows.append(f"| Gieo lỗi | {SEED} |")
c.arows.append(f"| x | Gieo lỗi đủ dài để ra khỏi cửa sổ | {SEED} | x | y | Vòng tự động |")
c.lessons.append(f"Gieo lỗi đủ dài để ra khỏi cửa sổ của số đánh dấu bài học rồi mới tới số gieo {SEED}.")
c.write()
preview = (W / "tmp" / "r80seed_preview.txt").read_text(encoding="utf-8")
head = preview.split("\n")[0]
hits = [line for line in preview[preview.index("\nPROBLEMS\n"):].split("\n") if SEED in line]
for line in hits:
    print(line)
assert head.endswith("problems 3") and len(hits) == 3 and all("NUMBER NOT A FACT" in line for line in hits), (head, hits)
assert (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes() == c.ledger.encode("utf-8"), "the dry mode wrote the repository"
print("write() reports the seeded number once in the ledger, once in the archive and once in the lessons; the repository is not written")

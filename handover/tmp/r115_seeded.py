"""Run 115: seed a copy of the rehearsal commit with five deliberate faults (only inside the rehearsal clone) so that the spot check
can be shown to go red. Commits on the clone with the subject «seeded».
Usage: r115_seeded.py <rehearsal clone>"""
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
assert "r115-clone" in str(repo), repo
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, encoding="utf-8", check=True).stdout  # noqa: E731
head = git("log", "-1", "--format=%h").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 115 records"), head
led_p, arc_p, les_p = repo / "docs/AMC-AUTO-DEV-LEDGER.md", repo / "docs/AMC-AUTO-DEV-ARCHIVE.md", repo / "docs/AMC-AUTO-DEV-LESSONS.md"
led, arc, les = (p.read_bytes().decode("utf-8") for p in (led_p, arc_p, les_p))
eol = "\r\n" if "\r\n" in led else "\n"
L, A, S = led.split(eol), arc.split(eol), les.split(eol)
# (a) the review counter put back to 7; (b) the item row put back to OPEN
i = next(n for n, l in enumerate(L) if l.startswith("| Lượt có tiến triển từ review 8 gần nhất |"))
L[i] = L[i].replace("| 0 |", "| 7 |")
i = next(n for n, l in enumerate(L) if l.startswith("| AD-59 |"))
L[i] = L[i][: -len("| IN_PROGRESS |")] + "| OPEN |"
# (c) the repaired sentence of section 9 put back to its wrong form
i = next(n for n, l in enumerate(L) if "lượt 66 đến 97" in l and "1212" in l)
NEW = "32 lượt có khóa từ lượt 66 đến 97 (31 lượt có tiến triển và lượt 71 không ra kết quả) giữ khóa 1212 phút (20,2 giờ), trung bình 38; riêng 31 lượt có tiến triển giữ khóa 1148 phút, trung bình 37;"
assert L[i].count(NEW) == 1
L[i] = L[i].replace(NEW, "31 lượt có tiến triển (lượt 66 đến 97) giữ khóa 1212 phút (20,2 giờ), trung bình 38;")
# (d) the first decision row deleted; (e) the lesson's last words cut
i = next(n for n, l in enumerate(A) if l.startswith("| 15/12/2026 | Chia `AD-59`"))
del A[i]
i = next(n for n, l in enumerate(S) if l.startswith("163. "))
S[i] = S[i].replace(" Lượt 115.", "")
for p, lines in ((led_p, L), (arc_p, A), (les_p, S)):
    p.write_bytes(eol.join(lines).encode("utf-8"))
git("add", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md")
git("commit", "-q", "-m", "seeded: five deliberate faults for the spot check (rehearsal clone only)")
print("seeded commit", git("log", "-1", "--format=%h %s").strip()[:90], "| on top of", head)

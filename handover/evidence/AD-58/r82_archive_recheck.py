"""Run 82, read-only: the numbers of the archive rows written before run 80 were never linted by the closing tool. This script re-checks what a
script can: every test count of a measurement row (archive part D), of a run row (archive part A) and of the floor rows of the ledger
must add up (collected = passed + skipped + failed + xfail) and must appear as a real verdict line in some log of $W/logs.
Prints one line per row checked and a summary; nothing is typed by hand.
Usage: r82_archive_recheck.py <repo> <W> <out txt>"""
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []
SEED = "--seed" in sys.argv
if SEED:  # prove that the check refuses a wrong count: one collected number is raised by one in memory
    at = next(n for n, r in enumerate(A) if "1153 thu thập (720 đạt, 433 bỏ qua, 0 lỗi, 43 subtest)" in r)
    A[at] = A[at].replace("1153 thu thập (720 đạt", "1154 thu thập (720 đạt", 1)
    lines.append("SEEDED: one collected count raised by one in archive line " + str(at + 1))

# --- the index of real verdict lines in the logs ------------------------------------------------------------------------
VERDICT = re.compile(r"(?:(\d+) failed, )?(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) xfailed)?(?:, (\d+) subtests passed)? in ([\d.]+)s")
index = []
for path in sorted((W / "logs").iterdir()):
    if path.suffix not in (".log", ".txt") or path.stat().st_size > 30_000_000 or "run-begin" in path.name:
        continue
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        continue
    for m in VERDICT.finditer(text):
        index.append((int(m.group(1) or 0), int(m.group(2)), int(m.group(3) or 0), int(m.group(4) or 0), int(m.group(5) or 0), m.group(6), path.name))
lines.append(f"verdict lines indexed in $W/logs: {len(index)} in {len({e[6] for e in index})} files")
# rows are new on top in parts A and D: the row of run 80 (the first linted archive rows) marks the border
run80 = next(n for n, r in enumerate(A) if r.startswith("| 2026-12-14, 00:47 đến 01:12 | AD-58 |"))
mt = next(n for n, r in enumerate(A) if r.startswith("| Bộ test | Kết quả |"))
COUNT = re.compile(r"(\d+) (?:phép thử )?thu thập(?:, | \()(\d+) đạt, (\d+) bỏ qua(?:, (\d+) lỗi)?(?:, (\d+) xfail)?(?:, (\d+) subtest(?: đạt)?(?:\))?)?(?: \(([\d,]+) s\))?")
LAB = re.compile(r"(\d+) đạt, (\d+) bỏ qua, (\d+) lỗi \(([\d.]+) s theo pytest\)")
LAB2 = re.compile(r"(\d+) đạt, (\d+) lỗi[^(]*\(([\d.]+) s")
checked = found = 0
OLD = [0, 0, 0, 0]  # counts written before run 80: checked, verified; then the same for the rows written since
report = []


def lookup(failed, passed, skipped, xfail, subtests, seconds):
    """The names of the logs holding exactly this verdict (seconds compared when given)."""
    hits = [name for (f, p, s, x, t, sec, name) in index if (f, p, s, x) == (failed, passed, skipped, xfail) and (not subtests or t == subtests) and (not seconds or sec == seconds)]
    return hits


def check(where, n, text, old, first_is_new=False):
    """Every count of the text; with `first_is_new` the first count of the row is the one written by the last run (the head of a floor row)."""
    global checked, found, OLD
    order = 0
    for m in COUNT.finditer(text):
        collected, passed, skipped = int(m.group(1)), int(m.group(2)), int(m.group(3))
        failed, xfail, subtests, secs = int(m.group(4) or 0), int(m.group(5) or 0), int(m.group(6) or 0), (m.group(7) or "").replace(",", ".")
        if collected < 5 or passed > collected:
            continue  # not a test count (a line number, a size)
        order += 1
        old = old and not (first_is_new and order == 1)
        if collected < 5 or passed > collected:
            continue  # not a test count (a line number, a size)
        checked += 1
        OLD[0 if old else 2] += 1
        adds = collected == passed + skipped + failed + xfail
        hits = lookup(failed, passed, skipped, xfail, subtests, secs) if adds else []
        ok = adds and hits
        found += bool(ok)
        OLD[1 if old else 3] += bool(ok)
        if not ok:
            report.append(f"{'OLD' if old else 'new'} {where} line {n + 1}: {'SUM WRONG' if not adds else 'no log holds this verdict'} :: {m.group(0)} :: …{text[max(0, m.start() - 60):m.end() + 20]}…")
    for m in LAB.finditer(text):
        passed, skipped, failed, secs = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
        checked += 1
        OLD[0 if old else 2] += 1
        hits = lookup(failed, passed, skipped, 0, 0, secs)
        found += bool(hits)
        OLD[1 if old else 3] += bool(hits)
        if not hits:
            report.append(f"{'OLD' if old else 'new'} {where} line {n + 1}: no log holds this lab verdict :: {m.group(0)} :: …{text[max(0, m.start() - 50):m.end() + 10]}…")


t = next(n for n, r in enumerate(A) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
for n in range(t, mt):
    if A[n].startswith("| 20"):
        check("A", n, A[n], old=n > run80)
run80_d = next((n for n in range(mt, len(A)) if A[n].startswith("| Bộ mặc định trên SQLite, cây `4b4d231`")), mt)
for n in range(mt, next(n for n, r in enumerate(A) if r.startswith("## E."))):
    if A[n].startswith("|"):
        check("D", n, A[n], old=n > run80_d)
for n, r in enumerate(L):
    if r.startswith(("| Sàn test |", "| Kiểm thử |", "| Bộ đầy đủ có PostgreSQL |")):
        check("L", n, r, old=True, first_is_new=r.startswith(("| Sàn test |", "| Kiểm thử |")))
lines.append(f"counts checked: {checked} | add up and found in a log: {found} | not verified: {checked - found}")
lines.append(f"rows written before run 80: {OLD[0]} checked, {OLD[1]} verified | rows written since: {OLD[2]} checked, {OLD[3]} verified")
lines += report
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
for line in lines:
    print(line[:330])
for line in report[:40]:
    print(line[:330])

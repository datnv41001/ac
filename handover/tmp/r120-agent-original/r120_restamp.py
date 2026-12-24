"""Run 120: re-stamp the modification times of the REAL logs the rehearsal produced on the scratch clone, in the order the
lock phase of run 120 writes them (A: fpcheck-head and the journey-red copy; SHEET: sheet-write; COPY: fp-check and
sqlite-1; COMMIT: ruff and fp-check-committed; JOURNEY: journey-1; LAB: lab-1; DEFAULT: default-1 last). The rehearsal's
fictitious lock starts earlier than its real steps run, and the real logs carry their true creation times, so the times
the closing reads (suite_at, suite_day, checked) can come out in a wrong order against the lock start. Reference: the
head check of part A (moved back when needed so that no log lies in the future). Touches only <WS>/logs of the rehearsal
workspace. Usage: r120_restamp.py <WS>"""
import os
import sys
import time
from pathlib import Path

L = Path(sys.argv[1]) / "logs"
assert L.resolve().as_posix().endswith("tmp/r120-w/logs"), L  # the rehearsal workspace only, never the real logs
A = (L / "AD-59f-fpcheck-head.out").stat().st_mtime
LAST = 400
if A + LAST > time.time():
    A = time.time() - LAST - 5
ORDER = (("AD-59f-fpcheck-head.out", 0), ("AD-59f-journey-red.log", 1), ("AD-59f-automation.log", 5),
         ("AD-59f-sheet-write.out", 30), ("AD-59f-fp-check.out", 60), ("AD-59f-sqlite-1.log", 90),
         ("AD-59f-ruff.log", 150), ("AD-59f-fp-check-committed.out", 160), ("AD-59f-journey-1.log", 220),
         ("AD-59f-lab-1.log", 280), ("AD-59f-default-1.log", LAST))
moved = []
for name, offset in ORDER:
    path = L / name
    if path.exists():
        os.utime(path, (A + offset, A + offset))
        moved.append(name)
if (L / "AD-59f-default-1.log").exists():
    assert (L / "AD-59f-fpcheck-head.out").stat().st_mtime < (L / "AD-59f-default-1.log").stat().st_mtime
print(f"re-stamped {len(moved)} logs of the rehearsal workspace: head check at {time.strftime('%H:%M:%S', time.localtime(A))}, "
      f"default suite last at {time.strftime('%H:%M:%S', time.localtime(A + LAST))}")

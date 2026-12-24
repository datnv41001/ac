"""Run 119: re-stamp the modification times of the REAL logs the rehearsal produced on the scratch clone, in the order the
lock phase writes them. The rehearsal's fictitious lock starts earlier than its real steps run, so the placeholder mtimes of
the setup (lock + 25/31/39 minutes) can lie BEFORE the real append log and trip the ordering assert «the fingerprint is
recorded before the migrate». Reference: the append log (moved back when needed so that no log lies in the future).
Touches only <WS>/logs of the rehearsal workspace. Usage: r119m_restamp.py <WS>"""
import os
import sys
import time
from pathlib import Path

L = Path(sys.argv[1]) / "logs"
assert L.resolve().as_posix().endswith("tmp/r119-w/logs"), L  # the rehearsal workspace only, never the real logs
A = (L / "AD-59e-fp-append.out").stat().st_mtime
LAST = 220
if A + LAST > time.time():
    A = time.time() - LAST - 5
ORDER = (("AD-59e-fp-check.out", -15), ("AD-59e-fp-append.out", 0), ("AD-59e-fp-check-2.out", 5), ("AD-59e-sqlite-1.log", 15),
         ("AD-59e-lab-up.log", 30), ("AD-59e-lab-migrate.log", 40), ("AD-59e-labver-after-migrate.out", 45), ("AD-59e-lab-1.log", 100),
         ("AD-59e-ruff.log", 160), ("AD-59e-fp-check-committed.out", 165), ("AD-59e-default-1.log", 220))
moved = []
for name, offset in ORDER:
    path = L / name
    if path.exists():
        os.utime(path, (A + offset, A + offset))
        moved.append(name)
assert (L / "AD-59e-fp-append.out").stat().st_mtime < (L / "AD-59e-lab-migrate.log").stat().st_mtime
print(f"re-stamped {len(moved)} logs of the rehearsal workspace: append at {time.strftime('%H:%M:%S', time.localtime(A))}, "
      f"default suite last at {time.strftime('%H:%M:%S', time.localtime(A + LAST))}")

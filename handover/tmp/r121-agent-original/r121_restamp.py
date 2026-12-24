"""Run 121: re-stamp the modification times of the REAL logs the rehearsal produced on the scratch clone, in the order the
lock phase of run 121 writes them (A: fpcheck-head, then the sqlite targeted run; COMMIT: ruff and the committed-tree check;
MUTATE: the lab mutation placeholder; LAB: the lab arm placeholder; DEFAULT: default-1 last; the model and automation
placeholders sit at the start). The rehearsal's fictitious lock starts earlier than its real steps run, and the real logs carry
their true creation times, so the times the closing reads (suite_at, suite_day, checked) can come out in a wrong order against
the lock start. Reference: the head check of part A (moved back when needed so that no log lies in the future, but never before
the fictitious lock). Touches only <WS>/logs of the rehearsal workspace (the sqlite-arm placeholder under <WS>/tmp/r121-w0
keeps its earlier pre-lock stamp). Usage: r121_restamp.py <WS>"""
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

WS = Path(sys.argv[1])
L = WS / "logs"
assert L.resolve().as_posix().endswith("tmp/r121-w/logs"), L  # the rehearsal workspace only, never the real logs
locktxt = (L / "AD-59g-lock.txt").read_text(encoding="utf-8")
LOCKM = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", locktxt)
LOCKDT = datetime.strptime(LOCKM.group(1) + "T" + LOCKM.group(2), "%Y-%m-%dT%H:%M:%S").timestamp()
A = (L / "AD-59g-fpcheck-head.out").stat().st_mtime
LAST = 400
if A + LAST > time.time():
    A = time.time() - LAST - 5
if A < LOCKDT + 10:  # the fictitious lock must stay in the past of every real log (and of every placeholder)
    A = LOCKDT + 10
ORDER = (("AD-59g-model-before.txt", 2), ("AD-59g-model-after.txt", 3), ("AD-59g-automation.log", 5),
         ("AD-59g-fpcheck-head.out", 0), ("AD-59g-sqlite-1.log", 30),
         ("AD-59g-ruff.log", 90), ("AD-59g-fp-check-committed.out", 100),
         ("AD-59g-mut-lab-1.log", 150), ("AD-59g-lab-1.log", 200), ("AD-59g-default-1.log", LAST))
moved = []
for name, offset in ORDER:
    path = L / name
    if path.exists():
        os.utime(path, (A + offset, A + offset))
        moved.append(name)
if (L / "AD-59g-default-1.log").exists():
    assert (L / "AD-59g-fpcheck-head.out").stat().st_mtime < (L / "AD-59g-default-1.log").stat().st_mtime
    assert (L / "AD-59g-default-1.log").stat().st_mtime >= LOCKDT, "the default suite must end after the lock was taken"
print(f"re-stamped {len(moved)} logs of the rehearsal workspace: head check at {time.strftime('%H:%M:%S', time.localtime(A))}, "
      f"default suite last at {time.strftime('%H:%M:%S', time.localtime(A + LAST))}, fictitious lock at {time.strftime('%H:%M:%S', time.localtime(LOCKDT))}")

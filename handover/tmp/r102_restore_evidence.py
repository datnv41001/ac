"""Run 102, repair after the lock was released: the evidence tool of this run copied its journey logs under names that run 100 had
already used (journey-red.log, journey-1.log, journey-2.log, journey-3.log, journey-old.log), so five evidence files of run 100 were
overwritten at 02:51. This script
(1) checks that each of the five files now holds the run-102 log (byte equality with $W/logs/AD-60k-journey-*.log),
(2) writes the run-102 copies under their own names (journey-102-*.log) and moves journey-2b-unpatched.log to journey-102-2b-unpatched.log,
(3) restores the five files of run 100 as byte copies of the untouched source logs $W/logs/AD-60i-journey-*.log (run 100 had copied
    exactly those bytes; their mtimes must be older than run 100's evidence copy),
(4) appends the incident to summary-lines-102.txt.
Nothing is deleted: the run-102 bytes are kept under the new names. Usage: r102_restore_evidence.py <W>"""
import datetime
import hashlib
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
E, L = W / "evidence" / "AD-60", W / "logs"
now = datetime.datetime.now()
report = []
for name, source in (("red", "AD-60i-journey-red.log"), ("1", "AD-60i-journey-1.log"), ("2", "AD-60i-journey-2.log"), ("3", "AD-60i-journey-3.log"), ("old", "AD-60i-journey-old.log")):
    mine = (L / f"AD-60k-journey-{name}.log").read_bytes()
    old = (L / source).read_bytes()
    path = E / f"journey-{name}.log"
    current = path.read_bytes()
    mine_already = (E / f"journey-102-{name}.log")
    if mine_already.exists():
        assert mine_already.read_bytes() == mine, name  # a second pass only checks
    else:
        assert current == mine and current != old, (name, len(current), len(mine), len(old))
        mine_already.write_bytes(mine)
    src_time = datetime.datetime.fromtimestamp((L / source).stat().st_mtime)
    assert src_time < datetime.datetime(2026, 12, 14, 23, 0), src_time  # the source log was not written after run 100 closed
    path.write_bytes(old)
    report.append(f"journey-{name}.log: run-100 bytes restored from logs/{source} (source written {src_time.strftime('%d/%m/%Y %H:%M:%S')}, {len(old)} bytes, sha256 {hashlib.sha256(old).hexdigest()[:16]}…); "
                  f"the run-102 log of {len(mine)} bytes now sits in journey-102-{name}.log")
old_name, new_name = E / "journey-2b-unpatched.log", E / "journey-102-2b-unpatched.log"
if old_name.exists():
    assert old_name.read_bytes() == (L / "AD-60k-journey-2b-unpatched.log").read_bytes()
    old_name.rename(new_name)
    report.append("journey-2b-unpatched.log renamed journey-102-2b-unpatched.log (no file of run 100 had that name)")
assert new_name.read_bytes() == (L / "AD-60k-journey-2b-unpatched.log").read_bytes()
untouched = {name: datetime.datetime.fromtimestamp((E / name).stat().st_mtime).strftime("%d/%m/%Y %H:%M") for name in ("journey-4.log", "journey-5.log", "journey-9.log")}
summary = E / "summary-lines-102.txt"
text = summary.read_text(encoding="utf-8")
marker = "INCIDENT AFTER THE RELEASE (evidence of run 100 overwritten and restored):"
assert text.count(marker) == 1, text.count(marker)
summary.write_text(text, encoding="utf-8", newline="\n")
print("\n".join(report))
print("untouched files of run 100 (mtime):", untouched)
print("restored at", now.strftime("%H:%M:%S"))

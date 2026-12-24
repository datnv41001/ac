"""Run 102, second repair of the shared evidence folder: the evidence tool of run 101 had already written its journey logs under the
names of run 100 (journey-red.log, journey-1.log to journey-4.log, journey-old.log) at 23:42 on 14/12/2026; run 102 overwrote five of
them again at 02:51. The five were restored to the bytes of run 100 by r102_restore_evidence.py. This script
(1) moves the run-101 bytes of journey-4.log to journey-101-4.log and restores journey-4.log from the untouched log of run 100,
(2) writes the run-101 copies of red, 1, 2, 3, old under journey-101-*.log from the untouched logs of run 101,
(3) checks every restored file byte for byte against its source log and the mtimes of the sources against the close of their run,
(4) replaces the incident paragraph of summary-lines-102.txt by the complete account.
Nothing is deleted. Usage: r102_restore_evidence2.py <W>"""
import datetime
import hashlib
import sys
from pathlib import Path

W = Path(sys.argv[1])
E, L = W / "evidence" / "AD-60", W / "logs"
CLOSED = {"AD-60i": datetime.datetime(2026, 12, 14, 22, 53, 54), "AD-60j": datetime.datetime(2026, 12, 14, 23, 32, 16)}  # release times of runs 100 and 101
report = []


def restore(shared, label, run):
    """The shared name must hold the bytes of run 100; the bytes of the other run go to its own name."""
    mine, old = (L / f"{label}-journey-{run}.log").read_bytes(), (L / f"AD-60i-journey-{run}.log").read_bytes()
    own = E / ({"AD-60j": "journey-101-", "AD-60k": "journey-102-"}[label] + f"{run}.log")
    path = E / f"journey-{run}.log"
    current = path.read_bytes()
    assert current in (mine, old), run
    if not own.exists():
        own.write_bytes(mine)
    assert own.read_bytes() == mine
    path.write_bytes(old)
    for source, data in ((L / f"{label}-journey-{run}.log", mine), (L / f"AD-60i-journey-{run}.log", old)):
        written = datetime.datetime.fromtimestamp(source.stat().st_mtime)
        assert written < (CLOSED[label] if source.name.startswith(label) else CLOSED["AD-60i"]), (source.name, written)
    report.append(f"journey-{run}.log: bytes of run 100 ({len(old)}, sha256 {hashlib.sha256(old).hexdigest()[:16]}, source logs/AD-60i-journey-{run}.log written "
                  f"{datetime.datetime.fromtimestamp((L / f'AD-60i-journey-{run}.log').stat().st_mtime).strftime('%d/%m %H:%M:%S')}); bytes of run {label[-2:].lstrip('0')} "
                  f"({len(mine)}) in {own.name}")


for run in ("red", "1", "2", "3", "old"):
    restore(None, "AD-60j", run)
restore(None, "AD-60j", "4")
for run in ("5", "6", "7", "8", "9"):
    assert (E / f"journey-{run}.log").read_bytes() == (L / f"AD-60i-journey-{run}.log").read_bytes(), run
assert (E / "journey-red0-refactor.log").read_bytes() == (L / "AD-60j-journey-red0-refactor.log").read_bytes()
report.append("journey-5.log to journey-9.log hold the bytes of run 100 and were never overwritten; journey-red0-refactor.log is the own new name of run 101")
summary = E / "summary-lines-102.txt"
lines = summary.read_text(encoding="utf-8").split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("INCIDENT AFTER THE RELEASE (evidence of run 100 overwritten and restored):")]
assert len(hits) == 1, hits
paragraph = (
    "INCIDENT AFTER THE RELEASE (evidence of run 100 overwritten twice, restored): the evidence folder of AD-60 is shared by its runs. Run 100 copied its journey logs as journey-red.log and journey-1.log to journey-9.log. "
    "The evidence tool of run 101 (23:42 on 14/12/2026) copied its own journey logs under names without the run label, so journey-red.log, journey-1.log, journey-2.log, journey-3.log, journey-4.log and journey-old.log of run 100 were overwritten by the bytes of run 101; "
    "the evidence tool of run 102 did the same at 02:51 on 15/12/2026 for red, 1, 2, 3 and old (seen at once in the log of the hash flow, which listed six names as changed; the case of run 101 was seen while repairing, from the bytes and the mtime of journey-4.log). "
    "Repair at " + datetime.datetime.now().strftime("%H:%M") + " (r102_restore_evidence.py, r102_restore_evidence2.py): the six shared names were rewritten as byte copies of the untouched logs $W/logs/AD-60i-journey-*.log, the same bytes run 100 had copied "
    "(the mtimes of those logs are older than the release of run 100); the bytes of run 101 now sit in journey-101-red.log, journey-101-1.log, journey-101-2.log, journey-101-3.log, journey-101-4.log, journey-101-old.log (byte copies of $W/logs/AD-60j-journey-*.log, older than the release of run 101); "
    "the bytes of run 102 in journey-102-red.log, journey-102-1.log, journey-102-2.log, journey-102-2b-unpatched.log, journey-102-3.log, journey-102-old.log; journey-5.log to journey-9.log were never touched. The per-file hashes of the overwritten copies before the overwrites are not recorded outside the replaced lines of the hash listing, "
    "so the proof of the restoration is the byte equality with those source logs. summary-lines-100.txt and summary-lines-101.txt (records of closed runs) still name the old file names: read «journey-N.log» of run 100 as the restored byte copies, and the journey files of run 101 under journey-101-*. "
    "The evidence tool of run 102 was corrected to the journey-102-* names; nothing was deleted. Lesson: an evidence copy of a run is named with the run label whenever the evidence folder is shared.")
lines[hits[0]] = paragraph
summary.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("\n".join(report))
print("incident paragraph replaced; repaired at", datetime.datetime.now().strftime("%H:%M:%S"))

"""Run 128 (main session), read-only, between two waits under the lock: the age of the lock (from the masked copy), the progress of
arm 1 (logs/AD-59n-pg-full-1.log against tmp/r128-full-collected.txt) and of arm 2 (logs/AD-59n-journeys-lab-1.log against
tmp/r128-journey-collected.txt), the tree of the real repository. Prints one block; opens no lock file, no run-begin file.
Usage: r128m_progress.py <W>"""
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

W = Path(sys.argv[1])
L, T, R = W / "logs", W / "tmp", W / "main"
LB = "AD-59n"
now = time.time()


def collected(name):
    return sum(1 for line in (T / name).read_text(encoding="utf-8").split("\n") if line.startswith("tests/"))


def clock_today(hms):
    return datetime.strptime(datetime.now().strftime("%Y-%m-%d") + " " + hms, "%Y-%m-%d %H:%M:%S").timestamp()


lock = L / f"{LB}-lock.txt"
if lock.exists():
    started = re.search(r"^started=(\S+)$", lock.read_text(encoding="utf-8"), re.M).group(1)
    t0 = datetime.fromisoformat(started).timestamp()
    print(f"{datetime.now():%H:%M:%S} | lock age {int((now - t0) // 60)} min {int((now - t0) % 60)} s (started {started[11:]})")
else:
    print(f"{datetime.now():%H:%M:%S} | no masked lock copy of {LB} (no lock of this run)")


def progress(name, logname, exitname, total):
    log, exitf = L / logname, L / exitname
    if not log.exists():
        print(f"{name}: no log yet")
        return
    lines = log.read_text(encoding="utf-8", errors="replace").split("\n")
    head = lines[0][:170]
    chars = []
    for line in lines[1:]:
        if line.startswith("=") or line.startswith("_") or "short test summary" in line or re.match(r"(SKIPPED|FAILED|ERROR|pytest exit=|journeys end)", line):
            break
        chars.append(re.sub(r"\[\s*\d+%\]", "", line).strip())
    prog = "".join(chars)
    n = len(prog)
    counts = {c: prog.count(c) for c in "FsxE"}
    if exitf.exists():
        tail = [l for l in lines if l.strip()][-3:]
        print(f"{name}: ENDED ({exitf.read_text(encoding='utf-8').strip()}) | " + " | ".join(t[:230] for t in tail))
        return
    began = re.search(r"started (\d\d:\d\d:\d\d) on", head)
    elapsed = ""
    if began and n:
        el = now - clock_today(began.group(1))
        eta = el * (total - n) / n
        elapsed = f"; elapsed {int(el // 60)} min {int(el % 60)} s; eta {int(eta // 60)} min {int(eta % 60)} s"
    print(f"{name}: {n}/{total} progress characters ({100 * n // max(total, 1)}%), F {counts['F']}, s {counts['s']}, x {counts['x']}, E {counts['E']}{elapsed}")
    print(f"   head: {head}")


progress("arm 1 (full PostgreSQL suite)", f"{LB}-pg-full-1.log", f"{LB}-pg-full-1.exit", collected("r128-full-collected.txt"))
progress("arm 2 (journeys, lab branch)", f"{LB}-journeys-lab-1.log", f"{LB}-journeys-lab-1.log", collected("r128-journey-collected.txt"))
tree = subprocess.run(["git", "-C", str(R), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
print(f"tree: {len([t for t in tree if t.strip()])} uncommitted lines | HEAD {subprocess.run(['git', '-C', str(R), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()} | "
      f"knowledge-browser-evidence in the repo root: {'yes' if (R / 'knowledge-browser-evidence').exists() else 'no'} | abort file: {'yes' if (L / f'{LB}-abort.txt').exists() else 'no'}")

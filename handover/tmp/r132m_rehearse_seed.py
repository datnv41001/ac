"""Run 132 (main session): seed the REAL logs of the own pre-lock rehearsal into the rehearsal workspace of the records
tools, in the exact shapes the lock-phase scripts write (r132_lab.sh, r132_mutate.sh, r132_default.sh). The bodies are the
byte-identical pytest / driver outputs of the own clone (tmp/r132m-prelock-lab-1.log, tmp/r132m-mutate-own1.log,
tmp/r132m-own-logs/AD-61c-own-default-1.log: tree fe8e5f6 = the item commit of the tests clone); only the first line (the
tree hash of the rehearsal's item commit and the start time, placed after the fictitious lock) and the last line differ.
Usage: r132m_rehearse_seed.py <workspace W> <item short hash>"""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

WS, CODE7 = Path(sys.argv[1]), sys.argv[2].strip()
T = WS.parent
LB = "AD-61c"
lock = (WS / "logs" / f"{LB}-lock.txt").read_text(encoding="utf-8")
m = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
DAY, T0 = m.group(1), datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M:%S")


def at(seconds):
    return (T0 + timedelta(seconds=seconds)).strftime("%H:%M:%S")


def body(name):
    lines = (T / name).read_text(encoding="utf-8").split("\n")
    assert lines[-1] == "" and lines[0].startswith("tree fe8e5f6 uncommitted=0 | ") and lines[-2] in ("exit=0", "pytest exit=0"), (name, lines[0][:60], lines[-2])
    return lines[1:-2]


def write(name, lines):
    p = WS / "logs" / name
    p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
    return p


lab = write(f"{LB}-lab-1.log", [f"tree {CODE7} uncommitted=0 | AD-61 part one tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {at(200)} on {DAY}"]
            + body("r132m-prelock-lab-1.log") + ["pytest exit=0"])
mut = write(f"{LB}-mut-lab-1.log", [f"tree {CODE7} uncommitted=0 | mutations of part one of AD-61 on the lab (q132_mutate.py, scratch copies only), started {at(360)} on {DAY}"]
            + body("r132m-mutate-own1.log") + ["exit=0"])
dft = write(f"{LB}-default-1.log", [f"tree {CODE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {at(900)} on {DAY}"]
            + body("r132m-own-logs/AD-61c-own-default-1.log") + ["pytest exit=0"])
(WS / "logs" / f"{LB}-default-1.done").write_text(f"{at(1650)} done\n", encoding="utf-8", newline="")
print(f"real logs seeded: lab {lab.read_text(encoding='utf-8').splitlines()[-2]}, mutations {sum(1 for x in mut.read_text(encoding='utf-8').splitlines() if x.startswith('mutation '))} lines KILLED, "
      f"default {dft.read_text(encoding='utf-8').splitlines()[-2]} (lock {T0.strftime('%H:%M:%S')}, tree {CODE7})")

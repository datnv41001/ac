"""Run 112: write the message of the records commit and the title of the release from Git and from the write log (no hash or number typed
by hand). Runs after the real write and before the records commit: HEAD is still the item commit.
Usage: r112_messages.py <repo> <write log>"""
import re
import subprocess
import sys
from pathlib import Path

repo, WLOG = Path(sys.argv[1]), Path(sys.argv[2])
T = Path(__file__).parent


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


CODE = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 status line:"), CODE
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r112: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
DC = re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", (T.parent / "logs" / "AD-60s-doccheck.out").read_text(encoding="utf-8"))
assert DC and DC.group(4) == "0" and DC.group(1) == DC.group(2), DC and DC.group(0)
subject = f"AD-60 run 112 records: MKT-14 line of the two status documents at its true level at {CODE}, doccheck {DC.group(1)}/{DC.group(2)} names and {DC.group(3)} checks, mutation counts of parts two and three made exact"
body = (f"Ledger {M.group(1)} rows, archive +{M.group(2)}, lessons +{M.group(3)}. The item row, «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lượt trước», the checkpoint,\n"
        "the counters (112 locked, 110 with progress, 2 failed, 27 without the lock, 5 since review 13, 13 since ra 32 no. 3), the schedule row and its totals\n"
        "are updated. The mutation counts of parts two and three of AD-60 now follow the logs by mutated function: 4/6 at run 94 then 6/6 at run 95 for part two,\n"
        "4/4 of its own for part three (the run of run 95 held six: four of part three, two of part two run again). Next run: close AD-60 at L3 in lab\n"
        "(rerun every journey and the full PostgreSQL suite; the module document and the MKT-14 line change in that run).")
(T / "r112-commit-msg-records.txt").write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
title = (f"AD-60 status line at {CODE} (run 112: the MKT-14 line of the two status documents at its true level: execution phase coded, not closed at L3; "
         f"doccheck {DC.group(1)}/{DC.group(2)} names and {DC.group(3)} statement checks before and after the commit; no code changed, no suite rerun); the closing at L3 in lab is the next run")
(T / "r112-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
(T / "r112-code.txt").write_text(CODE + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {subject[:90]}… | title {len(title)} chars | code {CODE}")

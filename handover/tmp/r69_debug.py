"""Run 69, read-only: why three checks of the spot check failed. Prints the facts the checks are built on.
Usage: r69_debug.py <repo> <W>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
out = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


with open(repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md", encoding="utf-8", newline="") as handle:
    archive = handle.read().split("\r\n")
lock = (W / "logs" / "AD-08b-lock.txt").read_text(encoding="utf-8")
STARTED = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d):\d\d", lock).group(1)
table = next((n for n, line in enumerate(archive) if line == "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"), None)
JOURNAL = [line for line in archive if line.startswith(f"| 2026-12-13, {STARTED} đến ")]
out.append(f"table index {table} | journal rows {len(JOURNAL)} | startswith ok {JOURNAL[0].startswith(f'| 2026-12-13, {STARTED} đến 11:07: | AD-08 | ')} | cells {JOURNAL[0].count(' | ')}")
out.append(f"archive[table+2] == journal: {archive[table + 2] == JOURNAL[0]} | first 80: {archive[table + 2][:80]}")
out.append(f"endswith ok {JOURNAL[0].endswith('| Lượt 70: mở `AD-09` (MKT-14) với phiếu ở mục 8 trước khi làm |')} | tail: {JOURNAL[0][-110:]}")
head = next((n for n, line in enumerate(archive) if line.startswith("### AD-08 · SAA-05 Subscription & Billing trong sandbox")), None)
out.append(f"heading at {head} | line before: {archive[head - 1][:60]} | line 2: {archive[head + 2][:50]} | line 4: {archive[head + 4][:40]}")
out.append("sheet commit: " + git("log", "--format=%h", "-1", "--grep", "Open AD-08") + " | in closing: " + str(f"(`{git('log', '--format=%h', '-1', '--grep', 'Open AD-08')}`)" in archive[head + 2]))
trace = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
row = next(line for line in trace.replace("\r\n", "\n").split("\n") if line.startswith("| SAA-05 |"))
out.append("trace row cells: " + str(row.count(" | ")) + " | has 'có trong sandbox ở mức L3 trong lab: mục `AD-08` đóng ngày 13/12/2026 (': " + str("có trong sandbox ở mức L3 trong lab: mục `AD-08` đóng ngày 13/12/2026 (" in row))
out.append("trace tail: " + row[-60:])
sys.stdout.buffer.write(("\n".join(out) + "\n").encode("utf-8"))

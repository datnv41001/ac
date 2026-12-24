# r122m_locktable.py — run 122 (main session): print how the ledger numbers runs that took no lock (read-only), to know
# which number the next lock-taking run gets when a run ends without the lock. Usage: r122m_locktable.py
import pathlib
import re

W = pathlib.Path("C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01")
lines = (W / "main/docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
starts = [i for i, line in enumerate(lines) if line.startswith("| Lượt đã lấy khóa, tính dồn |")]
print("summary rows at", [i + 1 for i in starts])
row = re.compile(r"^\|\s*(\d+)\s*\|\s*(Có|Không)\s*\|")
numbers = []
for i, line in enumerate(lines):
    m = row.match(line)
    if m:
        numbers.append((i + 1, int(m.group(1)), m.group(2)))
print("numbered rows", len(numbers), "lines", numbers[0][0], "..", numbers[-1][0])
for line, number, took in numbers[-14:]:
    print(line, number, took, lines[line - 1][:260])
no = [n for (_, n, t) in numbers if t == "Không"]
print("rows without lock", len(no), "last twelve", no[-12:])
seq = [n for (_, n, _) in numbers]
print("consecutive", seq == list(range(seq[0], seq[0] + len(seq))), "first", seq[0], "last", seq[-1])
shown = 0
for line, number, took in reversed(numbers):
    if took == "Không" and shown < 3:
        print("FULL", lines[line - 1])
        shown += 1

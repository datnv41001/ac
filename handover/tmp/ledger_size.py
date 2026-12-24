"""Size of the ledger per section: lines, characters, and how many lines are longer than the reader's line limit."""
import sys
text = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n")
rows = text.split("\n")
print("lines", len(rows), "| chars", len(text))
start, name, count = 0, "(head)", []
for i, line in enumerate(rows):
    if line.startswith("## "):
        print(f"  lines {start + 1:>3}-{i:>3} | {sum(count):>6} chars | long rows {sum(1 for c in count if c > 1900):>2} | {name}")
        start, name, count = i, line[:44], []
    count.append(len(line))
print(f"  lines {start + 1:>3}-{len(rows):>3} | {sum(count):>6} chars | long rows {sum(1 for c in count if c > 1900):>2} | {name}")
for i, line in enumerate(rows, start=1):
    if line.startswith("Trạng thái lịch") or (i <= 6 and line.strip()):
        print(f"  line {i}: {line[:160]}")

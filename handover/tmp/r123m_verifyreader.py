# r123m_verifyreader.py — run 123 (main session): verify the reader's findings by command (read-only).
# Usage: r123m_verifyreader.py <ledger>
import re, sys
L = open(sys.argv[1], encoding="utf-8").read().split("\n")
cells = lambda row: len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))
print("--- blocker table (header line 383): line: cells: head")
for n in range(382, 397):
    row = L[n - 1]
    if row.startswith("|"):
        print(n, cells(row), row[:70].replace("\n", " "))
print("--- «Lab» row: the measurement label")
row = next(r for r in L if r.startswith("| Lab |"))
for m in re.finditer(r"Đo ở lượt \d\d:\d\d ngày [\d/]+", row):
    print("   ", row[m.start():m.start() + 150])
print("--- «Sàn test» row: lock record named per entry")
row = next(r for r in L if r.startswith("| Sàn test |"))
print("    occurrences of registry-runtime.lock.json:", row.count("registry-runtime.lock.json"), "| of «trên cây sạch»:", row.count("trên cây sạch"))
i = row.find("trên cây sạch `c054c7b`")
print("    c054c7b entry:", row[i:i + 520])
i = row.find("trên cây sạch `b9b207c`")
print("    b9b207c entry:", row[i:i + 300] if i >= 0 else "absent")
print("--- «foreground» in the ledger")
for n, r in enumerate(L, 1):
    i = r.find("foreground")
    if i >= 0:
        print("   ", n, r[max(0, i - 60):i + 40])
print("--- «Hạng mục đang làm» mentions review 8 for run 123?")
row = next(r for r in L if r.startswith("| Hạng mục đang làm |"))
print("    review 8 in the row:", row.count("review 8"), "| «lượt 123» clause:", row[row.find("Việc kế"):row.find("Việc kế") + 200])

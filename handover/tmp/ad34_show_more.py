"""Print ledger and archive ranges in full for the AD-34 closing script. Read-only. Usage: ad34_show_more.py <repo>"""
import sys
from pathlib import Path
repo = Path(sys.argv[1])
ledger = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
archive = (repo / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
def show(rows, first, last, limit):
    for number in range(first, last + 1):
        line = rows[number - 1]
        print(f"{number}: {line[:limit]}{' …' if len(line) > limit else ''}")
print("##### LEDGER 8-14, 16, 19-20, 22-28, 31-32, 35-37")
for number in (8, 9, 10, 11, 12, 13, 14, 16, 19, 20, 22, 23, 24, 25, 26, 27, 28, 31, 32, 35, 36, 37):
    line = ledger[number - 1]
    print(f"{number}: {line[:1500]}{' …' if len(line) > 1500 else ''}")
print("##### LEDGER 218-241 (section 9)")
show(ledger, 218, 241, 420)
print("##### LEDGER 319-345 (section 12)")
show(ledger, 319, 345, 380)
print("##### ARCHIVE 131-142 (C)")
show(archive, 131, 142, 420)
print("##### ARCHIVE 89-95 (B header)")
show(archive, 89, 95, 300)
print("##### ARCHIVE 393-417 (E: AD-47)")
show(archive, 393, 417, 330)

"""Print the archive parts D and B rows the AD-46 closing will sit next to. Read-only. Usage: ad46_show_archive.py <repo>"""
import sys
from pathlib import Path
rows = (Path(sys.argv[1]) / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
for i, line in enumerate(rows):
    if line.startswith("## D.") or line.startswith("## E."):
        print(f"{i + 1}: {line}")
start = next(i for i, line in enumerate(rows) if line.startswith("## D."))
end = next(i for i, line in enumerate(rows) if line.startswith("## E."))
for i in range(start, end):
    line = rows[i]
    if line.startswith(("| ", "**", "### ", "- ")) and ("fingerprint" in line.lower() or i < start + 12 or "AD-25" in line[:60] or "AD-47" in line[:80]):
        print(f"{i + 1}: {line[:420]}{' …' if len(line) > 420 else ''}")
header_b = next(i for i, line in enumerate(rows) if line.startswith("| Ngày | Việc quyết |"))
print("--- B header + first two rows:")
for i in range(header_b, header_b + 3):
    print(f"{i + 1}: {rows[i][:300]}")

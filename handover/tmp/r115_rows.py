"""Run 115: print the ledger rows that the closing script of this run will edit (taken from HEAD, so they are the committed text),
each preceded by a marker line with its index in the ledger; for reading before writing the swaps.
Usage: r115_rows.py <repo> <out>"""
import subprocess
import sys

repo, out = sys.argv[1], sys.argv[2]
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
PREFIXES = ("| Lịch |", "| Milestone |", "| Lượt trước |", "| Hạng mục đang làm |", "| Việc kế |", "| Kế tiếp |", "**Checkpoint cho lượt kế", "| AD-59 |", "| Chờ chủ dự án |",
            "| Sàn test |", "| Kiểm thử |", "| AD-61 |", "| AD-35 |", "| Hạng mục của vòng tự động |", "| Quy tắc hai giờ của khóa |")
COUNT = ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại", "| Lượt BUSY hoặc BLOCKED", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |")
L = []
for n, line in enumerate(led):
    hit = next((p for p in PREFIXES if line.startswith(p)), None) or next((p for p in COUNT if line.startswith(p)), None)
    if hit:
        L.append(f"@@ ledger line {n + 1} | {len(line)} characters | starts: {hit}")
        L.append(line)
L.append(f"@@ section headings: " + "; ".join(f"{n + 1}: {line}" for n, line in enumerate(led) if line.startswith("## ")))
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print(len(L), "lines;", "characters", sum(len(x) for x in L))

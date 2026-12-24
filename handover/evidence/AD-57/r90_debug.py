"""Run 90, read-only: print the facts behind the five failed spot checks (never the token)."""
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD = subprocess.run(["git", "-C", str(repo), "show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


def row(text, prefix):
    return next(line for line in text.split("\n") if line.startswith(prefix))


san, old_san = row(LEDGER, "| Sàn test |"), row(OLD, "| Sàn test |")
a = san[san.index("Trước đó, lượt 08:29 ngày 14/12/2026"):]
b = old_san[old_san.index("Mặc định (SQLite): chạy lại "):].replace("Mặc định (SQLite): chạy lại ", "Trước đó, lượt ", 1)
print("1 chain equal:", a == b, len(a), len(b))
if a != b:
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    print("   diverges at", n, "| new:", a[max(0, n - 40):n + 60], "| old:", b[max(0, n - 40):n + 60])
kt = row(LEDGER, "| Kiểm thử |")
print("2 kt head:", kt[:150])
lich = row(LEDGER, "| Lịch |")
print("3 lich:", lich[lich.index("review 8 gần nhất"):][:200], "…| tail:", lich[-60:])
ms = row(LEDGER, "| Milestone |")
i = ms.index("Review quản trị sau tám lượt")
print("4 ms:", ms[i:i + 260], "| contains 'lần thứ 7 ở lượt 23:07':", "lần thứ 7 ở lượt 23:07" in ms)
A = ARCHIVE.split("\n")
fr = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị"))
for n in range(fr, fr + 15):
    print("5  +%d: %s" % (n - fr, A[n][:90]))

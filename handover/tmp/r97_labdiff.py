import subprocess
import sys
from pathlib import Path
repo = Path(sys.argv[1])
def git(*a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout
new = next(l for l in (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n") if l.startswith("| Lab |"))
old = next(l for l in git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if l.startswith("| Lab |"))
a, b = new[new.index("Về lượt 96 (AD-60):"):], "Về " + old[old.index("Lượt 96 (AD-60):"):]
print("tail equal:", a == b, "| lens", len(a), len(b))
n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
print("first difference at:", n)
if n is not None:
    print("NEW:", a[max(0, n - 80):n + 160])
    print("OLD:", b[max(0, n - 80):n + 160])
m = new[new.index("), `amc-auto-model` không chạy"):new.index("Lượt 97 (AD-60):")]
o = old[old.index("), `amc-auto-model` không chạy"):old.index("Lượt 96 (AD-60):")]
print("middle equal:", m == o, "| lens", len(m), len(o))
if m != o:
    k = next((i for i, (x, y) in enumerate(zip(m, o)) if x != y), None)
    print("NEW:", m[max(0, k - 80):k + 160]); print("OLD:", o[max(0, k - 80):k + 160])

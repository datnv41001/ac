import re, sys
from pathlib import Path
led = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
def row(pfx):
    hits = [r for r in led if r.startswith(pfx)]
    print(f"row {pfx!r}: {len(hits)} hit(s), first length {len(hits[0]) if hits else 0}")
    return hits[0] if hits else ""
lab = row("| Lab |")
for needle in ("thanh toán và bộ nhận webhook ở mức 1", "của thanh toán ở mức 3", "thanh toán ở mức 1", "ở mức 3"):
    print(f"  Lab count {needle!r}: {lab.count(needle)}")
m = re.search(r".{90}thanh toán và bộ nhận webhook ở mức 1.{60}", lab)
print("  Lab snippet:", m.group(0) if m else None)
kt = row("| Kiểm thử |")
old = "trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-54, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E"
print("  Kiểm thử count of the stale clause:", kt.count(old))
print("  Kiểm thử mentions AD-59:", kt.count("AD-59"), "| 'nay ở lưu trữ phần E' count:", kt.count("nay ở lưu trữ phần E"))
cp = [r for r in led if r.startswith("**Checkpoint cho lượt kế")][0]
print("  checkpoint 'của thanh toán ở mức 3':", cp.count("của thanh toán ở mức 3"), "| r78.py:", cp.count("r78.py"), "| r117.py:", cp.count("r117.py"), "| r119.py:", cp.count("r119.py"), "| r120.py:", cp.count("r120.py"))
vk = [r for r in led if r.startswith("| Việc kế |")][0]
for n in ("r117.py", "r116.py", "r119.py", "r118.py", "r109.py", "r78.py"):
    print(f"  Việc kế {n}: {vk.count(n)}")
sec7 = [r for r in led if r.startswith("| AD-59 |")][0]
print("  section 7 AD-59 tail:", sec7[-150:])
print("  sheet field 6 has a page sentence for part two:", "Xem trước khi đổi gói" in led[[i for i, r in enumerate(led) if r.startswith("| 6. Scope |")][0]])

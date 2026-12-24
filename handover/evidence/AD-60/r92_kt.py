"""Run 92 (read-only): did earlier opening runs touch the «Kiểm thử» row and section 9/11 when a sheet entered section 8?
Usage: r92_kt.py <repo> <records commit of the opening run>"""
import subprocess
import sys

repo, commit = sys.argv[1], sys.argv[2]


def show(ref):
    return subprocess.run(["git", "-C", repo, "show", f"{ref}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")


old, new = show(commit + "~1"), show(commit)
ol, nl = old.split("\n"), new.split("\n")
for prefix in ("| Kiểm thử |", "| Sàn test |", "**M3 chốt lúc 01:00 ngày", "| Hạng mục đang làm |"):
    a = [l for l in ol if l.startswith(prefix)]
    b = [l for l in nl if l.startswith(prefix)]
    print(f"{prefix!r}: rows {len(a)}/{len(b)} | changed by {commit}: {a != b}")
    if a != b and len(a) == 1 and len(b) == 1:
        # print the differing middle by common prefix / suffix
        x, y = a[0], b[0]
        p = 0
        while p < min(len(x), len(y)) and x[p] == y[p]:
            p += 1
        s = 0
        while s < min(len(x), len(y)) - p and x[-1 - s] == y[-1 - s]:
            s += 1
        print("   old middle:", repr(x[p:len(x) - s][:400]))
        print("   new middle:", repr(y[p:len(y) - s][:400]))
def sec(text, n, m):
    return text[text.index(f"## {n}. "):text.index(f"## {m}. ")]
for n, m in ((9, 10), (11, 12)):
    print(f"section {n} changed by {commit}:", sec(old, n, m) != sec(new, n, m))

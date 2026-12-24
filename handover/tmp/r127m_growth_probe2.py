"""Run 127 (main session, post-release, read-only): character-level comparison of the two run-127 segments of field 11 (real ledger vs
rehearsal 7): positions whose characters differ, with code points."""
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1])


def seg11(repo):
    out = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout
    rows = out.replace(b"\r\n", b"\n").decode("utf-8").split("\n")
    start = next(i for i, r in enumerate(rows) if r.startswith("### AD-59 · "))
    f11 = next(r for r in rows[start:] if r.startswith("| 11. "))
    return f11[f11.rindex("Lượt 127: "):]


a, b = seg11(W / "main"), seg11(W / "tmp/r127-records-clone-7")
print(len(a), len(b), "| code points equal count:", sum(1 for x, y in zip(a, b) if x == y))
for i, (x, y) in enumerate(zip(a, b)):
    if x != y:
        print(f"  first difference at {i}: real {x!r} U+{ord(x):04X} | rehearsal {y!r} U+{ord(y):04X} | context real: {a[max(0, i - 20):i + 20]!r}")
        break
print("real tail repr:", repr(a[-60:]))
print("reh  tail repr:", repr(b[-60:]))
print("real has CR:", "\r" in a, "| NBSP in real:", "\xa0" in a, "| NBSP in rehearsal:", "\xa0" in b)

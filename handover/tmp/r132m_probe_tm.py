"""Run 132 (main session): READ-ONLY — how the threat model ties its threats (T-03, T-06) to the requirement lines of the matrix."""
import re, subprocess
from pathlib import Path
W = Path(__file__).resolve().parent.parent
def show(path):
    return subprocess.run(["git", "-C", str(W / "main"), "show", "HEAD:" + path], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
tm = show("docs/AMC-THREAT-MODEL-STAGE3.md")
out = []
for i, r in enumerate(tm):
    if re.search(r"[Dd]òng (?:yêu cầu )?\d|ma trận|dòng 3|dòng 8", r):
        out.append(f"TM L{i + 1} [{len(r)}]: {r[:700]}")
out.append("=== section 7 of the threat model (the gaps):")
s = next(i for i, x in enumerate(tm) if re.match(r"^## 7", x))
out += [f"TM L{i + 1}: {x[:900]}" for i, x in enumerate(tm) if i >= s and x.strip()][:40]
mx = show("docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
out.append("=== AD-19 section rows: run | requirement cell | test")
s = next(i for i, x in enumerate(mx) if x.startswith("## Dòng thêm bởi AD-19"))
for x in mx[s:]:
    if x.startswith("| ") and not x.startswith("| Lượt ghi dòng"):
        c = [y.strip() for y in x.strip().strip("|").split("|")]
        out.append(f"  {c[0]} | {c[2]} | {c[3]}")
out.append("=== AD-05 section rows with requirement 8 or 1:")
for x in mx[35:235]:
    if x.startswith("| "):
        c = [y.strip() for y in x.strip().strip("|").split("|")]
        if len(c) > 3 and c[2] in ("8", "1"):
            out.append(f"  {c[0]} | {c[1]} | {c[2]} | {c[3]}")
Path(W / "tmp" / "r132m-probe-tm.out").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written", len(out))

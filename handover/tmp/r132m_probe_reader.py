"""Run 132 (main session): the ledger lines the reader's findings of this run point at, printed in full from Git (read-only) so the
main session judges each finding against the text before deciding what is repaired in this run and what is only recorded.
Output: tmp/r132m-probe-reader.out
Usage: r132m_probe_reader.py <repo>"""
import subprocess
import sys
from pathlib import Path

repo = sys.argv[1]
led = subprocess.run(["git", "-C", repo, "show", "cef150e:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8").stdout.replace("\r\n", "\n")
L = led.split("\n")
out = []
for n in (15, 16, 17, 18, 376, 380):
    out.append(f"===== L{n} ({len(L[n - 1])} chars) =====\n{L[n - 1]}\n")
# the carried block of the «Lượt trước» row
lp = next(r for r in L if r.startswith("| Lượt trước |"))
i = lp.index("Chỉ báo, chưa sửa")
out.append(f"===== «Lượt trước»: from «Chỉ báo, chưa sửa» to the end of the story ({len(lp) - i} chars) =====\n{lp[i:]}\n")
# every row of section 7 and the archive that say AD-59 is DONE, for finding (b) 5
for k, r in enumerate(L, 1):
    if r.startswith("| AD-59 |") or r.startswith("| AD-52 |") or r.startswith("| AD-61 |"):
        out.append(f"===== L{k} section 7 ({len(r)} chars) =====\n{r}\n")
for k, r in enumerate(L, 1):
    if "phần ba, phần bốn và phần năm" in r and not r.startswith("| AD-61 |"):
        out.append(f"===== L{k} (mentions the five parts of AD-61; {len(r)} chars) =====\n{r[:1500]}\n")
Path(__file__).resolve().parent.joinpath("r132m-probe-reader.out").write_text("\n".join(out), encoding="utf-8", newline="\n")
print("written", sum(len(x) for x in out), "chars;", len(L), "lines")

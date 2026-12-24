# r122m_cpsent.py — run 122 (main session): print the sentences of the ledger's checkpoint and of the rows named that speak of
# the lab (to choose anchors by reading, never from memory). Usage: r122m_cpsent.py <ledger> <out>
import re
import sys

lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
out = []
cp = next(line for line in lines if line.startswith("**Checkpoint cho lượt kế"))
out.append(f"checkpoint: {len(cp)} chars")
for sentence in re.split(r"(?<=[.;]) ", cp):
    if re.search(r"lab|Lab|migrate|khởi động lại|Docker|`up`", sentence):
        out.append("  CP> " + sentence)
for prefix in ("| Kế tiếp |", "| Việc kế |", "| Lab |"):
    row = next(line for line in lines if line.startswith(prefix))
    out.append(f"{prefix} {len(row)} chars")
lab = next(line for line in lines if line.startswith("| Lab |"))
out.append("  LAB head> " + lab[:330])
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("written", len(out), "lines")

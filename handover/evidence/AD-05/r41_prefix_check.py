"""Which changed ledger rows differ in their first 38 characters: the counters are expected, nothing else."""
import subprocess, sys
repo = sys.argv[1]
old = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8").stdout.replace("\r\n", "\n").split("\n")
new = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
removed = [line for line in old if line not in set(new)]
added = [line for line in new if line not in set(old)]
labels = lambda lines: sorted(line.split("|")[1].strip() if line.startswith("|") else line.split("(")[0].strip() for line in lines)
print("row labels removed == added:", labels(removed) == labels(added))
print("row labels only on one side:", sorted(set(labels(removed)) ^ set(labels(added))))
for line in added:
    if line.startswith("|") and line.split("|")[1].strip() in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
        print("  NEW", " | ".join(cell.strip() for cell in line.split("|")[1:4]))

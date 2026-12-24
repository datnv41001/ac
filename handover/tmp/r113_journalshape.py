import subprocess, sys
repo = sys.argv[1]
arc = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
i = next(n for n, line in enumerate(arc) if line.startswith("| 2026-12-15, 13:58 đến "))
j = i
while j > 0 and arc[j - 1].startswith("|"):
    j -= 1
print("table head:", arc[j][:200])
print("separator :", arc[j + 1][:200])
prev = [line for line in arc[j + 2:i]]
print("rows above in the same table:", len(prev), "| separators of the row above:", prev[-1].count(" | ") if prev else None)
print("this row separators:", arc[i].count(" | "), "| starts:", arc[i][:60], "| ends:", arc[i][-70:])
cells = [c.strip()[:70] for c in arc[i].strip().strip("|").split("|")]
for k, c in enumerate(cells, 1):
    print(k, c)

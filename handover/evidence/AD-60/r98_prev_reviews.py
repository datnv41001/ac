import sys
from pathlib import Path
repo, out = Path(sys.argv[1]), Path(sys.argv[2])
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
res = []
heads = [n for n, l in enumerate(A) if l.startswith("**Review quản trị")]
res.append(f"review blocks at lines: {heads[:14]} (total {len(heads)})")
for n in heads[:2]:
    end = next((k for k in range(n + 1, len(A)) if A[k].startswith(("**Review quản trị", "## ", "**Rà"))), n + 6)
    res.append(f"=== block @{n} to {end}")
    for l in A[n:end]:
        res.append(l[:1800])
r32 = [n for n, l in enumerate(A) if l.startswith("**Rà 32") or l.startswith("**Ra 32")]
res.append(f"ra-32 blocks in the archive at lines: {r32}")
for n in r32[-1:]:
    end = next((k for k in range(n + 1, len(A)) if A[k].startswith(("**Review quản trị", "## ", "**Rà"))), n + 6)
    res.append(f"=== block @{n} to {end}")
    for l in A[n:end]:
        res.append(l[:1800])
sec = [n for n, l in enumerate(A) if l.startswith("## ")]
res.append("archive sections: " + "; ".join(f"@{n} {A[n][:40]}" for n in sec))
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines")

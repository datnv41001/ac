# r122m_verify.py — run 122: verify by command the counted findings of the ledger reader (agent-122-read) against the
# committed documents and Git. Read-only; prints what it measures. Usage: r122m_verify.py <repo> <W>
import json, re, subprocess, sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])


def show(path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, encoding="utf-8", check=True).stdout


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


archive = show("docs/AMC-AUTO-DEV-ARCHIVE.md")
ledger = show("docs/AMC-AUTO-DEV-LEDGER.md")

# ---- A6: AD-59 decision rows in part B versus the number written in the row «Việc kế»
rows = [r for r in archive.split("\n") if "AD-59" in r and re.match(r"\| 1[56]/12/2026 \|", r)]
print("A6 AD-59 rows in part B dated 15 or 16/12:", len(rows))
for r in rows:
    print("   ", r[:14], "|", r[16:110].replace("\n", " "))
plan = [l for l in ledger.split("\n") if l.startswith("| Việc kế |")]
print("A6 rows «Việc kế»:", len(plan))
for m in re.finditer(r"[^.;]{0,160}quyết định ở lưu trữ phần B[^.;]{0,60}", plan[0]):
    s = m.group(0)
    if "AD-59" in s:
        print("A6 sentence:", s.strip())

# ---- B6: dates of the three commits the part-one acceptance journey row cites versus the date cell of that row
for h in ("b9b207c", "802bb3b", "84c635d"):
    print("B6", h, git("log", "-1", "--format=%ci", h).strip())
journey = [r for r in rows if "Hành trình nghiệm thu cố định của phần một" in r]
print("B6 part-one journey rows:", len(journey), [r[:14] for r in journey])

# ---- D5: test functions of tests/test_billing_invoicing.py removed or added by the page commit of part one (802bb3b)
diff = git("diff", "5f73371", "802bb3b", "--", "tests/test_billing_invoicing.py")
defs = [l for l in diff.split("\n") if re.match(r"[-+]def test_", l) or re.match(r"[-+]async def test_", l)]
print("D5 def lines changed in 802bb3b:", defs)
print("D5 def count before:", len(re.findall(r"^def test_|^async def test_", git("show", "5f73371:tests/test_billing_invoicing.py"), re.M)),
      "after:", len(re.findall(r"^def test_|^async def test_", git("show", "802bb3b:tests/test_billing_invoicing.py"), re.M)))
print("D5 parametrize marks before:", len(re.findall(r"parametrize", git("show", "5f73371:tests/test_billing_invoicing.py"))),
      "after:", len(re.findall(r"parametrize", git("show", "802bb3b:tests/test_billing_invoicing.py"))))

# ---- B1: the lock minutes of runs 109 and 113 in the facts files of review 14
hits = []
for p in sorted(W.glob("evidence/**/*review*14*.json")):
    text = p.read_text(encoding="utf-8")
    if "hold_minutes" in text:
        hits.append(p)
print("B1 facts files with hold_minutes:", [str(p.relative_to(W)) for p in hits][:4])
for p in hits[:1]:
    data = json.loads(p.read_text(encoding="utf-8"))
    hold = data.get("hold_minutes") if isinstance(data, dict) else None
    print("B1 hold_minutes:", hold)

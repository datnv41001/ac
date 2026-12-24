"""Run 92, read-only: inventory charter references, the existing influence module (AD-09) and the delivery path, what the
code base already holds for the parts of MKT-14 beyond its acceptance signal, and ledger/archive anchors for opening AD-60.
Usage: r92_inventory.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def lines(rel):
    return (repo / rel).read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()


def find_lines(rel, pattern, width=420):
    return [(i + 1, l[:width]) for i, l in enumerate(lines(rel)) if re.search(pattern, l)]


def git_grep(pattern, where, flags=("-c", "-E", "-i")):
    out = subprocess.run(["git", "-C", str(repo), "grep", *flags, pattern, "--", where], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    return [x for x in out.splitlines() if x]


print("=== CHARTER LINES ===")
for rel, pat in (
    ("docs/PRODUCT_SPEC_V1.md", r"\| MKT-14 \||\| WF-15 \|"),
    ("docs/AMC-WORK-BREAKDOWN.md", r"\| MKT-14 \||\| WF-15 \||ai-pr-influencer-event-coordinator"),
    ("docs/AMC-MASTER-INSTRUCTIONS.md", r"Marketing có trách nhiệm|bản quyền|PR, đối tác|phát ngôn|KOL|influencer"),
    ("docs/IMPLEMENTATION_STATUS.md", r"MKT-14|PR & Influence|PR/Influencer"),
    ("docs/PR9-TRACEABILITY.md", r"\| MKT-14 \|"),
    ("docs/AMC-ROADMAP.md", r"PR/Influencer|MKT-14|PR & Influence"),
    ("docs/SECURITY_AND_GA_BLOCKERS.md", r"PR|influencer|KOL"),
):
    for n, text in find_lines(rel, pat):
        print(f"{rel}:{n}: {text}")

print("=== AD-09 BASELINE (influence module) ===")
inf_py = (repo / "app" / "influence.py").read_text(encoding="utf-8")
inf_sql = lines("migrations/influence/001_briefs.sql")
print("influence routes:", len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", inf_py, re.M)),
      "| tables:", sum(1 for l in inf_sql if l.startswith("CREATE TABLE public.")),
      "| policies:", sum(1 for l in inf_sql if l.startswith("CREATE POLICY ")),
      "| triggers:", sum(1 for l in inf_sql if l.startswith("CREATE TRIGGER ")))
print("influence test functions:", len(re.findall(r"^def test_\w+\(", (repo / "tests" / "test_influence.py").read_text(encoding="utf-8"), re.M)),
      "| browser:", len(re.findall(r"^def test_\w+\(", (repo / "tests" / "browser_influence.py").read_text(encoding="utf-8"), re.M)))
dl_py = (repo / "app" / "delivery.py").read_text(encoding="utf-8")
print("delivery routes:", len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", dl_py, re.M)))

PARTS = r"(media_list|media[-_ ]list|outlet|journalist|\bKOL\b|kol_|influencer|outreach|press[-_ ]release|placement|logistic|checklist|measurement|thù lao|thongbao)"
for where in ("app", "migrations", "tests", "catalog"):
    hits = git_grep(PARTS, where)
    files = [h for h in hits if not h.endswith(":0")]
    print(f"files under {where}/ mentioning the remaining parts: {len(files)}", files[:40])
print("--- sample lines under app/ and migrations/")
for where in ("app", "migrations", "catalog"):
    for row in git_grep(r"(media_list|outlet|journalist|\bKOL\b|kol_|influencer|outreach|press_release|placement|logistic|checklist)", where, ("-n", "-E", "-i"))[:40]:
        print("  ", row[:230])

print("=== LEDGER ANCHORS ===")
L = lines("docs/AMC-AUTO-DEV-LEDGER.md")
for pat in ("| AD-60 |", "| Chờ chủ dự án |", "| Hạng mục đang làm |", "| Việc kế |", "| Hạng mục của vòng tự động |", "| Kế tiếp |", "## 8. ", "### AD-", "## 9. Milestone hiện tại", "| Sàn test |"):
    hits = [(i, l[:170], l[-110:]) for i, l in enumerate(L) if l.startswith(pat)]
    print(pat, "->", hits)
A = lines("docs/AMC-AUTO-DEV-ARCHIVE.md")
print("=== ARCHIVE PARTS ===")
print([ (i, l[:60]) for i, l in enumerate(A) if l.startswith("## ")])
ci = next(i for i, l in enumerate(A) if l.startswith("## C. "))
for k in range(ci, ci + 6):
    print(f"  C[{k}]: {A[k][:150]!r}")
bi = next(i for i, l in enumerate(A) if l.startswith("## B. "))
for k in range(bi, bi + 6):
    print(f"  B[{k}]: {A[k][:150]!r}")

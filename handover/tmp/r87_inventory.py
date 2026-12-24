"""Run 87, read-only: inventory charter references, existing support_desk baseline (AD-06), and ledger/archive anchors for opening AD-57.
Usage: r87_inventory.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def lines(rel):
    return (repo / rel).read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()


def find_lines(rel, pattern):
    return [(i + 1, l[:140]) for i, l in enumerate(lines(rel)) if re.search(pattern, l)]


print("=== CHARTER LINES ===")
for rel, pat in (
    ("docs/PRODUCT_SPEC_V1.md", r"Platform Super Admin|\| SAA-09 \||/operator/incidents"),
    ("docs/AMC-WORK-BREAKDOWN.md", r"\| SAA-09 \||\| WF-10 \||\| WF-22 \|"),
    ("docs/IMPLEMENTATION_STATUS.md", r"Hỗ trợ và sự cố \(SAA-09\)|\| SAA-09 \|"),
    ("docs/PR9-TRACEABILITY.md", r"\| SAA-09 \|"),
):
    print(rel, "->", find_lines(rel, pat))

sd_py = (repo / "app/support_desk.py").read_text(encoding="utf-8")
sd_sql = lines("migrations/support_desk/001_incidents.sql")
print("=== AD-06 BASELINE ===")
print("support_desk routes:", len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", sd_py, re.M)))
print("support_desk tables:", sum(1 for l in sd_sql if l.startswith("CREATE TABLE public.")))
print("support_desk policies:", sum(1 for l in sd_sql if l.startswith("CREATE POLICY ")))
routes_new = subprocess.run(["git", "-C", str(repo), "grep", "-c", "-E", r'@[a-z_]*router\.(get|post|put|patch|delete)\("[^"]*(help|article|ticket|feature[-_]flag)', "--", "app"], capture_output=True, text=True).stdout.strip()
tables_new = subprocess.run(["git", "-C", str(repo), "grep", "-i", "-E", r'CREATE TABLE [a-z_."]*(help|article|ticket|feature_flag)', "--", "migrations"], capture_output=True, text=True).stdout.strip()
print("existing help/ticket/flag routes:", len([x for x in routes_new.splitlines() if x]), "| tables:", len([x for x in tables_new.splitlines() if x]))

L = lines("docs/AMC-AUTO-DEV-LEDGER.md")
print("=== LEDGER ANCHORS ===")
for pat in ("| AD-57 |", "| Chờ chủ dự án |", "| Hạng mục đang làm |", "| Việc kế |", "| Hạng mục của vòng tự động |", "| Kế tiếp |", "## 9. Milestone hiện tại"):
    hits = [(i, l[:150], l[-120:]) for i, l in enumerate(L) if l.startswith(pat)]
    print(pat, "->", hits)
A = lines("docs/AMC-AUTO-DEV-ARCHIVE.md")
print("=== ARCHIVE PART C TOP ===")
ci = next(i for i, l in enumerate(A) if l.startswith("## C. "))
for k in range(ci, ci + 7):
    print(f"  A[{k}]: {A[k][:120]!r}")

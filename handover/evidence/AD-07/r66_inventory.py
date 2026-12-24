"""Read-only inventory for AD-07 (AGY-03 Commercial in the sandbox): which code already speaks of SOW, sign-off, proposal,
quote, price, scope, revision, change order or contract; and the shape of the support desk module (the pattern of this
stage) so that the new module follows it. Output is a UTF-8 report.
Usage: r66_inventory.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []
KEYS = {
    "sow": r"\bSOW\b|statement_of_work|statement of work", "signoff": r"sign[-_ ]?off", "proposal": r"proposal", "quote": r"\bquote\b|quotation|\bRFQ\b",
    "price": r"unit_price|price_list|\bprice\b|pricing|đơn giá", "scope": r"\bscope\b|phạm vi", "revision": r"\brevision\b", "digest": r"\bdigest\b",
    "change_order": r"change[-_ ]order", "contract": r"\bcontract\b|hợp đồng", "commercial": r"commercial",
}
files = {folder: sorted(p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")) for folder in ("app", "migrations", "catalog", "tests")}
texts = {p: p.read_text(encoding="utf-8", errors="replace") for group in files.values() for p in group}
L.append("=== files and keyword hits (number of files with at least one hit; lines in all files) ===")
for name, pattern in KEYS.items():
    rx = re.compile(pattern, re.I)
    cells = []
    for folder, group in files.items():
        hits = [(p, len(rx.findall(texts[p]))) for p in group if rx.search(texts[p])]
        cells.append(f"{folder}: {len(hits)} files, {sum(n for _, n in hits)} lines of {len(group)}")
    L.append(f"{name:12} " + " | ".join(cells))
L.append("")
L.append("=== app/ files by keyword (file: hits) ===")
for name in ("sow", "signoff", "proposal", "quote", "price", "change_order", "contract", "commercial"):
    rx = re.compile(KEYS[name], re.I)
    hits = sorted(((len(rx.findall(texts[p])), p.relative_to(repo).as_posix()) for p in files["app"] if rx.search(texts[p])), reverse=True)
    L.append(f"{name}: " + ", ".join(f"{p} ({n})" for n, p in hits[:14]))
L.append("")
L.append("=== routes of the app that mention price, quote, revision approval, package or SOW-like objects ===")
for p in files["app"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"@(router|\w+)\.(get|post|put|patch|delete)\(", line) and re.search(r"pric|quote|rfq|revision|approv|package|sow|proposal|sign", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:150]}")
L.append("")
L.append("=== catalog roles and workflows that speak of commercial work ===")
for p in files["catalog"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"commercial|proposal|sow|quote|pricing|price|contract|sign", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:220]}")
L.append("")
L.append("=== shape of the support desk module (the pattern of this stage) ===")
sup = (repo / "app" / "support_desk.py").read_text(encoding="utf-8").split("\n")
L.append(f"app/support_desk.py: {len(sup)} lines")
for n, line in enumerate(sup):
    if re.match(r"^(from |import |def |class |router = |[A-Z_]+ = )", line):
        L.append(f"{n + 1}: {line[:170]}")
L.append("")
sql = (repo / "migrations" / "support_desk" / "001_incidents.sql").read_text(encoding="utf-8").split("\n")
L.append(f"migrations/support_desk/001_incidents.sql: {len(sql)} lines")
for n, line in enumerate(sql):
    if re.search(r"CREATE (TABLE|POLICY|FUNCTION|TRIGGER|UNIQUE INDEX|INDEX|OR REPLACE FUNCTION)|ALTER TABLE|INSERT INTO|GRANT|REVOKE|DROP", line):
        L.append(f"{n + 1}: {line.strip()[:170]}")
L.append("")
for name in ("migrations/apply.py", "app/main.py", "app/database.py", "migrations/support_contract.py", "app/audit.py", "app/models.py"):
    p = repo / name
    if not p.exists():
        L.append(f"{name}: ABSENT")
        continue
    rows = p.read_text(encoding="utf-8").split("\n")
    L.append(f"--- {name}: {len(rows)} lines")
    for n, line in enumerate(rows):
        if re.search(r"support|module_lines|MODULES|include_router|def audit|class AuditEvent|commercial|business_workspace", line):
            L.append(f"{n + 1}: {line.strip()[:170]}")
L.append("")
fix = (repo / "tests" / "agency_fixtures.py").read_text(encoding="utf-8").split("\n")
L.append(f"--- tests/agency_fixtures.py: {len(fix)} lines")
for n, line in enumerate(fix):
    if re.match(r"^(def |@pytest|    def |class |[A-Z_]+ = )", line) or re.search(r"\"(role|kind|client_role|title)\"\s*:", line):
        L.append(f"{n + 1}: {line.strip()[:170]}")
L.append("")
tst = (repo / "tests" / "test_support_desk.py").read_text(encoding="utf-8").split("\n")
L.append(f"--- tests/test_support_desk.py: {len(tst)} lines")
for n, line in enumerate(tst[:120]):
    if re.match(r"^(def |class |from |import |[A-Z_]+ = )", line) or re.search(r"getfixturevalue|headers=|\"X-", line):
        L.append(f"{n + 1}: {line.strip()[:170]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("written", len(L), "lines")

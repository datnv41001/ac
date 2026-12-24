"""Run 70, read-only inventory for AD-09 (MKT-14 PR & Influence in the sandbox): which code already speaks of KOL, influencers,
PR, image rights, consent, statements, claims, templates, briefs or handover; the tables and routes that could be reused; and the
shape of the three modules of this stage (the pattern). Output is a UTF-8 report and one JSON line of counts on stdout (the counts
are registered as facts by the sheet script).
Usage: r70_inventory.py <repo> <out>"""
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []
KEYS = {
    "kol": r"\bKOL\b|\bKOC\b", "influencer": r"influenc", "pr": r"\bPR[ /]|press release|media list|outreach|báo chí",
    "rights": r"\brights?\b|likeness|image_use|quyền hình ảnh|quyền sử dụng", "consent": r"\bconsent\b", "statement": r"\bstatements?\b|phát ngôn|tuyên bố",
    "claim": r"\bclaims?\b", "template": r"\btemplates?\b", "brief": r"\bbriefs?\b", "handover": r"handover|handoff|bàn giao|deliverable",
    "approval": r"\bapprov(?:al|e)\w*|signoff|duyệt", "brand": r"\bbrands?\b",
}
folders = ("app", "migrations", "catalog", "tests")
files = {folder: sorted(p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")) for folder in folders}
texts = {p: p.read_text(encoding="utf-8", errors="replace") for group in files.values() for p in group}
L.append("=== files and keyword hits (files with at least one hit; occurrences in all files) ===")
COUNTS = {"files": {folder: len(group) for folder, group in files.items()}}
for name, pattern in KEYS.items():
    rx = re.compile(pattern, re.I)
    cells = []
    COUNTS[name] = {}
    for folder, group in files.items():
        hits = [(p, len(rx.findall(texts[p]))) for p in group if rx.search(texts[p])]
        COUNTS[name][folder] = len(hits)
        cells.append(f"{folder}: {len(hits)} files, {sum(n for _, n in hits)} hits of {len(group)}")
    L.append(f"{name:10} " + " | ".join(cells))
L.append("")
for name in KEYS:
    rx = re.compile(KEYS[name], re.I)
    hits = sorted(((len(rx.findall(texts[p])), p.relative_to(repo).as_posix()) for p in files["app"] + files["migrations"] if rx.search(texts[p])), reverse=True)
    L.append(f"--- {name} in app/ and migrations/: " + ", ".join(f"{p} ({n})" for n, p in hits[:14]))
L.append("")
L.append("=== tables of the schema that speak of right, consent, statement, claim, approval, signoff, review, template, brief, deliverable, asset ===")
for p in files["migrations"] + [repo / "app" / "database.py"]:
    for n, line in enumerate(texts.get(p, p.read_text(encoding="utf-8", errors="replace")).split("\n")):
        if re.search(r"CREATE TABLE", line, re.I) and re.search(r"right|consent|statem|claim|approv|sign|review|templ|brief|deliver|asset|hand", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:160]}")
L.append("")
L.append("=== every CREATE TABLE in app/*.py and in migrations (name only, with file and line) ===")
for p in files["app"] + files["migrations"]:
    for n, line in enumerate(texts[p].split("\n")):
        m = re.search(r"CREATE TABLE(?: IF NOT EXISTS)?\s+([a-z_\.]+)", line, re.I)
        if m:
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {m.group(1)}")
L.append("")
L.append("=== __tablename__ of the models in app/ ===")
for p in sorted((repo / "app").glob("*models*.py")) + [repo / "app" / "models.py"]:
    if p not in texts:
        continue
    for n, line in enumerate(texts[p].split("\n")):
        m = re.search(r"__tablename__\s*=\s*[\"']([a-z_]+)[\"']", line)
        if m:
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {m.group(1)}")
L.append("")
L.append("=== routes of the app that mention right, consent, statement, claim, approv, sign, review, brief, deliver, hand, template, brand ===")
for p in files["app"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"@(router|\w+)\.(get|post|put|patch|delete)\(", line) and re.search(r"right|consent|statem|claim|approv|sign|review|brief|deliver|hand|templ|brand", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:160]}")
L.append("")
L.append("=== every router prefix in app/ ===")
for p in files["app"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"APIRouter\(", line):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:170]}")
L.append("")
L.append("=== catalog lines that speak of PR, influencer, KOL, rights, statement, claim ===")
for p in files["catalog"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"influenc|\bKOL\b|\bPR\b|phát ngôn|claim|quyền hình ảnh", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:240]}")
L.append("")
for module, sql in (("billing", "migrations/billing/001_subscription.sql"), ("commercial", "migrations/commercial/001_sow.sql"), ("support_desk", "migrations/support_desk/001_incidents.sql")):
    src = (repo / "app" / f"{module}.py").read_text(encoding="utf-8").split("\n")
    L.append(f"=== shape of app/{module}.py: {len(src)} lines ===")
    for n, line in enumerate(src):
        if re.match(r"^(from |import |def |async def |class |router = |[A-Z_]+ = )", line):
            L.append(f"{n + 1}: {line[:170]}")
    models = repo / "app" / f"{module}_models.py"
    if models.exists():
        rows = models.read_text(encoding="utf-8").split("\n")
        L.append(f"--- app/{module}_models.py: {len(rows)} lines")
        for n, line in enumerate(rows):
            if re.match(r"^(from |import |class |    __tablename__|[A-Z_]+ = )", line):
                L.append(f"{n + 1}: {line[:170]}")
    rows = (repo / sql).read_text(encoding="utf-8").split("\n")
    L.append(f"--- {sql}: {len(rows)} lines")
    for n, line in enumerate(rows):
        if re.search(r"CREATE (TABLE|POLICY|FUNCTION|TRIGGER|UNIQUE INDEX|INDEX|OR REPLACE FUNCTION|SCHEMA)|ALTER TABLE|INSERT INTO|GRANT|REVOKE|DROP", line):
            L.append(f"{n + 1}: {line.strip()[:150]}")
    L.append("")
for name in ("migrations/apply.py", "app/main.py", "app/database.py", "migrations/billing_contract.py", "app/security.py", "app/access.py", "app/models.py"):
    p = repo / name
    if not p.exists():
        L.append(f"--- {name}: ABSENT")
        continue
    rows = p.read_text(encoding="utf-8").split("\n")
    L.append(f"--- {name}: {len(rows)} lines")
    for n, line in enumerate(rows):
        if re.search(r"support|commercial|billing|include_router|def audit|class AuditEvent|def require_tenant|def member_role|def sign_actor|def authenticated_actor|ROLE|roles|^def |^class ", line):
            L.append(f"{n + 1}: {line.strip()[:170]}")
L.append("")
p = repo / "tests" / "test_body_identifier_inventory.py"
rows = p.read_text(encoding="utf-8").split("\n")
L.append(f"--- tests/test_body_identifier_inventory.py: {len(rows)} lines; entries {sum(bool(re.match(r'^\s+\"(POST|PUT|PATCH|DELETE) ', r)) for r in rows)}")
for n, line in enumerate(rows[:34]):
    L.append(f"{n + 1}: {line[:170]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(json.dumps({"counts": COUNTS, "report_lines": len(L)}))

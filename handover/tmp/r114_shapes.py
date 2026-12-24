"""Run 114: (1) cells of every row of the journal table, the decision table and the measurement table of the archive (a row has
five « | » for six columns, three for four, one for two); (2) names a reader of AD-59 starts from; (3) the page route of billing.
usage: r114_shapes.py <repo> <out>"""
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")


def table(header):
    i = next(n for n, line in enumerate(arc) if line.startswith(header))
    assert arc[i + 1].startswith("|---"), arc[i + 1]
    rows = []
    for line in arc[i + 2:]:
        if not line.startswith("|"):
            break
        rows.append((i + 3, line))
    return header, rows


for header in ("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |", "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", "| Bộ test | Kết quả |"):
    title, rows = table(header)
    bad = [(n, line.count(" | "), line[:60]) for n, line in rows if line.count(" | ") != title.count(" | ")]
    L.append(f"{title[:40]}: rows {len(rows)} | rows with another cell count: {len(bad)}")
    for n, k, head in bad[:12]:
        L.append(f"   line {n}: {k} separators | {head}")
L.append("##### (2) names for AD-59")
for name in ("app/billing.py", "app/billing_models.py", "app/static/billing-desk.js", "app/static/billing-desk.css", "migrations/billing", "migrations/billing_contract.py",
             "tests/test_billing.py", "tests/browser_billing.py", "docs/PRODUCT_SPEC_V1.md", "docs/ADR-001-OWN-SaaS-CORE.md", "app/commercial.py", "tests/test_commercial.py"):
    L.append(f"{name}: exists {(repo / name).exists()}")
L.append(f"migrations/billing: {sorted(p.name for p in (repo / 'migrations' / 'billing').iterdir())}")
spec = git("show", "HEAD:docs/PRODUCT_SPEC_V1.md").split("\n")
for n, line in enumerate(spec):
    if "SAA-05" in line:
        L.append(f"PRODUCT_SPEC_V1.md line {n + 1}: {line[:200]}")
L.append("##### (3) billing route")
for name in ("app/static/app.js", "app/static/screens.js", "app/static/billing-desk.js", "tests/browser_billing.py"):
    text = git("show", f"HEAD:{name}")
    routes = sorted({m for m in __import__('re').findall(r'"#/billing[a-z-]*"', text)})
    L.append(f"{name}: {routes[:6]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print("\n".join(L))

"""Run 80: the charter text of AGY-03 and its neighbours — the work breakdown row, the product spec, the two status documents, the
Master Instructions, the workflows that have a commercial step, and the existing «catalog» module (to avoid a name clash).
Usage: r80_read2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def file_rows(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def grep(title, name, pattern, width=1400, limit=40):
    rows = file_rows(repo / name)
    hits = [(n + 1, row) for n, row in enumerate(rows) if re.search(pattern, row)]
    lines.append(f"===== {title}: {len(hits)} lines in {name} ({len(rows)} lines)")
    lines.extend(f"{n}\t{row[:width]}" for n, row in hits[:limit])


grep("WORK BREAKDOWN: AGY-03", "docs/AMC-WORK-BREAKDOWN.md", r"AGY-03|commercial|signoff|báo giá|SOW|đổi giá|phạm vi", 1600)
grep("PRODUCT SPEC: AGY-03", "docs/PRODUCT_SPEC_V1.md", r"AGY-03|Agency Owner|WF-01|WF-21|AIO-07|proposal|báo giá|đơn hàng|hợp đồng", 1600, 30)
grep("IMPLEMENTATION STATUS: AGY-03", "docs/IMPLEMENTATION_STATUS.md", r"AGY-03", 2400)
grep("TRACEABILITY: AGY-03", "docs/PR9-TRACEABILITY.md", r"AGY-03", 2400)
grep("MASTER INSTRUCTIONS: AGY-03 and commercial", "docs/AMC-MASTER-INSTRUCTIONS.md", r"AGY-03|commercial|báo giá|SOW|hợp đồng|đơn hàng|hoá đơn|hóa đơn", 1200, 30)
grep("WORK ORDER: AGY-03", "docs/AMC-WORK-ORDER.md", r"AGY-03", 1200)
grep("ROADMAP: AGY-03", "docs/AMC-ROADMAP.md", r"AGY-03", 1200)
mc = file_rows(repo / "app" / "marketing_catalog.py")
lines.append(f"===== app/marketing_catalog.py: {len(mc)} lines; docstring and routes")
lines.extend(f"{n + 1}\t{row[:200]}" for n, row in enumerate(mc[:14]))
lines.extend(f"{n + 1}\t{row[:200]}" for n, row in enumerate(mc) if "@router" in row or "APIRouter(" in row or row.startswith("class "))
models = file_rows(repo / "app" / "models.py")
lines.append(f"===== app/models.py: classes ({sum(1 for row in models if row.startswith('class '))}): " + ", ".join(row.split('(')[0].replace('class ', '') for row in models if row.startswith('class ')))
clients = [(n + 1, row) for n, row in enumerate(models) if re.match(r"^class (Client|ClientContact|Membership|AgencyMember|Tenant|User)\b", row)]
lines.append("===== app/models.py: the client and membership classes (first lines)")
start = next((n for n, row in enumerate(models) if row.startswith("class Client(")), None)
if start is not None:
    lines.extend(f"{n + 1}\t{row[:200]}" for n, row in enumerate(models[start:start + 40], start))
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")

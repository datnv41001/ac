"""Read-only. Collect into one UTF-8 file the sources of AD-07 (AGY-03 Commercial in the sandbox): the work-breakdown rows
of the module, the rows of the product spec, the lines of the Master Instructions, the traceability and status lines, the
ledger rows and the paragraph on stage 3; plus the seventh eight-run review of the archive (the format to mirror).
Usage: r66_sources.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(text, width=700):
    return [text[n:n + width] for n in range(0, len(text), width)] or [""]


def show(name, needles, limit=40, width=700, regex=False):
    rows = (repo / name).read_text(encoding="utf-8").split("\n")
    pattern = "|".join(needles) if regex else None
    hits = [(n, line) for n, line in enumerate(rows) if (re.search(pattern, line) if regex else any(k in line for k in needles))]
    out_lines.append(f"=== {name}: {len(hits)} lines match {needles} (showing up to {limit}) ===")
    for n, line in hits[:limit]:
        if line.strip():
            out_lines.append(f"[{n + 1}] len {len(line)}")
            out_lines.extend(wrap(line[:width]))


archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
a = next(n for n, line in enumerate(archive) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 7)"))
b = next(n for n in range(a + 1, len(archive)) if archive[n].startswith("**Review quản trị"))
out_lines.append(f"=== ARCHIVE lines {a + 1}-{b}: the seventh eight-run review ===")
for n in range(a, b):
    if archive[n].strip():
        out_lines.extend(wrap(archive[n], 900))
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
out_lines.append("=== LEDGER rows ===")
for prefix in ("| AD-07 |", "| AD-57 |", "| Hạng mục đang làm |"):
    out_lines.extend(wrap(next(line for line in ledger if line.startswith(prefix)), 900))
for n, line in enumerate(ledger):
    if line.startswith(("Module ở giai đoạn 3", "21 tiêu chí")):
        out_lines.append(f"[{n + 1}]")
        out_lines.extend(wrap(line, 900))
show("docs/AMC-WORK-BREAKDOWN.md", ["AGY-03", "SOW", "giai đoạn 3", "AGY-01", "AGY-02"], limit=30)
show("docs/PRODUCT_SPEC_V1.md", ["AGY-03", "SOW", "statement of work", "signoff", "sign-off", "sign off", "AGY-0", "AGY-1"], limit=40, width=900)
show("docs/AMC-MASTER-INSTRUCTIONS.md", [r"\bSOW\b", r"sign[- ]?off", "AGY-03", "đổi giá", "phạm vi", "revision"], limit=45, width=600, regex=True)
show("docs/PR9-TRACEABILITY.md", ["AGY-03", "AGY-0"], limit=12)
show("docs/IMPLEMENTATION_STATUS.md", ["AGY-03", "SOW", "AGY-0"], limit=12, width=500)
show("docs/AMC-AUTO-DEV-LEDGER.md", ["AGY-03", "SOW", "AD-07"], limit=30, width=500)
out.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print("written", len(out_lines), "lines")

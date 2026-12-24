import re, sys
from pathlib import Path
repo = Path(sys.argv[1])
led = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
arc = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []
row = lambda src, p: [r for r in src if r.startswith(p)]
for p in ("| Bộ đầy đủ có PostgreSQL |", "| AD-36 |", "- AD-36"):
    for r in row(led, p):
        out.append(p + " => " + r[:700])
i = next(n for n, r in enumerate(arc) if r.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)"))
for r in arc[i:i + 12]:
    m = re.search(r"(\d+) phút giữ khóa[^.]*\.|giữ khóa (\d+) phút \([^)]*\)[^.]*\.", r)
    if "Thời gian" in r:
        out.append("R11 point 2: " + r[:500])
for r in arc:
    if r.startswith("| 2026-12-12, ") and "AD-36" in r.split("|")[2]:
        out.append("journal AD-36: " + r[:160])
m2 = [r for r in led if "M2" in r[:12]]
for r in m2:
    j = r.find("AD-36")
    out.append("M2 line: ..." + r[max(0, j - 200):j + 200])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")

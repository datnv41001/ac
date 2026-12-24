"""Run 99, read-only: the second set of passages the closing script needs, printed verbatim.
Usage: r99_snippets2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
read = lambda name: (repo / "docs" / name).read_text(encoding="utf-8").replace("\r\n", "\n")
rows = read("AMC-AUTO-DEV-LEDGER.md").split("\n")
archive = read("AMC-AUTO-DEV-ARCHIVE.md").split("\n")
res = []


def one(prefix, source=rows):
    found = [r for r in source if r.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


res.append("1 VIEC KE (full)"); res.append(one("| Việc kế |"))
res.append("2 LUOT TRUOC (full)"); res.append(one("| Lượt trước |"))
res.append("3 DANGLAM (full)"); res.append(one("| Hạng mục đang làm |"))
res.append("4 AD-05 row"); res.append(one("| AD-05 |"))
res.append("5 AD-05 bullet of section 9"); res.append(one("- AD-05:"))
res.append("6 AD-29 row"); res.append(one("| AD-29 |"))
res.append("7 BLOCKED-OWNER mentions outside item rows")
for r in rows:
    if "BLOCKED-OWNER" in r and not re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r):
        res.append("   " + r[:1200])
res.append("8 section 11 blocker rows naming dong 5")
for r in rows:
    if r.startswith("| ") and "dòng 5" in r and "webhook" in r:
        res.append("   " + r[:1400])
res.append("9 CHECKPOINT (full)"); res.append(one("**Checkpoint cho lượt kế"))
res.append("10 MILESTONE row head"); res.append(one("| Milestone |")[:1500])
res.append("11 review 11 note in the archive (header + scope + point 10)")
start = next(n for n, r in enumerate(archive) if r.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)"))
for r in archive[start:start + 21]:
    if r.startswith(("**Review quản trị", "Phạm vi:", "10. **", "9. **", "8. **")):
        res.append("   " + r)
res.append("   first review-8 line index: " + str(next(n for n, r in enumerate(archive) if r.startswith("**Review quản trị"))))
res.append("   lines above it:")
for n in range(start - 3, start + 3):
    res.append(f"   {n}: " + archive[n][:200])
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines;", out.stat().st_size, "bytes")

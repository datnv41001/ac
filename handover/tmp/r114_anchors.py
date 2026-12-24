"""Run 114: print the exact anchors of the ledger, the archive and the three documents that the closing of AD-60 will change.
usage: r114_anchors.py <repo> <out>"""
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
rows = [line for line in led if line.startswith("|")]


def row(prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def around(text, key, before, after, limit=6):
    start, n = 0, 0
    while True:
        i = text.find(key, start)
        if i < 0 or n >= limit:
            break
        L.append(f"      …{text[max(0, i - before):i + len(key) + after]}…")
        start, n = i + len(key), n + 1


def para(prefix):  # a paragraph line of the ledger (not a table row)
    hits = [line for line in led if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


L.append("##### sheet structure of AD-60 in section 8")
h = next(i for i, line in enumerate(led) if line.startswith("### AD-60 · "))
e = next(i for i in range(h + 1, len(led)) if led[i].startswith(("### ", "## ")))
L.append(f"heading line {h + 1}; end line {e + 1}; lines {e - h}; before: {led[h - 1][:40]!r}; at end: {led[e][:60]!r}")
for k in range(h, e):
    L.append(f"  [{k - h}] {led[k][:110]!r}  (len {len(led[k])})")
L.append("##### item rows AD-60 and AD-59")
L.append(row("| AD-60 |"))
L.append(row("| AD-59 |")[:1500])
L.append("##### row of the item count")
L.append(row("| Hạng mục của vòng tự động |"))
L.append("##### M3 row: places naming AD-60 or AD-59")
around(para("**M3 chốt lúc 01:00 ngày"), "AD-60", 260, 260)
L.append("##### «Giai đoạn» row: places naming AD-60 or AD-59")
around(row("| Giai đoạn |"), "AD-60", 300, 300)
L.append("##### section 9: lines naming AD-60 (first 200 characters around)")
for n, line in enumerate(led):
    if "AD-60" in line and not line.startswith(("| AD-60 |", "| 10.", "| 11.", "| 14.", "| 15.", "| 8.", "| 9.", "| 5.", "| 6.", "| 1.", "| 2.", "| 3.", "| 4.", "| 7.", "| 12.", "| 13.")):
        L.append(f"  line {n + 1} [{line[:34]}] …")
L.append("##### archive: end of part E and start of part F")
f = next(n for n, line in enumerate(arc) if line.startswith("## F. Kiểm chứng lịch tự động"))
L.append(f"F at line {f + 1}; lines above: {[x[:60] for x in arc[f - 3:f]]}")
L.append(f"headings E: {[n + 1 for n, line in enumerate(arc) if line.startswith('## E.')]}")
L.append("##### archive: journal row of run 113")
j = [line for line in arc if line.startswith("| 2026-12-15, 13:58 đến ")]
L.append(f"rows {len(j)}; separators {j[0].count(' | ') if j else None}")
if j:
    i = j[0].find("| không có commit của hạng mục;")
    L.append(f"  …{j[0][i:i + 330]}…")
L.append("##### archive: journal table head")
jh = next(n for n, line in enumerate(arc) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
L.append(arc[jh] + " | " + str(arc[jh + 1]))
for name in ("docs/INFLUENCE-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"):
    text = git("show", f"HEAD:{name}")
    L.append(f"##### {name}")
    for key in ({"docs/INFLUENCE-OPERATIONS.md": ("`AD-60` chưa đóng", "Chạy lại bộ đầy đủ xếp ở lượt đóng", "Bộ PostgreSQL đầy đủ chạy trọn"),
                 "docs/IMPLEMENTATION_STATUS.md": ("MKT-14", "chưa đóng ở mức L3", "đang làm"),
                 "docs/PR9-TRACEABILITY.md": ("| MKT-14 | PR & Influence |", "in_progress", "mở |")}[name]):
        around(text, key, 220, 420, limit=4)
out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print(len(L), "lines written")

"""Run 75, read-only: the exact pieces of the ledger rows the closing script edits (anchors are copied from this output, never typed
from memory). Usage: r75_rows2.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines = []


def row(prefix):
    hits = [n for n, line in enumerate(L) if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0], L[hits[0]]


for prefix, head, tail in (("| Lịch |", 1400, 0), ("| Hạng mục đang làm |", 1400, 0), ("| AD-19 |", 1400, 0), ("| AD-60 |", 120, 260)):
    n, line = row(prefix)
    out_lines.append(f"ledger line {n + 1} | {len(line)} chars | head {head} | " + line[:head] + (" | TAIL | " + line[-tail:] if tail else ""))
n, vk = row("| Việc kế |")
for needle, before, after in (("(threat model cho bốn module mới của giai đoạn 3) đang làm", 30, 760), ("`AD-56` (bộ nhận webhook đầu tiên", 20, 260), ("`$W/tmp/r74.py` cho lượt có review 8", 60, 140)):
    k = vk.find(needle)
    assert k >= 0, needle
    out_lines.append(f"Việc kế line {n + 1} @ {k} | " + vk[max(0, k - before):k + after])
out_lines.append("Việc kế tail | " + vk[-330:])
n, st = row("| Sàn test |")
out_lines.append(f"Sàn test line {n + 1} | head 1100 | " + st[:1100])
n, kt = row("| Kiểm thử |")
out_lines.append(f"Kiểm thử line {n + 1} | head 700 | " + kt[:700])
n, ke = row("| Kế tiếp |")
out_lines.append("Kế tiếp tail | " + ke[-420:])
k = next(n for n, line in enumerate(L) if line.startswith("**M3 chốt lúc 01:00 ngày"))
j = L[k].find("AD-14 đến AD-19")
out_lines.append(f"M3 line {k + 1} @ {j} | " + L[k][max(0, j - 160):j + 60])
s11 = next(n for n, line in enumerate(L) if line.startswith("## 11."))
s12 = next(n for n, line in enumerate(L) if line.startswith("## 12."))
last11 = max(n for n in range(s11, s12) if L[n].startswith("| "))
out_lines.append(f"section 11 last row line {last11 + 1} | " + L[last11][:110] + " … after: " + repr([x[:40] for x in L[last11 + 1:last11 + 3]]))
cp = next(line for line in L if line.startswith("**Checkpoint cho lượt kế"))
for needle, before, after in (("(ghi lúc", 0, 60), ("Khâu chốt: tệp của hạng mục", 30, 330), ("Lịch: ở đầu lượt", 10, 420)):
    j = cp.find(needle)
    assert j >= 0, needle
    out_lines.append(f"checkpoint @ {j} | " + cp[max(0, j - before):j + after])
s7 = next(n for n, line in enumerate(L) if line.startswith("## 7."))
s8 = next(n for n, line in enumerate(L) if line.startswith("## 8."))
rows7 = [L[n] for n in range(s7, s8) if L[n].startswith("| AD-")]
out_lines.append(f"section 7: {len(rows7)} AD rows; last three codes {[r.split('|')[1].strip() for r in rows7[-3:]]}; after last row: " + repr([x[:50] for x in L[s7 + len([1 for n in range(s7, s8) if L[n].startswith('| AD-')]):][:3]]))
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
f = next(n for n, line in enumerate(A) if line.startswith("## F. Kiểm chứng lịch tự động"))
out_lines.append(f"archive: F at line {f + 1}; above: " + repr([x[:70] for x in A[f - 5:f + 1]]))
h = next(n for n, line in enumerate(L) if line.startswith("### AD-19 "))
e = next(n for n in range(h + 1, len(L)) if L[n].startswith(("### ", "## ")))
sheet = [x[:110] for x in L[h:e]]
out_lines.append(f"sheet AD-19: lines {h + 1}-{e}; {e - h} lines; before: {L[h - 1][:40]!r}; after: {L[e][:40]!r}")
out_lines += [f"  sheet[{i}] {len(L[h + i])} chars | {x}" for i, x in enumerate(sheet)]
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)

"""Run 74, read-only: the exact pieces of the ledger rows the closing script edits (anchors are copied from this output, never typed
from memory). Wrapped at 900.
Usage: r74_rows3.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines = []


def wrap(label, line, width=900):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


def row(prefix):
    hits = [n for n, line in enumerate(L) if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0], L[hits[0]]


for prefix in ("| Lịch |", "| Lượt trước |", "| Hạng mục đang làm |"):
    n, line = row(prefix)
    out_lines += wrap(f"ledger line {n + 1}", line)

n, line = row("| Bộ đầy đủ có PostgreSQL |")
out_lines.append(f"ledger line {n + 1} | head 700 | " + line[:700])
for needle, before, after in (("<threat model cho bốn module mới của giai đoạn 3", 120, 700), ("Review quản trị lần thứ 9 mở", 60, 200), ("(mẫu: `$W/tmp/r69.py`", 30, 700)):
    k = line.find(needle) if False else -1
n, vk = row("| Việc kế |")
for needle, before, after in (("threat model cho bốn module mới của giai đoạn 3", 120, 760), ("Review quản trị lần thứ 9 mở", 60, 200), ("(mẫu: `$W/tmp/r69.py`", 40, 720)):
    k = vk.find(needle)
    assert k >= 0, needle
    out_lines.append(f"Việc kế line {n + 1} @ {k} | " + vk[max(0, k - before):k + after])
out_lines.append(f"Việc kế tail | " + vk[-420:])
k = next(n for n, line in enumerate(L) if line.startswith("**Checkpoint cho lượt kế"))
cp = L[k]
out_lines.append(f"checkpoint line {k + 1} | head 1700 | " + cp[:1700])
r = cp.find("sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`")
assert r >= 0
out_lines.append(f"checkpoint @ {r} | " + cp[r - 60:])
n, kt = row("| Kế tiếp |")
out_lines.append(f"Kế tiếp line {n + 1} | tail 520 | " + kt[-520:])
n, st = row("| Sàn test |")
out_lines.append(f"Sàn test line {n + 1} | head 900 | " + st[:900])
n, kt2 = row("| Kiểm thử |")
out_lines.append(f"Kiểm thử line {n + 1} | head 620 | " + kt2[:620])
s = next(n for n, line in enumerate(L) if line.startswith("### AD-19 "))
e = next(n for n in range(s + 1, len(L)) if L[n].startswith("### ") or L[n].startswith("## "))
out_lines.append(f"AD-19 sheet ledger lines {s + 1} to {e}")
for n in range(s, e):
    line = L[n]
    if line.startswith("| ") and line.count("|") >= 3 and not line.startswith("| Trường"):
        head = line[:330]
        out_lines.append(f"sheet line {n + 1} | {len(line)} chars | head | " + head)
        out_lines.append(f"sheet line {n + 1} | tail | " + line[-330:])
s10 = next(n for n, line in enumerate(L) if line.startswith("## 10."))
s11 = next(n for n, line in enumerate(L) if line.startswith("## 11."))
s12 = next(n for n, line in enumerate(L) if line.startswith("## 12."))
rows10 = [n for n in range(s10, s11) if L[n].startswith("| ")]
rows11 = [n for n in range(s11, s12) if L[n].startswith("| ")]
out_lines.append(f"section 10 table rows: {len(rows10)}; last row line {rows10[-1] + 1} head | " + L[rows10[-1]][:160])
out_lines.append(f"section 10 after last row: {[x[:120] for x in L[rows10[-1] + 1:rows10[-1] + 3]]}")
out_lines.append(f"section 11 table rows: {len(rows11)}; head | " + L[rows11[0]])
out_lines.append(f"section 11 last row line {rows11[-1] + 1} head | " + L[rows11[-1]][:200])
out_lines.append(f"section 11 last row tail | " + L[rows11[-1]][-160:])
out_lines.append(f"section 11 after last row: {[x[:80] for x in L[rows11[-1] + 1:rows11[-1] + 3]]}")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)

"""Run 78: the ledger rows this run works with, unwrapped and wrapped for reading — the sheet of AD-56 (section 8), the item row
(section 7), the checkpoint and the schedule note (section 9), the risk row (section 11) and the status rows of section 0.
Usage: r78_rows.py <ledger> <out>"""
import sys
from pathlib import Path

L = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []


def show(title, rows):
    out.append(f"===== {title} ({len(rows)} ledger lines)")
    out.extend(f"[ledger line {n + 1}] {line}" for n, line in rows)


sheet = [n for n, line in enumerate(L) if line.startswith("### AD-56 ")]
assert len(sheet) == 1, sheet
end = next(n for n in range(sheet[0] + 1, len(L)) if L[n].startswith("### ") or L[n].startswith("## "))
show("SHEET OF AD-56", [(n, L[n]) for n in range(sheet[0], end)])
show("ITEM ROW", [(n, L[n]) for n, line in enumerate(L) if line.startswith("| AD-56 |")])
check = [n for n, line in enumerate(L) if line.startswith("**Checkpoint cho lượt")]
assert len(check) == 1, check
stop = next(n for n in range(check[0] + 1, len(L)) if L[n].startswith("**Dừng lịch.**"))
show("CHECKPOINT (section 9)", [(n, L[n]) for n in range(check[0], stop + 1)])
show("RISK ROWS THAT NAME AD-56", [(n, L[n]) for n, line in enumerate(L) if n > 329 and "AD-56" in line and line.startswith("| ")])
for prefix in ("| Lịch |", "| Lượt trước |", "| Hạng mục đang làm |", "| Sàn test |", "| Kiểm thử |", "| Fingerprint runtime |"):
    rows = [(n, L[n]) for n, line in enumerate(L) if line.startswith(prefix)]
    assert len(rows) == 1, (prefix, len(rows))
    show("STATUS ROW", rows)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{len(out)} lines written; sheet lines {sheet[0] + 1}-{end}, checkpoint {check[0] + 1}-{stop + 1}")

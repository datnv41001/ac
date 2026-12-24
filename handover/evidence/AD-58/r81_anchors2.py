"""Run 81: the model-list sentence, the schedule and lab sentences of the checkpoint, printed whole from the files. Read-only.
Usage: r81_anchors2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []
for label, prefix in (("Việc kế", "| Việc kế |"), ("checkpoint", "**Checkpoint cho lượt kế")):
    row = next(r for r in L if r.startswith(prefix))
    for needle in ("r80.py", "của bộ nhận webhook ở mức 1", "Lịch: ở đầu"):
        at = [m.start() for m in re.finditer(re.escape(needle), row)]
        lines.append(f"===== {label}: {needle!r} hits {len(at)} at {at}")
        for a in at:
            lines.append(f"[{a}] …" + row[max(0, a - 260):a + 560] + "…")
    if label == "checkpoint":
        a0, a1 = row.index("Việc ưu tiên:"), row.index("Khâu chốt: tệp của hạng mục")
        lines.append(f"===== checkpoint head (before Việc ưu tiên, {a0} chars): " + row[:a0])
        lines.append(f"===== checkpoint after Khâu chốt (first 500 chars): " + row[a1:a1 + 500])
san = next(r for r in L if r.startswith("| Sàn test |"))
m = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
lines.append("===== Sàn test head groups: " + repr(m.groups()[:3]) + " | rest first 200: " + m.group(4)[:200])
kt = next(r for r in L if r.startswith("| Kiểm thử |"))
lines.append("===== Kiểm thử head: " + kt[:520])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")

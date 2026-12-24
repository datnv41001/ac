"""Run 133 (main session, read-only): print the ledger passages the closing of run 133 anchors on, as they stand at HEAD of the
real main (expected a8eaa79): the rows of section 0, the floor rows, the counters, the rows of section 7 that name AD-61 or
T-06, the sheet AD-61 of section 8, the row «Lượt trước», and every line that names AD-61 outside those. Numbers are read by
command, never typed. Usage: r133m_probe_ledger.py <out file>"""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/main")
out = Path(sys.argv[1])
head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
text = (REPO / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
lines = text.replace("\r\n", "\n").split("\n")
W = []
W.append(f"HEAD {head}; ledger lines {len(text.rstrip(chr(10)).split(chr(10)))}; CRLF count {text.count(chr(13))}")
STARTS = ("| Trạng thái lịch |", "| Lịch |", "| Hạng mục đang làm |", "| Việc kế |", "| Kế tiếp |", "**Checkpoint cho lượt kế", "| Sàn test |",
          "| Kiểm thử |", "| Fingerprint runtime |", "| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |",
          "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |", "| Lượt BUSY hoặc BLOCKED: không có khóa |",
          "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt trước |", "| Hạng mục đang làm |")
for i, ln in enumerate(lines, 1):
    if ln.startswith(STARTS):
        W.append(f"----- L{i} ({len(ln)} chars)")
        W.append(ln)
W.append("===== section 7 rows naming AD-61 or T-06, and the blocker header")
for i, ln in enumerate(lines, 1):
    if ln.startswith("## "):
        W.append(f"## heading L{i}: {ln[:80]}")
    if ("AD-61" in ln or "T-06" in ln) and ln.startswith("|") and not ln.startswith(STARTS):
        W.append(f"----- L{i} ({len(ln)} chars)")
        W.append(ln)
W.append("===== the sheet AD-61")
s = next(i for i, ln in enumerate(lines) if ln.startswith("### AD-61 · "))
e = next(i for i in range(s + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
for i in range(s, e):
    W.append(f"----- L{i + 1} ({len(lines[i])} chars)")
    W.append(lines[i])
W.append("===== other lines naming AD-61 (outside the blocks above)")
skip = set(range(s, e))
for i, ln in enumerate(lines):
    if "AD-61" in ln and i not in skip and not ln.startswith(STARTS):
        for m in re.finditer(r"AD-61", ln):
            W.append(f"L{i + 1}: …{ln[max(0, m.start() - 110):m.end() + 110]}…")
out.write_text("\n".join(W) + "\n", encoding="utf-8", newline="\n")
print(f"{out.name}: {len(W)} lines written (HEAD {head})")

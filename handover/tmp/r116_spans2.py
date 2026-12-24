"""Run 116: the rows of the preview that the second patch touched, for a targeted read after the whole preview was read once
(the long rows that carry history are cut to their head and their new tail).
Usage: r116_spans2.py <preview> <out>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
WANT = ["| Hạng mục đang làm |", "| Lượt trước |", "| 5. Current baseline commit |", "| AD-59 |", "| 2026-12-16, 00:08 (dòng", "| 11. Test requirements |", "| 15. Stop, rollback, handoff |"]
out = []
for line in rows:
    for want in WANT:
        if line.startswith(want):
            out.append(line if len(line) < 1500 else line[:160] + " […] " + line[-1100:])
cp = next(line for line in rows if line.startswith("**Checkpoint cho lượt kế"))
out.append("CHECKPOINT LAB: " + re.search(r"Lab: `amc-auto-pg` đang chạy \([^)]*\)[^.]{0,80}", cp).group(0))
out.append("CHECKPOINT HEAD: " + re.search(r"\*\*Checkpoint cho lượt kế \(ghi lúc[^)]*\)\.\*\* Việc ưu tiên.{0,330}", cp).group(0))
out.append("CHECKPOINT RULES: " + re.search(r"Quy tắc giữ nguyên: luật nói.{0,80}", cp).group(0))
out.append("CHECKPOINT REPAIRS: " + re.search(r"Lượt 116 bổ sung hai đường tỷ lệ thuế.{0,520}", cp).group(0))
print("standing clauses: Giữ quy định x%d, Điều kiện thời gian x%d, Một lượt giữ khóa x%d, orphan marker x%d; checkpoint %d chars" % (
    cp.count("Giữ quy định review lần thứ 12"), cp.count("Điều kiện thời gian giữ nguyên"), cp.count("Một lượt giữ khóa tới sáu mươi phút"), cp.count("(4) quy tắc"), len(cp)))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "spans written")

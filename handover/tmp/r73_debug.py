"""Run 73, read-only: print the facts behind the two failed checks of the spot check (the «Lượt trước» row and the report block).
Usage: r73_debug.py <repo> <W> <out>"""
import json
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
F = json.loads((W / "evidence" / "AD-19" / "closing-facts-73.json").read_text(encoding="utf-8"))
FR = F["full_run"]
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lt = [x for x in L if x.startswith("| Lượt trước |")]
out_lines = [f"rows starting with the prefix: {len(lt)}", f"at={F['at']!r} started={F['started']!r} day={F['day']!r}", f"row head: {lt[0][:330]!r}"]
exp1 = f"Lượt định kỳ 2026-12-13, {F['started']} đến {F['at']}: `AD-19` (IN_PROGRESS), không gọi mô hình. Kết thúc giai đoạn bốn module trong sandbox: "
out_lines.append(f"expected part 1 in row: {exp1 in lt[0]} | {exp1!r}")
nums = f"{FR['counts']['passed']} đạt, {FR['counts']['failed']} lỗi ("
out_lines.append(f"expected part 2 in row: {nums in lt[0]} | {nums!r}")
i_rep = next(n for n, x in enumerate(A) if x.startswith("**Báo cáo kết thúc giai đoạn bốn module trong sandbox"))
i_m3 = next(n for n, x in enumerate(A) if x.startswith("**Báo cáo đóng milestone M3"))
rep = A[i_rep:i_m3]
out_lines.append(f"report block: {len(rep)} lines, {len([x for x in rep if x.strip()])} non-empty, facts report_lines {F['report_lines']}")
out_lines.append("first 60 chars of each line: " + " | ".join(x[:60] for x in rep))
out.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", out.name)

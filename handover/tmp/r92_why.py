"""Run 92 (read-only): print the facts behind the three failed spot-check lines.
Usage: r92_why.py <repo> <W>"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lich = next(l for l in L.split("\n") if l.startswith("| Lịch |"))
out = []
for pattern in (r".{60}ở đầu lượt \d+.{40}", r".{30}lượt thứ \w+ liên tiếp.{30}", r".{20}lượt định kỳ có khóa tính đến lượt này; trong đó .{50}", r".{20}lượt không có khóa.{10}",
                r"\(lần kiểm gần nhất [^)]*\)", r"review 8 gần nhất ở đầu lượt[^|]{60,90}", r"lần kế ở đầu lượt \d+ \|"):
    out.append(f"LICH {pattern[:28]}: {[m.group(0) for m in re.finditer(pattern,lich)]}")
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do |"))
for n in range(dt + 2, dt + 10):
    out.append(f"A[{n}]: start={A[n][:70]!r} | pipes {A[n].count(' | ')} | end={A[n][-60:]!r}")
chk = (W / "logs" / "AD-60a-check-real.log").read_text(encoding="utf-8")
out.append(f"check log: lines {len(chk.splitlines())} | starts with ok {sum(1 for l in chk.splitlines() if l.startswith('ok '))} | BAD lines {[l[:80] for l in chk.splitlines() if l.startswith('BAD')]}")
Path(W / "tmp" / "r92-why.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("written", len(out), "lines")

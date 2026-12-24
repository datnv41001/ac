"""The two-line release text of run 25: the title, then the ledger's «Lượt trước» cell read back from the committed file.
Usage: r25_release.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
run = re.search(r"\| Lượt đã lấy khóa, tính dồn \| (\d+) \|", ledger).group(1)
assert run == "25", run
row = next(line for line in ledger.splitlines() if line.startswith("| Lượt trước |"))
cell = re.match(r"\| Lượt trước \| (.*?) \|\s*$", row).group(1)
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip()
out.write_text(f"Lượt {run} · Review quản trị lần thứ ba; AD-05 còn IN_PROGRESS với sửa đổi mã sản phẩm đầu tiên của M3: engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu (commit ghi sổ {head})\n" + cell + "\n", encoding="utf-8")
print("release text written:", out.name, "| head", head, "| cell chars", len(cell))

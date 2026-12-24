"""Run 82: prove r82_check.py catches seeded errors on a scratch copy of the preview.
Usage: r82_seed.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
text = (W / "tmp" / "r82_preview.txt").read_text(encoding="utf-8")
seeded = text.replace("5 nhánh bắt lỗi", "6 nhánh bắt lỗi", 1).replace("giữ «báo giá", "giữ«báo giá", 1).replace("lần thứ 11 mở ở đầu lượt 90", "lần thứ 10 mở ở đầu lượt 82", 1)
assert seeded != text
target = W / "tmp" / "r82_preview_seeded.txt"
target.write_text(seeded, encoding="utf-8")
run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r82_check.py"), str(repo), str(W), "--file", str(target)], capture_output=True, text=True, encoding="utf-8")
bad_lines = [line for line in run.stdout.split("\n") if line.startswith("BAD ")]
print(f"seed exit={run.returncode} | BAD count={len(bad_lines)}")
for line in bad_lines:
    print("  ", line)
sys.exit(0 if run.returncode != 0 and len(bad_lines) >= 4 else 1)

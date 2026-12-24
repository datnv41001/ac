"""Run 84: prove r84_check.py catches seeded errors on a scratch copy of the preview.
Usage: r84_seed.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
text = (W / "tmp" / "r84_preview.txt").read_text(encoding="utf-8")
seeded = text.replace("ở đầu mười một lượt 74", "ở đầu mười lượt 74", 1).replace("135. Khi siết", "134. Khi siết", 1).replace("200 fingerprint trong tệp khóa;", "199 fingerprint trong tệp khóa;", 1)
assert seeded != text
target = W / "tmp" / "r84_preview_seeded.txt"
target.write_text(seeded, encoding="utf-8")
run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r84_check.py"), str(repo), str(W), "--file", str(target)], capture_output=True, text=True, encoding="utf-8")
bad_lines = [line for line in run.stdout.split("\n") if line.startswith("BAD ")]
print(f"seed exit={run.returncode} | BAD count={len(bad_lines)}")
for line in bad_lines:
    print("  ", line)
sys.exit(0 if run.returncode != 0 and len(bad_lines) >= 4 else 1)

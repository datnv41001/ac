"""Run 85: prove r85_check.py catches seeded errors on a scratch copy of the preview.
Usage: r85_seed.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
text = (W / "tmp" / "r85_preview.txt").read_text(encoding="utf-8")
seeded = (text
          .replace("ở đầu mười hai lượt 74", "ở đầu mười một lượt 74", 1)
          .replace("136. Hai bài học", "135. Hai bài học", 1)
          .replace("203 fingerprint trong tệp khóa", "200 fingerprint trong tệp khóa;", 1))
assert seeded != text
target = W / "tmp" / "r85_preview_seeded.txt"
target.write_text(seeded, encoding="utf-8")
run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r85_check.py"), str(repo), str(W), "--file", str(target)], capture_output=True, text=True, encoding="utf-8")
bad_lines = [line for line in run.stdout.split("\n") if line.startswith("BAD ")]
print(f"seed exit={run.returncode} | BAD count={len(bad_lines)}")
for line in bad_lines:
    print("  ", line)
sys.exit(0 if run.returncode != 0 and len(bad_lines) >= 4 else 1)

"""Run 87: prove r87_check.py catches seeded errors on a scratch copy of the preview.
Usage: r87_seed.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
text = (W / "tmp" / "r87_preview.txt").read_text(encoding="utf-8")
seeded = (text
          .replace("ở đầu mười bốn lượt 74", "ở đầu mười ba lượt 74", 1)
          .replace("DONE 22, OPEN 36, IN_PROGRESS 1", "DONE 22, OPEN 37, IN_PROGRESS 0", 1)
          .replace("| 15. Stop, rollback, handoff |", "| 16. Stop, rollback, handoff |", 1))
assert seeded != text
target = W / "tmp" / "r87_preview_seeded.txt"
target.write_text(seeded, encoding="utf-8")
run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r87_check.py"), str(repo), str(W), "--file", str(target)], capture_output=True, text=True, encoding="utf-8")
bad_lines = [line for line in run.stdout.split("\n") if line.startswith("BAD ")]
print(f"seed exit={run.returncode} | BAD count={len(bad_lines)}")
for line in bad_lines:
    print("  ", line)
sys.exit(0 if run.returncode != 0 and len(bad_lines) >= 5 else 1)

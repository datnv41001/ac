"""r116 helper: after the stub/real item commit exists in the rehearsal clone, put its short hash into the first line of the
default-suite log (the placeholder `tree 000000000000` stands there until the commit hash is known).
Usage: r116_rec_patchlog.py <W> <clone>"""
import subprocess
import sys
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
log = W / "tmp" / "r116-w" / "logs" / "AD-59b-default-1.log"
head = subprocess.run(["git", "-C", str(CLONE), "rev-parse", "--short=7", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
text = log.read_text(encoding="utf-8")
assert text.count("tree 000000000000 uncommitted=0") == 1, text.split("\n")[0]
log.write_text(text.replace("tree 000000000000", f"tree {head}", 1), encoding="utf-8", newline="\n")
print(f"default log first line now: {log.read_text(encoding='utf-8').splitlines()[0]}")

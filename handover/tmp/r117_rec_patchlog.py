"""r117 helper: after the item commit exists in the rehearsal clone, put its short hash into the first line of the default-suite
log and of the journey log (the placeholder `tree 000000000000` stands there until the commit hash is known).
Usage: r117_rec_patchlog.py <W> <clone>"""
import subprocess
import sys
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
head = subprocess.run(["git", "-C", str(CLONE), "rev-parse", "--short=7", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
for name in ("AD-59c-default-1.log", "AD-59c-journey-1.log"):
    log = W / "tmp" / "r117-w" / "logs" / name
    text = log.read_text(encoding="utf-8")
    assert text.count("tree 000000000000 uncommitted=0") == 1, (name, text.split("\n")[0])
    log.write_text(text.replace("tree 000000000000", f"tree {head}", 1), encoding="utf-8", newline="\n")
    print(f"{name} first line now: {log.read_text(encoding='utf-8').splitlines()[0]}")

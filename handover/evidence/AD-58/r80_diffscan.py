"""Run 80: the secret scan of the guard, measured again on the committed records diff. The guard of this run printed its line
«token and secret scan of the diff: clean» before its other lines and exited 0, but the log kept for the run was written through a
filter that drops every line holding the word «token», so that line is missing from the log. This script repeats the same two
assertions on `git diff HEAD~1 HEAD` and on the three committed files; the token is read from the run-begin output and never
printed. Read-only.
Usage: r80_diffscan.py <repo> <W> <name of the log holding this run's token>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W, begin = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
token = re.search(rb"token=(\S+)", (W / "logs" / begin).read_bytes()).group(1).decode("ascii")
assert len(token) >= 16


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


changed = git("show", "--name-only", "--format=", "HEAD").split()
diff = git("diff", "HEAD~1", "HEAD")
for name in changed:
    assert token not in (repo / name).read_text(encoding="utf-8"), f"token in {name}"
assert token not in diff
assert not re.search(r"postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", diff), "secret-like text in the diff"
print(f"token and secret scan of the committed records diff: clean ({len(changed)} files, {len(diff)} chars of diff)")

"""Run 92: read-only checks right before the real write. Prints booleans and short hashes only, never the lock token.
Usage: r92_prewrite.py <repo> <W> <expected short HEAD> <masked lock copy> <expected lock start>"""
import subprocess
import sys
import time
from pathlib import Path

repo, W, head, masked, started = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


real_lines = (W / "lab" / "RUN.lock").read_text(encoding="utf-8").splitlines()
lock_items = {line.split("=", 1)[0]: line.split("=", 1)[1] for line in real_lines if "=" in line}
token_lines = [line for line in real_lines if line.startswith("token=")]
# The masked copy keeps the item and the start, not the token; the token is compared with the run-begin record only.
masked_then = masked.read_text(encoding="utf-8")
begin = (W / "logs" / "AD-60a-run-begin.out").read_text(encoding="utf-8")
same_item = f"item={lock_items.get('item')} started={lock_items.get('started')}" in masked_then
own_token = len(token_lines) == 1 and len(token_lines[0]) > len("token=") and any(token_lines[0] in line for line in begin.splitlines())
print("lock item:", lock_items.get("item"), "| started:", lock_items.get("started"), "| token lines:", len(token_lines))
print("masked copy of run-begin holds the same item and start:", same_item, "| lock token line is in the run-begin record:", own_token)
status = git("status", "--porcelain")
tally = len((W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines())
folded = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
print("lock mtime:", time.strftime("%H:%M:%S", time.localtime((W / "lab" / "RUN.lock").stat().st_mtime)), "| now:", time.strftime("%H:%M:%S"))
print("HEAD:", git("rev-parse", "--short", "HEAD"), "== expected:", git("rev-parse", "--short", "HEAD") == head, "| branch:", git("rev-parse", "--abbrev-ref", "HEAD"))
print("backup HEAD.txt starts with HEAD:", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(head))
print("dirty files:", len(status.splitlines()), "| tally lines:", tally, "== folded:", folded, tally == folded)
ok = (same_item and own_token and lock_items.get("item") == "AD-60" and lock_items.get("started") == started and not status and tally == folded
      and git("rev-parse", "--short", "HEAD") == head and git("rev-parse", "--abbrev-ref", "HEAD") == "main")
print("PRE-WRITE OK:", ok)
sys.exit(0 if ok else 1)

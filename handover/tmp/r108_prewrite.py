"""Run 108: read-only checks right before the real write (the checks of run 107, for a run that changes no code but adds one
document). Prints booleans and short hashes only, never the lock token.
Usage: r108_prewrite.py <repo> <W> <expected short HEAD> <expected backup HEAD> <masked lock copy> <expected lock start> <expected tally> <expected folded>"""
import subprocess
import sys
import time
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
head, backup_head, masked, started = sys.argv[3], sys.argv[4], Path(sys.argv[5]), sys.argv[6]
exp_tally, exp_folded = int(sys.argv[7]), int(sys.argv[8])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


real_lines = (W / "lab" / "RUN.lock").read_text(encoding="utf-8").splitlines()
lock_items = {line.split("=", 1)[0]: line.split("=", 1)[1] for line in real_lines if "=" in line}
token_lines = [line for line in real_lines if line.startswith("token=")]
copy_lines = masked.read_text(encoding="utf-8").splitlines()
begin = (W / "logs" / "AD-60o-run-begin.out").read_text(encoding="utf-8")
# The masked copy of this run keeps the lines of the lock file with the token masked.
same_item = (copy_lines[:2] == [f"item={lock_items.get('item')}", f"started={lock_items.get('started')}"]
             and len(copy_lines) >= 3 and any(line.startswith("token=") and len(line) > len("token=") for line in copy_lines[2:]))
own_token = len(token_lines) == 1 and len(token_lines[0]) > len("token=") and any(token_lines[0] in line for line in begin.splitlines())
print("lock item:", lock_items.get("item"), "| started:", lock_items.get("started"), "| token lines:", len(token_lines), "| copy lines:", len(copy_lines))
print("masked copy of run-begin holds the same item and start:", same_item, "| lock token line is in the run-begin record:", own_token)
status = git("status", "--porcelain")
tally = len([line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()])
folded = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
print("lock mtime:", time.strftime("%H:%M:%S", time.localtime((W / "lab" / "RUN.lock").stat().st_mtime)), "| now:", time.strftime("%H:%M:%S", time.localtime()))
print("HEAD:", git("rev-parse", "--short", "HEAD"), "== expected:", git("rev-parse", "--short", "HEAD") == head, "| branch:", git("rev-parse", "--abbrev-ref", "HEAD"))
bk_ok = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(backup_head)
print("backup HEAD.txt starts with the HEAD of the tree before this run:", bk_ok)
print("dirty files:", len(status.splitlines()), "| tally lines:", tally, "==", exp_tally, "| folded:", folded, "==", exp_folded)
doccheck = (W / "logs" / "AD-60o-doccheck.out").read_text(encoding="utf-8")
files = git("diff", "--name-only", "0a26104", "HEAD").splitlines()
facts = ("RESULT: names 228/228; statement checks 17 ok, 0 failed" in doccheck
         and (W / "tmp" / "r108-ledger-read.txt").read_text(encoding="utf-8").startswith("LINES READ: 509")
         and (repo / "docs" / "INFLUENCE-OPERATIONS.md").exists() and "docs/INFLUENCE-OPERATIONS.md" in git("show", "--name-only", "--format=", head)
         and files and all(name.startswith("docs/") for name in files))
print("document check, reader's report, document at HEAD and code tree equal to the tree of the floor:", facts, "| files since the floor:", len(files))
ok = (same_item and own_token and lock_items.get("item") == "AD-60" and lock_items.get("started") == started
      and not status and tally == exp_tally and folded == exp_folded and bk_ok and facts
      and git("rev-parse", "--short", "HEAD") == head and git("rev-parse", "--abbrev-ref", "HEAD") == "main")
print("PRE-WRITE OK:", ok)
sys.exit(0 if ok else 1)

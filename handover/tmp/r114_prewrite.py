"""Run 114: read-only checks right before the real write (the writing run of the closing: the item commit holds the three documents,
no test ran, the final dry run was complete and read). Prints booleans and short hashes only, never the lock token.
Usage: r114_prewrite.py <repo> <W> <expected short HEAD> <expected backup HEAD> <masked lock copy> <expected lock start> <expected tally> <expected folded>"""
import ast
import re
import subprocess
import sys
import time
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
head, backup_head, masked, started = sys.argv[3], sys.argv[4], Path(sys.argv[5]), sys.argv[6]
exp_tally, exp_folded = int(sys.argv[7]), int(sys.argv[8])
LOGS, TMP = W / "logs", W / "tmp"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


real_lines = (W / "lab" / "RUN.lock").read_text(encoding="utf-8").splitlines()
lock_items = {line.split("=", 1)[0]: line.split("=", 1)[1] for line in real_lines if "=" in line}
token_lines = [line for line in real_lines if line.startswith("token=")]
copy_lines = masked.read_text(encoding="utf-8").splitlines()
same_item = (copy_lines[:2] == [f"item={lock_items.get('item')}", f"started={lock_items.get('started')}"]
             and len(copy_lines) == 3 and copy_lines[2].startswith("token=") and len(copy_lines[2]) > len("token="))
begin = (LOGS / "AD-60u-run-begin.out").read_text(encoding="utf-8")
own_token = len(token_lines) == 1 and len(token_lines[0]) > len("token=") and any(token_lines[0] in line for line in begin.splitlines())
print("lock item:", lock_items.get("item"), "| started:", lock_items.get("started"), "| token lines:", len(token_lines), "| copy lines:", len(copy_lines))
print("masked copy holds the same item and start:", same_item, "| lock token line is in the run-begin record:", own_token)
status = git("status", "--porcelain")
tally = len([line for line in (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()])
folded = int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip())
now = time.strftime("%H:%M:%S")
mtime = (W / "lab" / "RUN.lock").stat().st_mtime
lock_age = int((time.time() - mtime) // 60)
print("lock mtime:", time.strftime("%H:%M:%S", time.localtime(mtime)), "| now:", now, "| lock age minutes:", lock_age)
print("HEAD:", git("rev-parse", "--short", "HEAD"), "== expected:", git("rev-parse", "--short", "HEAD") == head, "| branch:", git("rev-parse", "--abbrev-ref", "HEAD"))
bk_ok = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(backup_head)
print("backup HEAD.txt starts with the HEAD of the tree before this run:", bk_ok)
print("dirty files:", len(status.splitlines()), "| tally lines:", tally, "==", exp_tally, "| folded:", folded, "==", exp_folded)
since = git("rev-list", f"{backup_head}..HEAD").split()
subject = git("log", "-1", "--format=%s", head)
one_item = (len(since) == 1 and subject.startswith("AD-60 closed at L3 in lab")
            and git("show", "--name-only", "--format=", head).split() == ["docs/IMPLEMENTATION_STATUS.md", "docs/INFLUENCE-OPERATIONS.md", "docs/PR9-TRACEABILITY.md"])
print("one commit since the records of run 113 and it holds exactly the three documents of the item:", one_item)
pre, post = text(TMP / "r114-doccheck-pre.out"), text(TMP / "r114-doccheck-post.out")
M = re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", post)
docs_ok = bool(pre == post and M is not None and M.group(1) == M.group(2) and M.group(4) == "0" and text(W / "evidence" / "AD-60" / "doccheck-114.txt") == post
               and not re.search(r"^FAIL ", post, re.M) and "Traceback" not in post)
print("document check: before the commit == after the commit == the evidence copy; names", M.group(1) if M else None, "of", M.group(2) if M else None, "| statements ok", M.group(3) if M else None, "| failed", M.group(4) if M else None, "|", docs_ok)
# the final dry run: complete, zero problems, on the real tree with the item commit
final = text(TMP / "r114-dry-final.out")
dry_ok = (final.rstrip().endswith("dry run complete\nexit 0") and "problems 0" in final and "Traceback" not in final and head in text(TMP / "r114-dry-final.out"))
print("final dry run complete with zero problems:", dry_ok)
# the preview was read after the final dry run: the reading file is newer than the preview and than the dry-run output
preview, reading = TMP / "r114_preview.txt", TMP / "r114-read-w.txt"
read_ok = reading.exists() and preview.exists() and reading.stat().st_mtime >= preview.stat().st_mtime and reading.stat().st_mtime >= (TMP / "r114-dry-final.out").stat().st_mtime
print("preview read after the final dry run:", read_ok, "| reading lines:", len(reading.read_text(encoding="utf-8").split("\n")) if reading.exists() else None)
wrapped = text(TMP / "r114-ledger-w.txt").split("\n")  # counted like the reader counts (interior empty lines kept)
while wrapped and wrapped[-1] == "":
    wrapped.pop()
report = text(TMP / "r114-ledger-read.txt")
reader_ok = report.startswith("LINES READ: ") and int(report.split("\n")[0].split(": ")[1]) in (len(wrapped), len(wrapped) + 1)
print(f"reader's report names the wrapped lines of the ledger ({len(wrapped)}):", reader_ok)
ok = (same_item and own_token and lock_items.get("item") == "AD-60" and lock_items.get("started") == started and dry_ok and read_ok and reader_ok and docs_ok
      and not status and tally == exp_tally and folded == exp_folded and bk_ok and one_item
      and git("rev-parse", "--short", "HEAD") == head and git("rev-parse", "--abbrev-ref", "HEAD") == "main")
print("PRE-WRITE OK:", ok, "| lock age minutes at this check:", lock_age)
sys.exit(0 if ok else 1)

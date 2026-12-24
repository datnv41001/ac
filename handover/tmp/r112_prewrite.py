"""Run 112: read-only checks right before the real write (a documentation run: one commit of the two status documents since the records
of run 111). Prints booleans and short hashes only, never the lock token.
Usage: r112_prewrite.py <repo> <W> <expected short HEAD> <expected backup HEAD> <masked lock copy> <expected lock start> <expected tally> <expected folded>"""
import subprocess
import sys
import time
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
head, backup_head, masked, started = sys.argv[3], sys.argv[4], Path(sys.argv[5]), sys.argv[6]
exp_tally, exp_folded = int(sys.argv[7]), int(sys.argv[8])
DOCS = ["docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"]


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
begin = (W / "logs" / "AD-60s-run-begin.out").read_text(encoding="utf-8")
own_token = len(token_lines) == 1 and len(token_lines[0]) > len("token=") and any(token_lines[0] in line for line in begin.splitlines())
print("lock item:", lock_items.get("item"), "| started:", lock_items.get("started"), "| token lines:", len(token_lines), "| copy lines:", len(copy_lines))
print("masked copy holds the same item and start:", same_item, "| lock token line is in the run-begin record:", own_token)
status = git("status", "--porcelain")
tally = len([line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()])
folded = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
print("lock mtime:", time.strftime("%H:%M:%S", time.localtime((W / "lab" / "RUN.lock").stat().st_mtime)), "| now:", time.strftime("%H:%M:%S", time.localtime()))
print("HEAD:", git("rev-parse", "--short", "HEAD"), "== expected:", git("rev-parse", "--short", "HEAD") == head, "| branch:", git("rev-parse", "--abbrev-ref", "HEAD"))
bk_ok = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(backup_head)
print("backup HEAD.txt starts with the HEAD of the tree before this run:", bk_ok)
print("dirty files:", len(status.splitlines()), "| tally lines:", tally, "==", exp_tally, "| folded:", folded, "==", exp_folded)
# one commit since the records of run 111: the two status documents only
since = git("rev-list", "--reverse", f"{backup_head}..HEAD").split("\n")
commit_files = git("show", "--name-only", "--format=", head).split("\n")
print("commits since the previous records:", len(since), "| first:", since[0][:7] if since else None, "| files of the item commit:", commit_files)
item_ok = len(since) == 1 and since[0].startswith(head) and commit_files == DOCS and git("log", "-1", "--format=%s", head).startswith("AD-60 status line:")
# the document check ran on the working tree before the commit, and on the committed tree after it (log and evidence copy): the same result
dc_pre, dc_log, dc_copy = text(W / "tmp" / "r112-doccheck-pre.out"), text(W / "logs" / "AD-60s-doccheck.out"), text(W / "evidence" / "AD-60" / "doccheck-112.txt")
RESULT = "RESULT: names 28 of 28 names found; statement checks 17 ok, 0 failed"
dc_ok = dc_pre == dc_log == dc_copy and dc_log.rstrip().endswith(RESULT) and "FAIL" not in dc_log and "MISSING" not in dc_log
shape = text(W / "logs" / "AD-60s-docshape-doc.out")
shape_ok = shape.count("HEAD {'rows':") == 2 and "HEAD {'rows': 77, 'unterminated': 0" in shape and "now {'rows': 77, 'unterminated': 0" in shape and "HEAD {'rows': 124, 'unterminated': 0" in shape and "now {'rows': 124, 'unterminated': 0" in shape
# the differences of the two documents are the ones read on the rehearsal copy: the same spans
same_spans = text(W / "tmp" / "r112-doc-spans.out") == text(W / "tmp" / "r112-rehearsal-impl-spans.out") + text(W / "tmp" / "r112-rehearsal-pr9-spans.out")
print("item commit holds the two status documents only:", item_ok, "| document check 28/28 names, 17 checks, same output before and after the commit:", dc_ok, "| shape check on the committed documents:", shape_ok, "| differences equal the ones read on the rehearsal copy:", same_spans)
wrapped = text(W / "tmp" / "r112-ledger-w.txt").split("\n")  # counted like the reader counts (interior empty lines kept)
while wrapped and wrapped[-1] == "":
    wrapped.pop()
reader_ok = text(W / "tmp" / "r112-ledger-read.txt").startswith(f"LINES READ: {len(wrapped)}")
print(f"reader's report names the wrapped lines of the ledger ({len(wrapped)}):", reader_ok)
ok = (same_item and own_token and lock_items.get("item") == "AD-60" and lock_items.get("started") == started
      and not status and tally == exp_tally and folded == exp_folded and bk_ok and item_ok and dc_ok and shape_ok and same_spans and reader_ok
      and git("rev-parse", "--short", "HEAD") == head and git("rev-parse", "--abbrev-ref", "HEAD") == "main")
print("PRE-WRITE OK:", ok)
sys.exit(0 if ok else 1)

"""Run 110: read-only checks right before the real write (a page run: one sheet commit, then one item commit of two files).
Prints booleans and short hashes only, never the lock token.
Usage: r110_prewrite.py <repo> <W> <expected short HEAD> <expected backup HEAD> <masked lock copy> <expected lock start> <expected tally> <expected folded> <suite mode: done|partial>"""
import subprocess
import sys
import time
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
head, backup_head, masked, started = sys.argv[3], sys.argv[4], Path(sys.argv[5]), sys.argv[6]
exp_tally, exp_folded = int(sys.argv[7]), int(sys.argv[8])
mode = sys.argv[9]
SHEET = "3831068"
FILES = ["app/static/influence-desk.js", "tests/browser_influence_execution.py"]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def log(name):
    return (W / "logs" / f"AD-60q-{name}.log").read_text(encoding="utf-8")


real_lines = (W / "lab" / "RUN.lock").read_text(encoding="utf-8").splitlines()
lock_items = {line.split("=", 1)[0]: line.split("=", 1)[1] for line in real_lines if "=" in line}
token_lines = [line for line in real_lines if line.startswith("token=")]
# The masked copy of this run keeps the three lines of the lock file with the token masked.
copy_lines = masked.read_text(encoding="utf-8").splitlines()
same_item = (copy_lines[:2] == [f"item={lock_items.get('item')}", f"started={lock_items.get('started')}"]
             and len(copy_lines) == 3 and copy_lines[2].startswith("token=") and len(copy_lines[2]) > len("token="))
begin = (W / "logs" / "AD-60q-run-begin.out").read_text(encoding="utf-8")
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
# two commits since the records of run 109: the sheet (ledger only), then the item commit (exactly the two files)
since = git("rev-list", "--reverse", f"{backup_head}..HEAD").split("\n")
sheet_files = git("show", "--name-only", "--format=", since[0]).split("\n") if since else []
commit_files = git("show", "--name-only", "--format=", head).split("\n")
print("commits since the previous records:", len(since), "| first:", since[0][:7] if since else None, "| sheet files:", len(sheet_files), "| files of the item commit:", len(commit_files))
commits_ok = (len(since) == 2 and since[0].startswith(SHEET) and sheet_files == ["docs/AMC-AUTO-DEV-LEDGER.md"]
              and since[1].startswith(head) and sorted(commit_files) == sorted(FILES))
sheet_subject = git("show", "--format=%s", "--no-patch", since[0]) if since else ""
print("sheet commit subject starts 'AD-60 run 110 sheet':", sheet_subject.startswith("AD-60 run 110 sheet"))
# the suites of the run: the default suite on the clean tree of the item commit (ended, or still running at the closing); the journeys green after the red run
suite = log("default").rstrip().split("\n")
first_ok = suite[0].startswith(f"tree {head} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
done = first_ok and suite[-2] == "pytest exit=0" and suite[-1].startswith("suite end ") and " failed" not in "\n".join(suite[-4:])
if mode == "done":
    suite_ok = done
else:  # the closing of a run whose default suite has not ended: the log has no end line (the run is reported as not done)
    suite_ok = first_ok and not any(line.startswith("suite end ") or line.startswith("pytest exit=") for line in suite) and not done
red = log("journey-red")
all_j = log("journeys-all-1").rstrip().split("\n")
brief = log("journey-brief").rstrip().split("\n")
journeys_ok = ("1 failed" in red and "withdraw" in red and all_j[-2] == "pytest exit=0" and "5 passed" in all_j[-3]
               and brief[-2] == "pytest exit=0" and "1 passed" in brief[-3])
ruff_ok = "All checks passed!" in log("ruff")
print(f"mode {mode}: default suite log as expected:", suite_ok, "| journeys green after the red run:", journeys_ok, "| ruff:", ruff_ok)
report = (W / "tmp" / "r110-ledger-read.txt").read_text(encoding="utf-8")
wrapped = (W / "tmp" / "r110-ledger-w.txt").read_text(encoding="utf-8").split("\n")  # counted like the reader counts (interior empty lines kept)
while wrapped and wrapped[-1] == "":
    wrapped.pop()
print("reader's report names the wrapped lines of the ledger:", report.startswith(f"LINES READ: {len(wrapped)}"), "|", len(wrapped))
ok = (same_item and own_token and lock_items.get("item") == "AD-60" and lock_items.get("started") == started
      and not status and tally == exp_tally and folded == exp_folded and bk_ok and commits_ok and sheet_subject.startswith("AD-60 run 110 sheet")
      and suite_ok and journeys_ok and ruff_ok and report.startswith(f"LINES READ: {len(wrapped)}")
      and git("rev-parse", "--short", "HEAD") == head and git("rev-parse", "--abbrev-ref", "HEAD") == "main")
print("PRE-WRITE OK:", ok)
sys.exit(0 if ok else 1)

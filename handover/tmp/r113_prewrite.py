"""Run 113: read-only checks right before the real write (a measurement run: no commit since the records of run 112, no document
changed; the two arms have ended; the final dry run was complete and read). Prints booleans and short hashes only, never the lock token.
Usage: r113_prewrite.py <repo> <W> <expected short HEAD> <expected backup HEAD> <masked lock copy> <expected lock start> <expected tally> <expected folded>"""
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
begin = (LOGS / "AD-60t-run-begin.out").read_text(encoding="utf-8")
own_token = len(token_lines) == 1 and len(token_lines[0]) > len("token=") and any(token_lines[0] in line for line in begin.splitlines())
print("lock item:", lock_items.get("item"), "| started:", lock_items.get("started"), "| token lines:", len(token_lines), "| copy lines:", len(copy_lines))
print("masked copy holds the same item and start:", same_item, "| lock token line is in the run-begin record:", own_token)
status = git("status", "--porcelain")
tally = len([line for line in (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()])
folded = int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip())
now = time.strftime("%H:%M:%S")
lock_age = int((time.time() - (W / "lab" / "RUN.lock").stat().st_mtime) // 60)
print("lock mtime:", time.strftime("%H:%M:%S", time.localtime((W / "lab" / "RUN.lock").stat().st_mtime)), "| now:", now, "| lock age minutes:", lock_age)
print("HEAD:", git("rev-parse", "--short", "HEAD"), "== expected:", git("rev-parse", "--short", "HEAD") == head, "| branch:", git("rev-parse", "--abbrev-ref", "HEAD"))
bk_ok = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(backup_head)
print("backup HEAD.txt starts with the HEAD of the tree before this run:", bk_ok)
print("dirty files:", len(status.splitlines()), "| tally lines:", tally, "==", exp_tally, "| folded:", folded, "==", exp_folded)
since = git("rev-list", f"{backup_head}..HEAD").split()
subject = git("log", "-1", "--format=%s", head)
no_item = len(since) == 0 and subject.startswith("AD-60 run 112 records") and git("show", "--name-only", "--format=", head).split() == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
print("no commit since the previous records and the last commit is the records of run 112 (three record documents):", no_item)
# the two arms have ended
pg_exit = text(LOGS / "AD-60t-pg-full-1.exit").strip()
jl = text(LOGS / "AD-60t-journeys-lab-1.log")
arms = re.fullmatch(r"exit [0-3]", pg_exit) is not None and "pytest exit=" in jl and re.search(r"^journeys end \d\d:\d\d:\d\d$", jl, re.M) is not None
print("PostgreSQL suite exit file:", pg_exit, "| lab journeys log has its end line:", "journeys end" in jl, "| both arms ended:", arms)
# the final dry run: complete, zero problems, not provisional, and its facts are those of the real logs
final = text(TMP / "r113-dry-final.out")
first = final.split("\n")[0]
facts = ast.literal_eval(first) if first.startswith("{") else {}
pg = facts.get("pg", {})
dry_ok = (final.rstrip().endswith("dry run complete\nexit 0") and "problems 0" in final and "'provisional': False" in first and facts.get("run") == 113
          and facts.get("code") == head and pg.get("pg_started") == "13:58" and len(facts.get("journeys", {})) == 5)
print("final dry run complete with zero problems, not provisional, facts from HEAD:", dry_ok, "| pg ended:", pg.get("pg_ended"), "| lab journeys ended:", facts.get("lab_journeys", {}).get("jl_ended"))
# the preview was read after the final dry run: the reading file is newer than the preview and names the same row count
preview, reading = TMP / "r113_preview.txt", TMP / "r113-read-w.txt"
read_ok = reading.exists() and preview.exists() and reading.stat().st_mtime >= preview.stat().st_mtime and reading.stat().st_mtime >= (TMP / "r113-dry-final.out").stat().st_mtime
print("preview read after the final dry run:", read_ok, "| reading lines:", len(reading.read_text(encoding="utf-8").split("\n")) if reading.exists() else None)
wrapped = text(TMP / "r113-ledger-w.txt").split("\n")  # counted like the reader counts (interior empty lines kept)
while wrapped and wrapped[-1] == "":
    wrapped.pop()
reader_ok = text(TMP / "r113-ledger-read.txt").startswith(f"LINES READ: ") and int(text(TMP / "r113-ledger-read.txt").split("\n")[0].split(": ")[1]) in (len(wrapped), len(wrapped) + 1)
print(f"reader's report names the wrapped lines of the ledger ({len(wrapped)}):", reader_ok)
ok = (same_item and own_token and lock_items.get("item") == "AD-60" and lock_items.get("started") == started and arms and dry_ok and read_ok and reader_ok
      and not status and tally == exp_tally and folded == exp_folded and bk_ok and no_item
      and git("rev-parse", "--short", "HEAD") == head and git("rev-parse", "--abbrev-ref", "HEAD") == "main")
print("PRE-WRITE OK:", ok, "| lock age minutes at this check:", lock_age)
sys.exit(0 if ok else 1)

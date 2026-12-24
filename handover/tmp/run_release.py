"""Close one scheduled run: write the receipt first, then release this run's own lock with its own token.

Usage: run_release.py <repo> <W> <item> <evidence folder name> <text file> [<name of the log holding this run's token>]
The text file holds two UTF-8 lines, the title and the note of the receipt. They travel in a file because a
non-ASCII command line of this process makes ``auto_lab.py run-status`` fail under Python's UTF-8 mode (AD-47).
The token is read from logs/<item>-run-begin.out (or the log named as the sixth argument) and compared with the lock file; it is never printed or written.
The receipt is appended before the release, so a failed release still leaves its trace.
"""

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO, W, ITEM, FOLDER, TEXT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5])
TOKEN_LOG = sys.argv[6] if len(sys.argv) > 6 else f"{ITEM}-run-begin.out"  # a run that keeps its own log names states the file holding its token
TITLE, NOTE = TEXT.read_text(encoding="utf-8").strip().splitlines()[:2]
PY = sys.executable  # run with the pinned interpreter
ENV = ["--env-file", str(W / "lab" / "auto.env")]
receipt = W / "evidence" / FOLDER / "close-receipt.txt"


def lab(*args):
    return subprocess.run([PY, "-X", "utf8", "scripts/auto_lab.py", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8")


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True, encoding="utf-8").stdout.strip()


head, backup = git("rev-parse", "HEAD"), (W / "backup" / "HEAD.txt").read_text().strip()
clean = not git("status", "--short")
status = lab("run-status", *ENV)
first = status.stdout.splitlines()[0]
if status.returncode != 0:  # keep the tool's failure for the record; it holds no secret
    (W / "logs" / f"{ITEM}-run-status-defect.log").write_text(status.stderr, encoding="utf-8")
assert status.returncode == 0, (status.returncode, status.stderr.strip()[:200])
assert f"item={ITEM} " in first, first  # still this run's lock
token = re.search(r"^token=(\S+)$", (W / "logs" / TOKEN_LOG).read_text().strip(), flags=re.M).group(1)
in_lock = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "lab" / "RUN.lock").read_text(encoding="utf-8", errors="replace")).group(1)
procs = subprocess.run([PY, "-X", "utf8", str(W / "tmp" / "pytest_procs.py")], capture_output=True, text=True).stdout.strip()
assert head == backup and clean and token == in_lock and procs == "0", (head == backup, clean, token == in_lock, procs)
lines = ["", f"=== {TITLE}", f"xác nhận lúc {now()}", f"git rev-parse HEAD: {head}", f"backup/HEAD.txt:    {backup}", "trùng khít: yes",
         "cây sạch sau commit ghi sổ: yes", "scripts/auto_backup.py --folder $W/backup", f"backup holds {backup}",
         f"khóa trước khi nhả (dòng đầu của run-status): {first}", "token của lượt này khớp token trong tệp khóa: yes (giá trị không ghi)",
         f"--- tiến trình pytest còn chạy: {procs}", NOTE]
receipt.parent.mkdir(parents=True, exist_ok=True)
with open(receipt, "a", encoding="utf-8", newline="\n") as handle:  # the trace exists before anything irreversible
    handle.write("\n".join(lines) + "\n")
ended = lab("run-end", "--token", token, *ENV)
after = [line for line in lab("run-status", *ENV).stdout.splitlines() if not line.startswith("python process:")]
closing = [f"nhả khóa lúc {datetime.now():%H:%M:%S} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát {ended.returncode}; công cụ trả: {ended.stdout.strip()}",
           "run-status sau đó: " + " | ".join(after), f"tệp lab/RUN.lock: {'còn tồn tại' if (W / 'lab' / 'RUN.lock').exists() else 'không còn'}"]
with open(receipt, "a", encoding="utf-8", newline="\n") as handle:
    handle.write("\n".join(closing) + "\n")
print("\n".join(lines + closing))

"""Close the eighth scheduled run: write the receipt, then release this run's own lock with its own token.

Usage: m1b_close.py <W>
The token is read from the run-begin output and compared with the lock file; it is never printed or written.
"""

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W = Path(sys.argv[1])
REPO, PY = W / "main", sys.executable  # run with the pinned interpreter
LOGS, EVIDENCE = W / "logs", W / "evidence" / "M1"
ENV = ["--env-file", str(W / "lab" / "auto.env")]


def lab(*args):
    return subprocess.run([PY, "-X", "utf8", "scripts/auto_lab.py", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8")


def stamp():
    return datetime.now().strftime("%H:%M:%S")


head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
backup = (W / "backup" / "HEAD.txt").read_text().strip()
clean = not subprocess.run(["git", "-C", str(REPO), "status", "--short"], capture_output=True, text=True, check=True).stdout.strip()
status = lab("run-status", *ENV)
assert status.returncode == 0, status.returncode
first = status.stdout.splitlines()[0]
assert "item=M1" in first and "started=2026-12-11T15:53:28" in first, first  # still this run's lock
token = re.search(r"^token=(\S+)$", (LOGS / "M1b-run-begin.out").read_text().strip(), flags=re.M).group(1)
in_lock = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "lab" / "RUN.lock").read_text(encoding="utf-8", errors="replace")).group(1)
procs = subprocess.run([PY, "-X", "utf8", str(W / "tmp" / "pytest_procs.py")], capture_output=True, text=True).stdout.strip()
assert head == backup and token == in_lock and procs == "0" and clean, (head == backup, token == in_lock, procs, clean)
receipt = [
    "",
    "=== M1 lần hai · lượt định kỳ thứ tám, khóa lấy lúc 15:53:28",
    f"ghi lúc {datetime.now():%Y-%m-%d %H:%M:%S}",
    f"git rev-parse HEAD: {head}",
    f"backup/HEAD.txt:    {backup}",
    "trùng khít: yes",
    "cây sạch sau commit ghi sổ: yes",
    "commit mã: không có; cây mã bằng commit 00813fafbb5586b88c833c8217b06c3fe1f76728",
    "scripts/auto_backup.py --folder $W/backup",
    "backup holds " + head,
    "khóa trước khi nhả (dòng đầu của run-status): " + first,
    "token của lượt này khớp token trong tệp khóa: yes (giá trị không ghi)",
    "--- tiến trình pytest còn chạy: " + procs,
]
ended = lab("run-end", "--token", token, *ENV)
after = lab("run-status", *ENV).stdout.strip().splitlines()
assert ended.returncode == 0 and after == ["run lock: none"], (ended.returncode, ended.stdout.strip(), after)
receipt.append(f"nhả khóa lúc {stamp()} bằng token của chính lượt này (run-end; không gọi run-revoke): {' | '.join(after)}")
receipt.append("ghi chú: lượt định kỳ 18:41:56 gặp khóa này lúc 173 phút tuổi và được ghi một dòng BLOCKED vào logs/run-tally.log")
with open(EVIDENCE / "close-receipt.txt", "a", encoding="utf-8", newline="\n") as handle:
    handle.write("\n".join(receipt) + "\n")
print("\n".join(receipt))

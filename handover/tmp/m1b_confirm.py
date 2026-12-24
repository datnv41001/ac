"""Write the close receipt of the eighth scheduled run after its lock was released.

Usage: m1b_confirm.py <W>
The release happened in the step before (run-end with this run's own token answered "run lock released");
that script's last assertion was too strict and skipped the receipt. This only reads and appends the receipt.
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

W = Path(sys.argv[1])
REPO, PY = W / "main", sys.executable  # run with the pinned interpreter
EVIDENCE = W / "evidence" / "M1"
ENV = ["--env-file", str(W / "lab" / "auto.env")]

status = subprocess.run([PY, "-X", "utf8", "scripts/auto_lab.py", "run-status", *ENV], cwd=REPO, capture_output=True, text=True,
                        encoding="utf-8").stdout.splitlines()
assert status and status[0] == "run lock: none", status[0]
assert not (W / "lab" / "RUN.lock").exists()
head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
backup = (W / "backup" / "HEAD.txt").read_text().strip()
clean = not subprocess.run(["git", "-C", str(REPO), "status", "--short"], capture_output=True, text=True, check=True).stdout.strip()
procs = subprocess.run([PY, "-X", "utf8", str(W / "tmp" / "pytest_procs.py")], capture_output=True, text=True).stdout.strip()
assert head == backup and clean and procs == "0", (head == backup, clean, procs)
receipt = [
    "",
    "=== M1 lần hai · lượt định kỳ thứ tám, khóa lấy lúc 15:53:28",
    f"xác nhận lúc {datetime.now():%Y-%m-%d %H:%M:%S}",
    f"git rev-parse HEAD: {head}",
    f"backup/HEAD.txt:    {backup}",
    "trùng khít: yes",
    "cây sạch sau commit ghi sổ: yes",
    "commit mã: không có; cây mã bằng commit 00813fafbb5586b88c833c8217b06c3fe1f76728",
    "scripts/auto_backup.py --folder $W/backup",
    "backup holds " + head,
    "khóa trước khi nhả (đã đối chiếu trong bước trước khi gọi run-end): item=M1, started=2026-12-11T15:53:28; token của lượt này khớp token trong tệp khóa (giá trị không ghi)",
    "nhả khóa bằng run-end với token của chính lượt này (không gọi run-revoke); công cụ trả 'run lock released' với mã thoát 0",
    "run-status sau đó: " + " | ".join(line for line in status if not line.startswith("python process:")),
    "tệp lab/RUN.lock: không còn",
    "--- tiến trình pytest còn chạy: " + procs,
    "ghi chú: lượt định kỳ 18:41:56 gặp khóa này lúc 173 phút tuổi (do phiên đứng yên từ 16:35 tới 18:42) và được ghi một dòng BLOCKED vào logs/run-tally.log; khóa không bị thu hồi",
]
with open(EVIDENCE / "close-receipt.txt", "a", encoding="utf-8", newline="\n") as handle:
    handle.write("\n".join(receipt) + "\n")
print("\n".join(receipt))

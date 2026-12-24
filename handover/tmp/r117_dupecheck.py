"""Run 117: count phrases in the ledger of a commit and in its parent (a doubled passage shows as +1); print the context of the
checkpoint's occurrences. Usage: r117_dupecheck.py <repo> <commit>"""
import subprocess
import sys

repo, commit = sys.argv[1], sys.argv[2]
NEEDLES = [
    "lưu trữ phần E).",
    "bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi chủ dự án quyết",
    "không tự tạo lịch mới",
    "Chưa có người chấm.",
    "đè nó lên", "hành trình ở `tests/browser_billing.py`)",
]


def ledger(rev):
    return subprocess.run(["git", "-C", repo, "show", f"{rev}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8")


old, new = ledger(commit + "~1"), ledger(commit)
for needle in NEEDLES:
    print(f"{needle[:60]!r}: parent {old.count(needle)} -> commit {new.count(needle)}")
# the checkpoint paragraph of the new ledger, sentences that stand twice inside it
row = next(line for line in new.split("\n") if line.startswith("**Checkpoint cho lượt kế"))
head = row[row.index("Việc ưu tiên"):row.index("Việc ưu tiên") + 1500]
print("--- head of «Việc ưu tiên» in the checkpoint:")
print(head)
parts, seen = head.replace("; ", ". ").split(". "), []
for part in parts:
    if len(part) > 40 and part in seen:
        print("STANDS TWICE:", part[:160])
    seen.append(part)

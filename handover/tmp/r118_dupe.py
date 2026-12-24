"""Run 118: count phrases of this run in the ledger of a commit and in its parent (a doubled passage shows as +1); also print the
sentences of the changed rows that stand twice inside one row. Complements r117_dupecheck.py with the needles of run 118.
Usage: r118_dupe.py <repo> <commit>"""
import subprocess
import sys

repo, commit = sys.argv[1], sys.argv[2]
NEEDLES = [
    "hành trình nghiệm thu cố định",
    "số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab",
    "phép thử về cuộc đua",
    "một cuộc đua, ba lỗi khác loại",
    "mười đột biến nhánh `except`",
    "fixture `lab`",
    "003_balance.sql",
    "lượt 119",
    "bổ sung trường 8, trường 9, trường 11",
    "bốn phép thử mới chỉ chạy trên lab",
    "lượt thứ ba mươi",
    "9 quyết định ở lưu trữ phần B",
    "phép thử và đột biến của một phần đã mở",
]


def ledger(rev):
    return subprocess.run(["git", "-C", repo, "show", f"{rev}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8")


old, new = ledger(commit + "~1"), ledger(commit)
for needle in NEEDLES:
    delta = new.count(needle) - old.count(needle)
    print(f"{needle[:60]!r}: parent {old.count(needle)} -> commit {new.count(needle)} (+{delta})")
# sentences that stand twice inside one changed row of the new ledger
led_new = new.replace("\r\n", "\n").split("\n")
led_old = old.replace("\r\n", "\n").split("\n")
old_set = set(led_old)
for row in led_new:
    if row in old_set or not row.strip():
        continue
    parts, seen = row.replace("; ", ". ").split(". "), []
    for part in parts:
        if len(part) > 40 and part in seen:
            print(f"STANDS TWICE in a changed row ({row[:40]}...): {part[:160]}")
        seen.append(part)

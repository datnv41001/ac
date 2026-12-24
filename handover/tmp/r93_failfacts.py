"""Run 93: print the sub-conditions behind the two spot checks that failed. Read-only.
Usage: r93_failfacts.py <repo> <W>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads((W / "evidence" / "AD-60" / "closing-facts-93.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (W / "evidence" / "AD-60" / "labels-93.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"
CODE, D, F = FACTS["code"], FACTS["default"], FACTS


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def row(text, prefix):
    found = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


new = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
old = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
san, osan = row(new, "| Sàn test |"), row(old, "| Sàn test |")
head = f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {VDAY} trên cây sạch `{CODE}` (mã phần một của AD-60: `tests/test_influence_execution.py` 6 hàm, 11 thu thập, 5 đạt, 6 bỏ qua;"
print("SAN startswith:", san.startswith(head))
print("SAN head of row:", san[:200])
floor = f": {F['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {F['subtests']} subtest đạt (722,56 s). So với sàn trước đó (737 đạt, 452 bỏ qua): thêm 5 đạt và 6 bỏ qua"
print("SAN floor in row:", floor in san)
i = san.index("Trước đó, ")
want = "Trước đó, " + osan[len("| Sàn test | Mặc định (SQLite): chạy lại "):]
print("SAN chain equal:", san[i:] == want, "| new tail chars", len(san) - i, "| old remainder chars", len(want))
if san[i:] != want:
    a, b = san[i:], want
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    print("  first difference at", p, "| new:", repr(a[max(0, p - 40):p + 60]), "| old:", repr(b[max(0, p - 40):p + 60]))
print("SAN count of 'Trước đó, ':", san.count("Trước đó, "), "| in old:", osan.count("Trước đó, "))
cp = row(new, "**Checkpoint cho lượt kế")
cphead = (f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 94 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; mã phần một ở `{CODE}`, "
          "`influence_versions=[1, 2]`) và viết mã **phần hai: bản thảo và kiểm «giữ đúng phạm vi»** (`influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`).")
print("CP startswith:", cp.startswith(cphead))
print("CP head of row:", cp[:330])
for needle in ("bài học 141 của lượt 93", "`migrations/influence/003_drafts.sql` (`amc_acl.influence_versions=[1, 2, 3]`)", "của PR & Influence ở mức 2,",
               "`r88.py`, `r89.py` và `r93.py` (mẫu lượt viết mã của một hạng mục đã mở)",
               "Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 92 và lượt 93 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 94, không tự tạo lịch mới."):
    print("CP has", repr(needle[:48]), cp.count(needle))

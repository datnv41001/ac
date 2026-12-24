"""Run 100, read-only: the rows whose change should be exactly one append or one known swap are compared as whole strings with the
committed row (an equality, not a reading of diff fragments). Usage: r100_check_rows.py <repo> <preview>"""
import re
import subprocess
import sys
from pathlib import Path

repo, preview = Path(sys.argv[1]), Path(sys.argv[2])
text = preview.read_text(encoding="utf-8").split("\n")
new = []
name = None
for line in text:
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        name = line
    elif name == "LEDGER":
        new.append(line)
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")


def pair(prefix):
    a = [r for r in new if r.startswith(prefix)]
    b = [r for r in old if r.startswith(prefix)]
    assert len(a) == 1 and len(b) == 1, (prefix, len(a), len(b))
    return b[0], a[0]


ok = True
for field in ("| 10. Acceptance criteria |", "| 11. Test requirements |", "| 14. Required evidence |", "| 15. Stop, rollback, handoff |"):
    before, after = pair(field)
    head = before.rstrip()[:-1].rstrip()
    good = after.startswith(head + " ") and after.endswith(" |") and after[after.index(head + " ") + len(head) + 1:-2].strip() == after[after.index(head + " ") + len(head) + 1:-2]
    print(("ok" if good else "FAILED"), field, "| appended chars:", len(after) - len(before), "| appended text:", after[len(head) + 1:-2][:90] if good else after[:120])
    ok &= good
before, after = pair("| Kế tiếp |")
tail = "; Lượt 99 (22:04): review quản trị lần thứ 12 và lần rà 32 lần thứ ba, tám dòng lỗi thời của sổ sửa lại"
good = after == before[:-2].rstrip() + before[:-2].rstrip()[len(before[:-2].rstrip()) - 0:][before[:-2].rstrip().index(tail):][len(tail):] + "" if False else after.startswith(before[:-2].rstrip()) and after.endswith(" |") and after[len(before[:-2].rstrip()):].startswith("; Lượt 100 (")
print(("ok" if good else "FAILED"), "| Kế tiếp | appended:", after[len(before[:-2].rstrip()):][:400])
ok &= good
before, after = pair("| Sàn test |")
head = "Mặc định (SQLite): chạy lại ở lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` ("
m = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `152d649` \(.*?Trước đó, lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` \(", after)
good = bool(m) and after.replace(m.group(0), head, 1) == before
print(("ok" if good else "FAILED"), "| Sàn test | new head:", m.group(0)[:420] if m else None)
ok &= good
before, after = pair("| AD-60 |")
good = after == before.replace("còn giao diện phần một đến năm, tài liệu và đóng L3 | IN_PROGRESS |", after[after.index("giao diện phần một ở `152d649`"):], 1)
print(("ok" if good else "FAILED"), "| AD-60 | tail:", after[-260:])
ok &= good
before, after = pair("| Kiểm thử |")
good = after == before.replace("lượt 18:37 ngày 14/12/2026, cây `26253da`", "lượt " + re.search(r"lượt (\d\d:\d\d ngày \d\d/\d\d/\d{4}), cây `152d649`", after).group(1) + ", cây `152d649`", 1)
print(("ok" if good else "FAILED"), "| Kiểm thử |")
ok &= good
for label in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |"):
    before, after = pair(label)
    good = after == re.sub(r"^\| ([^|]+) \| \d+ \|", lambda m: m.group(0), before).replace(before.split("|")[2], after.split("|")[2], 1)
    print(("ok" if good else "FAILED"), label, before.split("|")[2].strip(), "->", after.split("|")[2].strip())
    ok &= good
print("RESULT:", "ok" if ok else "FAILED")
sys.exit(0 if ok else 1)

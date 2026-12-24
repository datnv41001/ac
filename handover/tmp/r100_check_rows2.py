"""Run 100, read-only: the rows whose change should be exactly one append or one known swap are compared as whole strings with the
committed row (an equality, not a reading of diff fragments). The preview holds the changed ledger lines only; sheet rows of the
committed ledger are taken inside the sheet of the item only.
Usage: r100_check_rows2.py <repo> <preview>"""
import re
import subprocess
import sys
from pathlib import Path

repo, preview = Path(sys.argv[1]), Path(sys.argv[2])
text = preview.read_text(encoding="utf-8").split("\n")
new, name = [], None
for line in text:
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        name = line
    elif name == "LEDGER":
        new.append(line)
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")


def sheet(rows):
    out, inside = [], False
    for row in rows:
        if row.startswith("### "):
            inside = row.startswith("### AD-60 ")
        if inside:
            out.append(row)
    return out


def pair(rows_a, rows_b, prefix):
    a = [r for r in rows_a if r.startswith(prefix)]
    b = [r for r in rows_b if r.startswith(prefix)]
    assert len(a) == 1 and len(b) == 1, (prefix, len(a), len(b))
    return b[0], a[0]


ok = True
old_sheet = sheet(old)
in_sheet = [r for r in new if any(r[:24] == o[:24] for o in old_sheet)]
print("changed ledger lines in the preview:", len([r for r in new if r.strip()]), "| of them inside the sheet of the item:", len(in_sheet))
for field in ("| 10. Acceptance criteria |", "| 11. Test requirements |", "| 14. Required evidence |", "| 15. Stop, rollback, handoff |"):
    before, after = pair(new, old_sheet, field)
    head = before.rstrip()[:-1].rstrip()
    added = after[len(head):-2] if after.startswith(head) and after.endswith(" |") else None
    good = added is not None and added.startswith(" ") and added.strip() != "" and added == " " + added.strip()
    print(("ok" if good else "FAILED"), field, "| chars before", len(before), "after", len(after), "grown by", len(after) - len(before), "| appended:", added if good else after[:160])
    ok &= good
before, after = pair(new, old, "| Kế tiếp |")
core = before.rstrip()[:-1].rstrip()
added = after[len(core):-2] if after.startswith(core) and after.endswith(" |") else None
good = added is not None and added.startswith("; Lượt 100 (")
print(("ok" if good else "FAILED"), "| Kế tiếp |", "| appended:", added[:700] if good else after[:200])
ok &= good
before, after = pair(new, old, "| Sàn test |")
old_head = "Mặc định (SQLite): chạy lại ở lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` ("
m = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `152d649` \(.*?Trước đó, lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` \(", after)
good = bool(m) and after.replace(m.group(0), old_head, 1) == before
print(("ok" if good else "FAILED"), "| Sàn test |", "| new head:", m.group(0) if m else None)
ok &= good
before, after = pair(new, old, "| AD-60 |")
old_tail = "còn giao diện phần một đến năm, tài liệu và đóng L3 | IN_PROGRESS |"
at = after.find("giao diện phần một ở `152d649`")
good = at > 0 and before.count(old_tail) == 1 and before.replace(old_tail, after[at:], 1) == after
print(("ok" if good else "FAILED"), "| AD-60 |", "| new tail:", after[at:] if at > 0 else None)
ok &= good
before, after = pair(new, old, "| Kiểm thử |")
m = re.search(r"lượt (\d\d:\d\d ngày \d\d/\d\d/\d{4}), cây `152d649`", after)
old_stem = "lượt 18:37 ngày 14/12/2026, cây `26253da`"
good = bool(m) and before.count(old_stem) == 1 and before.replace(old_stem, "lượt " + m.group(1) + ", cây `152d649`", 1) == after
print(("ok" if good else "FAILED"), "| Kiểm thử |", ("| new: lượt " + m.group(1) + ", cây `152d649`") if m else None, "| old stem present:", before.count(old_stem))
ok &= good
for label in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |"):
    before, after = pair(new, old, label)
    ob, nb = before.split("|")[2], after.split("|")[2]
    good = after == before.replace("|" + ob + "|", "|" + nb + "|", 1)
    print(("ok" if good else "FAILED"), label, ob.strip(), "->", nb.strip())
    ok &= good
print("RESULT:", "ok" if ok else "FAILED")
sys.exit(0 if ok else 1)

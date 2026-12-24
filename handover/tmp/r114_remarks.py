"""Run 114: check every remark of the ledger reader by command. For each needle: the ledger lines holding it, the section
they lie in, whether that section is protected (1, 3, 4, 5, 6, 10) and the text around the needle.
usage: r114_remarks.py <repo> <out json>"""
import json
import subprocess
import sys

repo, out = sys.argv[1], sys.argv[2]


def git(*args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
PROTECTED = {"1", "3", "4", "5", "6", "10"}
NEEDLES = [
    ("R1", "led", "mất khoảng 51 phút theo đồng hồ (3042 s ở lần gần nhất)"),
    ("R1b", "led", "3843,49"),
    ("R2", "led", "Sổ đọc trọn bởi một tác tử chỉ đọc (520 dòng bọc)"),
    ("R3", "led", "lúc chờ tác tử chỉ đọc đọc sổ ở nền"),
    ("R4", "led", "| Một dòng của ma trận còn phần chưa có phép thử"),
    ("N1a", "led", "| Lượt đã lấy khóa, tính dồn |"),
    ("N1b", "led", "| Trong đó có tiến triển |"),
    ("N1c", "led", "từ lần rà 32 gần nhất |"),
    ("N1d", "led", "sau tám lượt có khóa kể từ review lần thứ 12"),
    ("N2", "led", "giữ khóa 1212 phút (20,2 giờ), trung bình 38"),
    ("N3a", "led", "lượt 00:10 ngày 15/12/2026 trên cây `68762f4`"),
    ("N3b", "led", "lượt 10:22 ngày 15/12/2026 trên cây sạch `4161326`"),
    ("N3c", "led", "lượt 09:14 ngày 15/12/2026, cây `aa8953a`"),
    ("N3d", "led", "Lượt 102 (02:43)"),
    ("N3e", "led", "Lượt 110 (10:31)"),
    ("N3f", "led", "Lượt 109 (09:16)"),
]
section, res = "?", []
for n, line in enumerate(led):
    if line.startswith("## "):
        section = line[3:].split(".")[0].strip()
        assert section.isdigit(), line[:40]
    for key, where, needle in NEEDLES:
        if where == "led" and needle in line:
            i = line.find(needle)
            res.append({
                "key": key, "file": "ledger", "line": n + 1, "section": section, "protected": section in PROTECTED,
                "occurrences": line.count(needle), "row": line[:44],
                "context": line[max(0, i - 160):i + len(needle) + 200],
            })
for n, line in enumerate(arc):
    for key, where, needle in NEEDLES:
        if where == "arc" and needle in line:
            res.append({"key": key, "file": "archive", "line": n + 1, "row": line[:150]})
keys = sorted({r["key"] for r in res})
assert keys == sorted(k for k, _, _ in NEEDLES), (keys, [k for k, _, _ in NEEDLES])
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in res:
    if r["file"] == "ledger":
        print(f"{r['key']} ledger line {r['line']} section {r['section']} protected={r['protected']} x{r['occurrences']} | {r['row']}")
    else:
        print(f"{r['key']} archive line {r['line']} | {r['row']}")
print("ledger lines", len(led), "| archive lines", len(arc))

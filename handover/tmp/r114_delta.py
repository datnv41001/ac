"""Run 114: identity by delta. Which wrapped lines differ between the ledger the reader of run 113 read (at ec7f755) and the ledger at HEAD
(70830ea)? Lists every changed or added line by its row label. Also prints the lines of archive part B that carry the closing decisions
of runs 100 and 106 for AD-60.
usage: r114_delta.py <wrapped at previous records> <wrapped at HEAD> <archive at HEAD>"""
import difflib
import sys

a = open(sys.argv[1], encoding="utf-8").read().split("\n")
b = open(sys.argv[2], encoding="utf-8").read().split("\n")
while a and a[-1] == "":
    a.pop()
while b and b[-1] == "":
    b.pop()
print(f"previous wrapped lines {len(a)} | HEAD wrapped lines {len(b)}")
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
n = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    n += 1
    shown = sorted({(line[:58], k + 1) for lines, k0 in ((a[i1:i2], i1), (b[j1:j2], j1)) for k, line in enumerate(lines)}, key=lambda x: x[1])
    print(f"{tag}: old {i1 + 1}-{i2} new {j1 + 1}-{j2} | " + " ; ".join(f"{k}: {t}" for t, k in shown))
print(f"changed blocks: {n}")
text = open(sys.argv[3], encoding="utf-8").read().replace("\r\n", "\n")
print("=== archive part B lines naming the closing of AD-60")
in_b = False
for line in text.split("\n"):
    if line.startswith("## B."):
        in_b = True
    elif line.startswith("## C."):
        in_b = False
    if in_b and "AD-60" in line and ("đóng" in line) and ("lượt 100" in line or "lượt 106" in line):
        i = line.find("đóng")
        print("--", line[:40], "…", line[max(0, i - 200):i + 900].replace("\n", " "))

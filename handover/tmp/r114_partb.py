import sys
text = open(sys.argv[1], encoding="utf-8").read().replace("\r\n", "\n")
in_b = False
rows = []
for line in text.split("\n"):
    if line.startswith("## B."):
        in_b = True
    elif line.startswith("## C."):
        in_b = False
    if in_b and line.startswith("|") and "AD-60" in line:
        rows.append(line)
print("part B rows naming AD-60:", len(rows))
for r in rows:
    cells = r.split(" | ")
    print("ROW:", r[:150].replace("\n", " "), "| cells", len(cells), "| chars", len(r))
    for key in ("đóng ở mức L3", "lượt đóng", "đóng AD-60", "đóng `AD-60`"):
        i = r.find(key)
        if i >= 0:
            print("   …", r[max(0, i - 260):i + 520])
            break

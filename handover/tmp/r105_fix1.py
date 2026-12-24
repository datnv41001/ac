"""Run 105: counted corrections of the closing script after reading the provisional preview.
Usage: r105_fix1.py <r105.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ("{N['prev'] - 1}", "{N['prev']}", 4),  # the doubled phrase came with the records of run 104 (the run before this one), not of run 103
    ("Ảnh: {READING['pictures']} tệp ở {READING['widths'][0]} px", "Ảnh: {READING['pictures']} tệp của bốn hành trình ở {READING['widths'][0]} px", 1),
    ("sáng và tối, bằng bàn phím; tỷ lệ tương phản thấp nhất {ratio(READING['ratios']['light'])} (sáng)",
     "sáng và tối, bằng bàn phím, trong đó {READING['count']} tệp của hành trình này (hai trạng thái: «cần làm» và «đã hoàn thành»); "
     "tỷ lệ tương phản thấp nhất của hành trình này {ratio(READING['ratios']['light'])} (sáng)", 1),
    ("f\"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). ",
     "f\"Sổ do một tác tử chỉ đọc đọc trọn ({N['lines']} dòng bọc); phiên chính không đọc trọn sổ, đối chiếu bằng delta và đọc từng dòng cần sửa. ", 1),
    ("f\"{READING['pictures']} ảnh, {READING['count']} lần đọc tương phản, không lỗi tương phản",
     "f\"{READING['pictures']} ảnh của bốn hành trình, {READING['count']} lần đọc tương phản của hành trình việc của sự kiện, không lỗi tương phản", 1),
    ("đạt; {READING['pictures']} ảnh ở ba bề rộng, sáng và tối, bằng bàn phím. ", "đạt; {READING['pictures']} ảnh của bốn hành trình ở ba bề rộng, sáng và tối, bằng bàn phím. ", 1),
    ("thì chỗ lặp nằm ngoài phần in (lượt {N['prev']}: «dựng giao diện phần bốn dựng giao diện phần bốn» ở hai dòng; chỉ bản đọc trọn sổ của lượt {RUN} bắt được). ",
     "thì chỗ lặp nằm ngoài phần in, nên phải đọc thêm mấy chữ hai bên phần giữa (lượt {N['prev']}: «dựng giao diện phần bốn dựng giao diện phần bốn» ở hai dòng, "
     "spot check của lượt đó không bắt được; bản đọc trọn sổ của lượt {RUN} bắt được). ", 1),
    ("c.swap(HD, DUP, \"và dựng giao diện phần bốn\")\n",
     "# The doubled phrase came with the records of the run before this one: it is in the ledger of that commit and in that of no commit before it.\n"
     "DUP_ORIGIN = c.fact(dup_origin=values[0] if (git(repo, \"show\", f\"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md\").count(DUP) == 2 "
     "and git(repo, \"show\", f\"{PREV}~1:docs/AMC-AUTO-DEV-LEDGER.md\").count(DUP) == 0) else 0)[\"dup_origin\"]\n"
     "assert DUP_ORIGIN == N[\"prev\"] and sum(r.count(DUP) for r in c.rows) == 2, (DUP_ORIGIN, sum(r.count(DUP) for r in c.rows))\n"
     "c.swap(HD, DUP, \"và dựng giao diện phần bốn\")\n", 1),
    ("c.swap(VK, DUP, \"và dựng giao diện phần bốn\")\n",
     "c.swap(VK, DUP, \"và dựng giao diện phần bốn\")\nassert sum(r.count(DUP) for r in c.rows) == 0, \"no doubled phrase left in the ledger\"\n", 1),
]
for old, new, count in SWAPS:
    assert text.count(old) == count, (old[:60], text.count(old), count)
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="")
compile(text, str(path), "exec")
print("swaps applied:", len(SWAPS))

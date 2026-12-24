"""Run 131 (main session): third exact-match correction of the review texts after two typed claims were checked by command
(13:14): (1) only six of the eight journal rows of the window carry the words «không gọi mô hình» (the rows of runs 129 and 130
do not), so the zero of model calls is cited from the closing-facts files; (2) G-10 is not a condition of any part of AD-61
(the sheet says so: it is about the order of the items), only the line-3 sweep waits for G-9.
Usage: r131m_texts_fix3.py <tmp dir>"""
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
path = T / "r131m-texts-draft.json"
text = path.read_text(encoding="utf-8")
EDITS = [
    ("{r.model_calls_product_total} lượt gọi mô hình trong cửa sổ (cả tám dòng nhật ký ghi «Không gọi mô hình»);",
     "{r.model_calls_product_total} lượt gọi mô hình trong cửa sổ (theo tệp số đo của tám lượt);"),
    ("cùng các đề xuất `G-7`, `G-8`, `G-9` (từ 12/12/2026), chờ chủ dự án; các phần của `AD-61` phụ thuộc `G-9` hoặc `G-10` chờ chủ dự án. (d)",
     "cùng các đề xuất `G-7`, `G-8`, `G-9` (từ 12/12/2026), chờ chủ dự án; phần quét mọi route của `AD-61` chờ `G-9`; `G-10` chỉ là chuyện thứ tự hạng mục. (d)"),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
json.loads(text)
path.write_text(text, encoding="utf-8", newline="\n")
print(f"r131m-texts-draft.json: {len(EDITS)} replacement(s)")

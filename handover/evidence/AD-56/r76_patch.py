"""Run 76: apply the edits decided after the reader's report (section 10 already holds the production KMS row, so no proposal G-11).
Usage: r76_patch.py <r76.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
KMS10 = "«Triển khai production: KMS, TLS, sao lưu, giám sát»"
PAIRS = [
    ("không làm kho bí mật hay KMS (production: chủ dự án quyết; đề xuất G-11)", f"không làm kho bí mật hay KMS (production: chủ dự án quyết; mục 10 đã có dòng {KMS10})", 1),
    ("kho bí mật (KMS, vault) cho chữ ký của nhà cung cấp thật (đề xuất G-11); nhà cung cấp", f"kho bí mật (KMS, vault) cho chữ ký của nhà cung cấp thật (mục 10 đã có dòng {KMS10}); nhà cung cấp", 1),
    ("kho bí mật cho production chờ chủ dự án (đề xuất G-11)", f"kho bí mật cho production chờ chủ dự án (mục 10, dòng {KMS10})", 2),
    ("sáu quyết định thiết kế ở phần B; đề xuất G-11 |", "sáu quyết định thiết kế ở phần B |", 1),
    ("Chủ dự án quyết kho bí mật cho production (đề xuất G-11); vòng tự động quyết phần sandbox", f"Chủ dự án quyết kho bí mật cho production (mục 10, dòng {KMS10}); vòng tự động quyết phần sandbox", 1),
    ("# The secret store for production is the owner's decision: the ledger's section 10 is kept as a whole, so the question goes to the risk table and to proposal G-11.",
     "# The secret store for production is the owner's decision; section 10 already holds the row about production KMS and is kept as a whole, so the new risk row only points at it.", 1),
    ("Một dòng rủi ro mới ở mục 11 và đề xuất G-11 ở lưu trữ phần G.", "Một dòng rủi ro mới ở mục 11 (kho bí mật cho production là việc của chủ dự án ở mục 10).", 1),
    ("sáu quyết định thiết kế ở lưu trữ phần B, đề xuất G-11, không viết mã", "sáu quyết định thiết kế ở lưu trữ phần B, không viết mã", 1),
    ("the sources to part C and proposal G-11 to part G, and record the run.", "the sources to part C, and record the run.", 1),
    ("# --- archive: journal, decisions, sources, proposal G-11 ", "# --- archive: journal, decisions, sources ", 1),
]
for old, new, count in PAIRS:
    assert text.count(old) == count, (old[:60], text.count(old))
    text = text.replace(old, new)
BLOCK = re.compile(r'assert not any\(r\.startswith\("\| G-11 \|"\) for r in c\.arows\)\n.*?Chờ duyệt \|"\]\n', re.S)
assert len(BLOCK.findall(text)) == 1
text = BLOCK.sub('one(c.rows, "| Triển khai production: KMS, TLS, sao lưu, giám sát |")  # the owner\'s row that already holds the production KMS decision\n', text)
SWAPS = re.compile(r'c\.swap\(VK, "đề xuất G-10 chờ chủ dự án;.*?G-9, G-10 và G-11\."\)\n', re.S)
assert len(SWAPS.findall(text)) == 1
text = SWAPS.sub("", text)
assert "G-11" not in text, [m.start() for m in re.finditer("G-11", text)]
path.write_text(text, encoding="utf-8")
print("patched", path.name, len(PAIRS) + 2, "edits")

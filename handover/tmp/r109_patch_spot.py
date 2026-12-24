"""Run 109: patch the spot check where its own expectations were wrong (each replacement must hit exactly once).
Usage: r109_patch_spot.py <spot check script>"""
import py_compile
import sys
from pathlib import Path

script = Path(sys.argv[1])
text = script.read_text(encoding="utf-8")
EDITS = [
    # the header of the run table of the archive names its columns (read from the committed file)
    ('and head_arc[ji - 2].startswith("| Thời gian |")', 'and head_arc[ji - 2].startswith("| Lượt | Hạng mục | Kết quả |")'),
    # the measure table of the archive has two columns
    ('head_arc[mi - 1] == "|---|---|---|" or (head_arc[mi - 1].startswith("| ") and head_arc[mi - 2] == "|---|---|---|"), head_arc[mi - 1][:60])',
     'head_arc[mi - 1] == "|---|---|" or (head_arc[mi - 1].startswith("| ") and head_arc[mi - 2] == "|---|---|"), repr(head_arc[mi - 1][:40]) + " | " + repr(head_arc[mi - 2][:40]))'),
    # the facts of two checks name their sub-conditions
    ('and head_arc[fi + 2] in prev_arc, [r[:70] for r in head_arc[fi - 2:fi + 3]])',
     'and head_arc[fi + 2] in prev_arc,\n      (head_arc[fi - 1] == "|---|---|---|---|---|", head_arc[fi - 2][:40], fp_rows[0][:28], f"`{facts[\'fingerprint_full\']}`" in fp_rows[0], fp_rows[1][:70], head_arc[fi + 2][:20], head_arc[fi + 2] in prev_arc))'),
    ('and "trigger đọc ba cột mới không có `NEW.` (500 thay vì 409)" in num(head_les)[-1] and num(head_les)[-1].endswith("(lượt 109)."))',
     'and "trigger đọc ba cột mới không có `NEW.` (500 thay vì 409)" in num(head_les)[-1] and num(head_les)[-1].endswith("(lượt 109)."),\n      (len(num(head_les)), len(num(prev_les)), num(head_les)[-1][:4], num(head_les)[:-1] == num(prev_les), num(head_les)[-1].startswith("157. SQLite không đọc tệp migration (mirror trong model độc lập với tệp ấy), nên một lỗi PL/pgSQL của migration chỉ hiện ở nhánh lab"), "trigger đọc ba cột mới không có `NEW.` (500 thay vì 409)" in num(head_les)[-1], num(head_les)[-1].endswith("(lượt 109).")))'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
script.write_text(text, encoding="utf-8", newline="")
py_compile.compile(str(script), doraise=True)
print("patched", len(EDITS), "places; COMPILED")

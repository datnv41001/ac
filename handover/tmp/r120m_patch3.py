"""Run 120 (main session): third patch — five wording faults found by READING the clean preview of the rehearsal (problems 0
had hidden them), plus the two spot-check needles that quote the repaired wording:
  1 «Hạng mục đang làm»: «hành trình Chromium ba hành trình» -> «ba hành trình Chromium đạt»; the three sheet amendments were
    not all «trước mã» (the third came before the page).
  2 «Lượt trước»: two colons in a row in the repairs sentence («… lượt này: dòng «Lab»: cụm …»).
  3 «Lượt trước»: the report-only note about field 6 said the field-8 amendment «is that sentence»; it is the page spec of
    part two, written in field 8 — field 6 itself is not repaired.
  4 the row «Lab»: parentheses nested inside the parenthetical of the measurement («… ở mức 3 (đọc lại lúc …), dòng PR …»).
  5 «Lượt trước»: «câu của checkpoint về cùng giữ khóa …» reads better with «về việc».
Applied once (marker file) on top of patches 1 and 2. Usage: r120m_patch3.py <tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r120m-patch3.done"
assert not MARK.exists() and (T / "r120m-patch2.done").exists(), "patches 1 and 2 must come first, patch 3 runs once"


def once(text, old, new):
    assert text.count(old) == 1, (old[:90], text.count(old))
    return text.replace(old, new)


def patch(name, edits):
    path = T / name
    raw = path.read_bytes()
    assert b"\r" not in raw, name
    text = raw.decode("utf-8")
    for old, new in edits:
        text = once(text, old, new)
    path.write_bytes(text.encode("utf-8"))
    print(f"patched {name}: {len(edits)} edits")


patch("r120.py", [
    ("hành trình Chromium ba hành trình; mục tiêu SQLite", "ba hành trình Chromium đạt; mục tiêu SQLite"),
    ("Phiếu bổ sung trước mã: trường 8 ở lượt", "Phiếu bổ sung trước mã và trước trang: trường 8 ở lượt"),
    ('f"dòng «Lab»: cụm «', 'f"ở dòng «Lab», cụm «'),
    ('f"dòng «Kiểm thử»: cụm «', 'f"ở dòng «Kiểm thử», cụm «'),
    ("câu của checkpoint về {LOCK78} ({N78} chỗ)", "câu của checkpoint về việc {LOCK78} ({N78} chỗ)"),
    ("(bổ sung trường 8 của lượt này là câu đó). ", "(trang phần hai được ghi ở trường 8 từ lượt này; trường 6 chưa sửa). "),
    ('(f" (đọc lại lúc {LABAT} ngày {LABDAY})" if LABAT else "")', '(f" theo lần đọc lúc {LABAT} ngày {LABDAY}" if LABAT else "")'),
])
patch("r120_spotcheck.py", [
    ('prev_row.count("dòng «Lab»:") == 1 and prev_row.count("dòng «Kiểm thử»:") == 1', 'prev_row.count("ở dòng «Lab»,") == 1 and prev_row.count("ở dòng «Kiểm thử»,") == 1'),
    ('''f"đọc lại lúc {FX['lab_read_at']}" in lab''', '''f"theo lần đọc lúc {FX['lab_read_at']}" in lab'''),
])
MARK.write_text("applied\n", encoding="utf-8")
print("patch 3 applied once; marker", MARK.name)

"""Four wording fixes in the run 35 closing spec; each old text must occur exactly once."""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ("và phép thử thứ hai (chỉ có nhánh PostgreSQL: cần hai tenant với vai trò PostgreSQL hợp lệ). Trên lab:",
     "và phép thử thứ hai (chỉ có nhánh PostgreSQL: dựng trên `commission_lab`, bộ fixture chạy với vai trò PostgreSQL hợp lệ). Trên lab:"),
    ("và phép thử thứ hai (chỉ có nhánh PostgreSQL: cần hai tenant với vai trò PostgreSQL hợp lệ)",
     "và phép thử thứ hai (chỉ có nhánh PostgreSQL: nó dựng trên `commission_lab` của `tests/test_research_instruction.py`, bộ fixture chạy với vai trò PostgreSQL hợp lệ)"),
    ("Phép thử thứ hai chỉ có nhánh PostgreSQL: nó phải dựng hai tenant với vai trò PostgreSQL hợp lệ;",
     "Phép thử thứ hai chỉ có nhánh PostgreSQL: nó dựng fixture `commission_lab` của `tests/test_research_instruction.py` hai lần, bộ fixture chạy với vai trò PostgreSQL hợp lệ;"),
    ("Việc của lượt sau review: {X[remaining]} thao tác còn lại của dòng 3; đọc kiểm tra",
     "Việc kế: {X[remaining]} thao tác còn lại của dòng 3; đọc kiểm tra"),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
json.loads(text)
path.write_text(text, encoding="utf-8", newline="")
print("fixed", len(pairs))

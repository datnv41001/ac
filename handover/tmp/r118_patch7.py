"""Run 118: the field-15 correction must not use c.swap with the row prefix (two lines of the ledger start with
«| 15. Stop, rollback, handoff |»); the row is found inside the sheet of AD-59 instead.
Usage: r118_patch7.py <path of tmp/r118.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
old = '''c.swap("| 15. Stop, rollback, handoff |", "lượt 118 đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab",
       f"lượt 118 đo đột biến nhánh `except` của ba đường ghi của phần một (sửa ở lượt {RUN}: đếm bằng lệnh {ROUTES} route `POST`, bản cũ ghi «bốn») trên lab")
'''
new = '''F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))  # the sheet of AD-59 only: two ledger rows carry this prefix
OLDFOUR = "lượt 118 đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab"
assert c.rows[F15].count(OLDFOUR) == 1, c.rows[F15].count(OLDFOUR)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLDFOUR, f"lượt 118 đo đột biến nhánh `except` của ba đường ghi của phần một (sửa ở lượt {RUN}: đếm bằng lệnh {ROUTES} route `POST`, bản cũ ghi «bốn») trên lab")
'''
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("r118.py patched: the field-15 correction is scoped to the sheet of AD-59")

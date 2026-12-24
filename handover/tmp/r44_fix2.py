import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = 'words = lambda value: "mười" if value == 10 else ("mười " + UNITS[value - 10] if value < 20 else UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + UNITS[value % 10]))\n'
new = ('def words(value):\n'
       '    unit = {4: "tư"}.get(value % 10, UNITS[value % 10])  # 44 reads «bốn mươi tư»\n'
       '    if value < 10:\n'
       '        return UNITS[value]\n'
       '    return "mười" + ("" if value == 10 else " " + unit) if value < 20 else UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)\n')
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8", newline="")
print("fixed")

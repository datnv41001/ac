"""Count the status marks of the 21-row table and compare with the summary sentence. Read-only. Usage: ad34_status_count.py <doc>"""
import re, sys
from collections import Counter
text = open(sys.argv[1], encoding="utf-8").read()
rows = [line for line in text.splitlines() if re.match(r"^\| \d+\. ", line)]
marks = {}
for line in rows:
    number = int(re.match(r"^\| (\d+)\. ", line).group(1))
    found = re.findall(r"«(c[^»]*)»", line.split("|")[3])
    assert len(found) == 1, (number, found)
    marks[number] = found[0]
assert sorted(marks) == list(range(1, 22)), sorted(marks)
groups = {mark: [n for n, value in marks.items() if value == mark] for mark in ("có", "có một phần", "chưa có")}
print({mark: len(numbers) for mark, numbers in groups.items()})
sentence = next(line for line in text.splitlines() if line.startswith("Tổng kết bảng:"))
for mark, numbers in groups.items():
    expected = f"«{mark}» {len(numbers)} tiêu chí ({', '.join(map(str, numbers))})"
    print(("OK   " if expected in sentence else "MISS ") + expected)
    assert expected in sentence, expected
print("status summary matches the table")

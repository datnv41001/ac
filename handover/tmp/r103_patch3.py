"""Run 103: the below-floor clause of the old «Kiểm thử» row is read by its own pattern (the KHEAD pattern captures only the
floor numbers and, since the second patch, the numbers of the below-floor run), not by group numbers typed from memory.
Every substitution is counted. Usage: r103_patch3.py <r103.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new, count=1):
    global text
    assert text.count(old) == count, (text.count(old), old[:70])
    text = text.replace(old, new)


start = text.index("OLDAT, OLDDAY, OLDTREE = ")
end_marker = "assert sum(OLDN[:3]) == B['passed'] + B['skipped'] and OLDN[3] == B['subtests'], OLDN\n"
end = text.index(end_marker) + len(end_marker)
assert text[start:end].count("OLDN = tuple(") == 1 and text[start:end].count("U = c.fact(") == 1 and text[start:end].count("OLDAT, OLDDAY, OLDTREE = ") == 1
NEW = '''BELOW = re.search(r"; lượt (\\d\\d:\\d\\d) ngày (\\d\\d/\\d\\d/\\d{4}) trên cây `([0-9a-f]{7})`: (\\d+) đạt, (\\d+) lỗi, (\\d+) bỏ qua, (\\d+) subtest đạt, dưới sàn (\\d+) đạt \\([^()]+\\); sàn và lý do$", KHEAD.group(0))
assert BELOW, KHEAD.group(0)[-300:]
OLDAT, OLDDAY, OLDTREE = BELOW.group(1, 2, 3)
OLDN = tuple(int(g) for g in BELOW.group(4, 5, 6, 7, 8))
assert sum(OLDN[:3]) == B["passed"] + B["skipped"] and OLDN[3] == B["subtests"], OLDN
U = c.fact(under=OLDN[4])
'''
text = text[:start] + NEW + text[end:]
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script of run 103 patched (third patch)")

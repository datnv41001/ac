"""Run 117 (under the lock): the real observation file of the new journey carries its readings as a LIST; the stage names are then
the distinct values of «stage». One line of r117.py, asserted once; the file is compiled before it is written back.
Usage: r117_patch4.py <path of tmp/r117.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
old = "    READS, READN = [], len(RD)\n"
new = "    READS, READN = sorted({str(row.get(\"stage\")) for row in RD}), len(RD)  # a list: one entry per reading, named by its stage\n"
if "\r\n" in text:
    old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
old2 = 'c.fact(reads=READS, readn=READN)\n'
new2 = 'assert {"rated", "issued", "read"} <= set(READS), READS  # whatever the shape, the stages of the new journey are named\n' + old2
if "\r\n" in text:
    old2, new2 = old2.replace("\n", "\r\n"), new2.replace("\n", "\r\n")
assert text.count(old2) == 1, text.count(old2)
text = text.replace(old2, new2)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("r117.py patched: stage names of a list of readings; compiles")

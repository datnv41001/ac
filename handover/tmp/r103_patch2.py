"""Run 103: three sentences of the closing script corrected after reading the provisional preview:
the floor head claimed an uncommitted ledger while the suite ran on a clean tree; «Kiểm thử» dropped the below-floor run of 102;
the checkpoint named r103.py a model of «sheet before code» while this run wrote the sheet after the code.
Every substitution is counted. Usage: r103_patch2.py <r103.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new, count=1):
    global text
    assert text.count(old) == count, (text.count(old), old[:70])
    text = text.replace(old, new)


sub("fingerprint runtime `{FP}`; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): ",
    "fingerprint runtime `{FP}`): ")
sub("trên cây `[0-9a-f]{7}`: \\d+ đạt, \\d+ lỗi, \\d+ bỏ qua, \\d+ subtest đạt, dưới sàn \\d+ đạt \\([^()]+\\); sàn và lý do\", kt)",
    "trên cây `([0-9a-f]{7})`: (\\d+) đạt, (\\d+) lỗi, (\\d+) bỏ qua, (\\d+) subtest đạt, dưới sàn (\\d+) đạt \\([^()]+\\); sàn và lý do\", kt)")
sub('c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`; sàn và lý do")',
    'OLDAT, OLDDAY, OLDTREE = ":".join(KHEAD.group(11, 12)), "/".join(KHEAD.group(13, 14, 15)), KHEAD.group(16)\n'
    'U = c.fact(under=int(KHEAD.group(21)))\n'
    'OLDN = tuple(int(g) for g in KHEAD.group(17, 18, 19, 20))\n'
    'assert sum(OLDN[:3]) == B[\'passed\'] + B[\'skipped\'] and OLDN[3] == B[\'subtests\'], OLDN\n'
    'c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`, sàn mới sau khi sửa gốc; lượt {OLDAT} ngày {OLDDAY} trên cây `{OLDTREE}` dưới sàn {U[\'under\']} đạt; sàn và lý do")')
sub("`$W/tmp/r103.py` cho lượt mở một hạng mục bằng phiếu và viết mã của nó trong cùng lượt",
    "`$W/tmp/r103.py` cho lượt sửa gốc một rủi ro đã ghi ở mục 11 bằng phép thử hồi quy tất định")
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script of run 103 patched (second patch)")

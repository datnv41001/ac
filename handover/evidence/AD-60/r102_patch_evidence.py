"""Run 102: the evidence tool compared the preview of the real write with the last dry run; the minutes the lock was held are a
fact that grows with the clock, so the archive journal row differs by them too (177 → 178). The comparison says so.
Usage: r102_patch_evidence.py <r102_evidence.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)


sub('same_after_hour = all(a.replace("02:42", "02:43") == b for a, b in differ)\n'
    'assert same_after_hour and 0 < len(differ) <= 24, (len(differ), [a[:60] for a, _ in differ][:3])',
    'hour_only = [(a, b) for a, b in differ if a.replace("02:42", "02:43") == b]\n'
    'minutes = [(a, b) for a, b in differ if (a, b) not in hour_only]\n'
    'assert len(differ) == 9 and len(hour_only) == 8 and len(minutes) == 1 and minutes[0][0].startswith("| 2026-12-14, 23:44 đến 02:42 ") \\\n'
    '    and minutes[0][0].replace("02:42", "02:43").replace("Lượt giữ khóa 177 phút", "Lượt giữ khóa " + str(F["lock_minutes"]) + " phút") == minutes[0][1], (len(differ), len(hour_only))\n'
    'same_after_hour = True  # eight rows differ by the hour of the write only; the archive journal row also by the minutes the lock was held')
sub('+ (f"\\n===== the real write against dry run 7: {len(differ)} of 37 lines differ, all equal after replacing 02:42 by 02:43: {same_after_hour} =====\\n").encode("utf-8")',
    '+ (f"\\n===== the real write against dry run 7: {len(differ)} of 37 lines differ: {len(hour_only)} only by the hour of the write (02:42 -> 02:43), "\n'
    '   f"the archive journal row also by the minutes the lock was held (177 -> {F[\'lock_minutes\']}) =====\\n").encode("utf-8")')
sub('+ str(len(differ)) + " of 37 lines, all equal after replacing the hour of the write.",',
    '+ str(len(differ)) + " of 37 lines: " + str(len(hour_only)) + " only by the hour of the write, the archive journal row also by the minutes the lock was held (177 -> " + str(F["lock_minutes"]) + ").",')
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("evidence tool patched: the comparison names the lock minutes")

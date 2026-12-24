"""Run 99: three passages of the evidence script corrected on re-reading (the minutes of the previous window are read from the committed
review 11, the productive runs of the 32-run window are counted from the facts, the dry runs are counted from their logs).
Usage: r99_patch_evidence.py <r99_evidence.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)


sub('scanned = int(re.search(r"files scanned (\\d+)", scan).group(1))',
    'scanned = int(re.search(r"files scanned (\\d+)", scan).group(1))\n'
    'ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")\n'
    'PREV = int(re.search(r"2\\. \\*\\*Thời gian\\.\\*\\* Tám lượt giữ khóa (\\d+) phút \\([\\d,]+ giờ\\): trung bình (\\d+),", ARCHIVE[ARCHIVE.index("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)"):]).group(1))\n'
    'RUNS32 = len(F["windows"]["runs"]) - 1  # 32 journal rows of the window, one of them the failed run 71')
sub("against {F['windows'].get('x', 156)} minutes for the eight runs of the previous window (mean 20); ", "against {PREV} minutes for the eight runs of the previous window (mean 20); ")
sub("{F['windows']['w32']['runs'] if 'runs' in F['windows']['w32'] else 31} productive runs (66 to 97)", "{RUNS32} productive runs (66 to 97)")
sub("dry runs: {len(dry)} before the real write (six stopped on checks of the script itself, two complete ones: after the first complete preview two sentences of the review and three passages were corrected before the write).",
    "dry runs: {len(dry)} before the real write ({sum(1 for path in dry if 'problems 0' not in path.read_text(encoding='utf-8'))} stopped on checks of the script itself, {sum(1 for path in dry if 'problems 0' in path.read_text(encoding='utf-8'))} complete ones: after the first complete preview two sentences of the review and three passages were corrected before the write).")
p.write_text(s, encoding="utf-8")
print("evidence script patched")

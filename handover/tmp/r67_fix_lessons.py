"""Run 67: the closing library appended each run's lessons after the trailing empty element of the lessons file, so a blank line
was inserted before every new group of lessons (47 blank lines in the file). (1) The library keeps its last empty element out
of the join. (2) The blank lines that lie between two lessons are removed from the file; the numbered lines must be the same,
in the same order, before and after. (3) The journal row of this run says so, keeping its line endings.
Usage: r67_fix_lessons.py <repo> <W> [--dry]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
LIB = W / "tmp" / "run_close.py"
LESSONS, ARCHIVE = repo / "docs" / "AMC-AUTO-DEV-LESSONS.md", repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md"
OLD_LIB = '            text = self.eol.join(self.lesson_rows + lnew) + self.eol\n'
NEW_LIB = ('            # The file ends with a line ending, so its last element is empty: lessons go after the last lesson, not after it.\n'
           '            base = list(self.lesson_rows)\n'
           '            while base and base[-1] == "":\n'
           '                base.pop()\n'
           '            text = self.eol.join(base + lnew) + self.eol\n')
lib = LIB.read_bytes()
assert b"\r\n" not in lib and lib.count(OLD_LIB.encode("utf-8")) == 1, (lib.count(OLD_LIB.encode("utf-8")), b"\r\n" in lib)
new_lib = lib.replace(OLD_LIB.encode("utf-8"), NEW_LIB.encode("utf-8"))
compile(new_lib.decode("utf-8"), str(LIB), "exec")

raw = LESSONS.read_bytes()
assert raw.endswith(b"\r\n") and raw.count(b"\n") == raw.count(b"\r\n")
rows = raw.decode("utf-8").split("\r\n")


def numbered(line):
    return re.match(r"^\d+\. ", line) is not None


kept, removed = [], 0
for n, line in enumerate(rows):
    if line == "" and any(numbered(x) for x in rows[:n]) and any(numbered(x) for x in rows[n + 1:]):
        removed += 1
        continue
    kept.append(line)
before = [line for line in rows if numbered(line)]
after = [line for line in kept if numbered(line)]
assert before == after and [int(line.split(".")[0]) for line in after] == list(range(1, len(after) + 1)) and len(after) == 106, (len(before), len(after))
assert not any(kept[n] == "" for n in range(1, len(kept) - 1) if numbered(kept[n - 1]) and numbered(kept[n + 1]))
assert kept[:4] == rows[:4] and kept[-1] == "" and len(kept) == len(rows) - removed

araw = ARCHIVE.read_bytes()
assert araw.count(b"\n") == araw.count(b"\r\n")
arows = araw.decode("utf-8").split("\r\n")
hits = [n for n, line in enumerate(arows) if line.startswith("| 2026-12-13, 09:31 đến ")]
OLD = "Không chạy lại trong lượt này: bộ PostgreSQL đầy đủ, hai tệp phép thử trên lab (số đo của lượt trước). "
assert len(hits) == 1 and arows[hits[0]].count(OLD) == 1, hits
arows[hits[0]] = arows[hits[0]].replace(OLD, OLD + f"Dọn tệp bài học: bỏ {removed} dòng trống nằm giữa các bài học (thư viện ghi sổ chèn một dòng trống trước nhóm bài học mới của mỗi lượt; đã sửa thư viện, các bài học không đổi). ")
assert arows[hits[0]].count(" | ") == 5
print(("dry" if DRY else "written"), f"| blank lines removed {removed} | lessons {len(after)} numbered lines, unchanged and in order | file lines {len(rows) - 1} -> {len(kept) - 1} | library patched")
if not DRY:
    LESSONS.write_bytes("\r\n".join(kept).encode("utf-8"))
    ARCHIVE.write_bytes("\r\n".join(arows).encode("utf-8"))
    LIB.write_bytes(new_lib)

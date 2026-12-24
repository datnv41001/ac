"""Run 80: the parts of the preview that changed after the full read (the rows and paragraphs touched by the library fix), for a second
read before the write. Read-only.
Usage: r80_excerpt.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
text = (W / "tmp" / "r80_preview.txt").read_text(encoding="utf-8")
body = text[text.index("\nLEDGER\n"):text.index("\nPROBLEMS\n")]
lines = body.split("\n")
out = []


def tail_of(prefix, width):
    row = next(line for line in lines if line.startswith(prefix))
    out.append(f"===== {prefix} last {width} chars")
    out.append(row[-width:])


def part_of(prefix, start, width):
    row = next(line for line in lines if line.startswith(prefix))
    at = row.index(start)
    out.append(f"===== {prefix} from «{start[:30]}» ({width} chars)")
    out.append(row[at:at + width])


out.append("===== «Lượt trước»")
out.append(next(line for line in lines if line.startswith("| Lượt trước |")))
part_of("| Việc kế |", "`$W/tmp/r80.py`", 330)
part_of("**Checkpoint cho lượt kế", "Không gọn trong một lượt", 900)
part_of("**Checkpoint cho lượt kế", "`$W/tmp/r80.py`", 330)
out.append("===== field 14")
out.append(next(line for line in lines if line.startswith("| 14. Required evidence |")))
tail_of("| Kế tiếp |", 620)
archive = body[body.index("\nARCHIVE\n"):body.index("\nLESSONS\n")].split("\n")
out.append(f"===== ARCHIVE ({len([line for line in archive if line.strip()])} rows)")
out.extend(line for line in archive if line.strip())
out.append("===== LESSONS: third")
lessons = [line for line in body[body.index("\nLESSONS\n"):].split("\n") if line.strip()]
out.append(lessons[-1])
out.append("===== first line")
out.append(text.split("\n")[0])
(W / "tmp" / "r80-excerpt.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines written;", sum(len(x) for x in out), "chars")

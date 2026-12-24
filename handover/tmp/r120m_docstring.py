"""Run 120 (main session): move the docstring paragraph of the third journey below the paragraph of the second journey, so the
module docstring names the journeys in the order they stand in the file. Keeps CRLF. Usage: r120m_docstring.py <file>"""
import sys
from pathlib import Path
path = Path(sys.argv[1])
raw = path.read_bytes()
assert b"\r\n" in raw
text = raw.decode("utf-8").replace("\r\n", "\n")
lines = text.split("\n")
third_start = next(i for i, line in enumerate(lines) if line.startswith("The third journey (AD-59, part two) walks"))
second_start = next(i for i, line in enumerate(lines) if line.startswith("The second journey (AD-59, part one) walks"))
assert third_start < second_start and lines[second_start - 1] == "", (third_start, second_start)
third = lines[third_start:second_start - 1]            # the paragraph of the third journey, without the blank line after it
assert all(third) and len(third) == 10, len(third)
rest = lines[second_start:]
closing = next(i for i, line in enumerate(rest) if line.endswith('"""'))
assert rest[closing].endswith('the zone of the clock of the journey."""'), rest[closing][-60:]
rest[closing] = rest[closing][:-3]                     # the second paragraph no longer closes the docstring
new = lines[:third_start] + rest[:closing + 1] + [""] + third + ['"""'] + rest[closing + 1:]
path.write_bytes("\r\n".join(new).encode("utf-8"))
print("docstring reordered: third paragraph now at line", new.index(third[0]) + 1, "| second paragraph at line", second_start + 1)

"""Replace the tail of tests/test_registry.py from the decorator line of the first run-59 test to the end of the file with the
given text, and add `import pool_lab` to the import block. CRLF is kept. Nothing is written if an anchor does not match.
Usage: r59_apply2.py <repo> <tail file>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_registry.py"
tail = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
raw = path.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n"), "the file is not CRLF"
lines = raw.decode("utf-8").split("\r\n")
starts = [n for n in range(len(lines) - 1) if lines[n] == "@PG" and lines[n + 1].startswith("def test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved(")]
assert len(starts) == 1 and starts[0] > 200, starts
at = lines.index("import pytest")
assert lines[at + 1] == "" and lines[at + 2] == "from app.main import app" and "import pool_lab" not in lines, lines[at:at + 3]
while lines and lines[-1] == "":
    lines.pop()
new = lines[:starts[0]] + tail.split("\n") + [""]
new[at + 2:at + 2] = ["import pool_lab"]
path.write_bytes("\r\n".join(new).encode("utf-8"))
print("applied: tail from line", starts[0] + 1, "| file lines", len(new) - 1)

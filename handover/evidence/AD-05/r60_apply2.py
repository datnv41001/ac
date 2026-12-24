"""Apply the reverse-direction approval test to tests/test_c3_clarification.py. Each replacement must match exactly once.
Usage: r60_apply2.py <repo> <tail file> [--write]"""
import sys
from pathlib import Path

repo, tail = Path(sys.argv[1]), Path(sys.argv[2]).read_bytes().replace(b"\r\n", b"\n")
path = repo / "tests" / "test_c3_clarification.py"
raw = path.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n"), "the file is not pure CRLF"
text = raw.decode("utf-8").replace("\r\n", "\n")
EDITS = [
    ("from agency_fixtures import account\n", "from agency_fixtures import account, create\n"),
]
END = '    assert accepted(post("clarifications/approve", decision, reviewer)) == resolved\n'
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
assert text.endswith(END), "the file does not end with the approval test of run 57"
text = text + "\n\n" + tail.decode("utf-8").strip("\n") + "\n"
out = text.replace("\n", "\r\n").encode("utf-8")
if "--write" in sys.argv:
    path.write_bytes(out)
print("written" if "--write" in sys.argv else "dry", "| lines", text.count("\n"), "| edits", len(EDITS))

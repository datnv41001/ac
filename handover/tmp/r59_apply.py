"""Apply the run-59 change to tests/test_registry.py: a new import block at the top (the first 12 lines are replaced by the given head)
and one test appended at the end. CRLF is kept. Nothing is written if an anchor does not match.
Usage: r59_apply.py <repo> <head file> <test file>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_registry.py"
head = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
test = Path(sys.argv[3]).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
raw = path.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n"), "the file is not CRLF"
lines = raw.decode("utf-8").split("\r\n")
OLD_HEAD = lines[:13]
assert OLD_HEAD[0].startswith('"""Registry v14 acceptance') and OLD_HEAD[10] == "from test_dynamic_plan import node" and OLD_HEAD[11] == "" and OLD_HEAD[12].startswith('WORKFLOW = "WF-13/landing-seo-draft@1"'), OLD_HEAD
assert OLD_HEAD[2] == "import os" and OLD_HEAD[9] == "from pool_lab import Lab, lab_client", OLD_HEAD
assert "def test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved" not in raw.decode("utf-8")
while lines and lines[-1] == "":
    lines.pop()
new = head.split("\n") + lines[13:] + test.split("\n") + [""]
path.write_bytes("\r\n".join(new).encode("utf-8"))
print("applied: head 12 ->", len(head.split("\n")), "lines | file lines", len(new) - 1)

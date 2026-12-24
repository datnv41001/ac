"""Apply the row 7 registry-bound test to tests/test_registry.py. Each replacement must match exactly once.
Usage: r60_apply.py <repo> <tail file> [--write]"""
import sys
from pathlib import Path

repo, tail = Path(sys.argv[1]), Path(sys.argv[2]).read_bytes().replace(b"\r\n", b"\n")
path = repo / "tests" / "test_registry.py"
raw = path.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n"), "the file is not pure CRLF"
text = raw.decode("utf-8").replace("\r\n", "\n")
EDITS = [
    ("import json\nimport os\n\nimport psycopg\n", "import json\nimport os\nfrom copy import deepcopy\n\nimport psycopg\n"),
    (
        "from test_model_instruction_authority import COMMANDS, INSTRUCTION, PROTECTED\n",
        "from test_model_instruction_authority import COMMANDS, INSTRUCTION, PROTECTED\n"
        "from test_research_page_injection_authority import HOSTILE, INSTRUCTION as PAGE_INSTRUCTION, PAGE, differences, leaves\n",
    ),
    ("from test_workforce import call_model\n", "from test_workforce import DATA, call_model\n"),
    (
        'objective="Write notebook landing page copy and matching SEO metadata for students."):',
        'objective="Write notebook landing page copy and matching SEO metadata for students.", sources=None):',
    ),
    (
        'json={**DATA, "objective": objective}\n',
        'json={**DATA, "objective": objective, "sources": DATA["sources"] if sources is None else sources}\n',
    ),
]
END = (
    '    assert not any("other-client" in json.dumps(point) for point in final["checkpoints"])\n'
    "    assert protected_rows(pool) == before\n"
)
for old, new in EDITS + [(END, END + "\n\n" + tail.decode("utf-8").strip("\n") + "\n")]:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
out = text.replace("\n", "\r\n").encode("utf-8")
if "--write" in sys.argv:
    path.write_bytes(out)
print("written" if "--write" in sys.argv else "dry", "| lines", text.count("\n"), "| edits", len(EDITS) + 1)

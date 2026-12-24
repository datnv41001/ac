"""Run 132 (main session): moves the two tests of part two of AD-61 from their own file into tests/test_support_desk.py of the
SCRATCH CLONE tmp/r132-clone (never the real repository). Why: the reader of the negative-test matrix
(tests/test_threat_model_stage3.py) ties every row of the section of AD-19 to a test in the four module files, so a row may not
cite a file of its own. The file already holds the two helpers the tests use (bind_of, staff) and every import they need, so
the moved code is: the constant, two helpers, the listing helper and the two tests — renamed where the name would be too
generic at the level of the module file (AUDIT_EVENTS, four_module_events, audit_listing). The file keeps its CRLF line ends.
Steps: reset the clone's own branch to cef150e (soft; the superseded commit 909dc22 only added the file of its own), drop that
file, append the block, ruff, write the clone commit. Nothing here touches the real repository.
Usage: r132m_move_tests.py"""
import re
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
CLONE = T / "r132-clone"
OLD = CLONE / "tests" / "test_audit_tenant_isolation.py"
TARGET = CLONE / "tests" / "test_support_desk.py"
BASE = "cef150e"


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=check).stdout.strip()


assert git("rev-parse", "--abbrev-ref", "HEAD") == "main", "the clone is not on its own main"
assert git("rev-list", "--reverse", f"{BASE}..HEAD").split() == ["909dc227765dc14b75134976d759a385c22f31bb"], git("log", "--oneline", "-3")
assert git("status", "--porcelain") == "", git("status", "--porcelain")
assert OLD.read_text(encoding="utf-8").count("def test_") == 2
source = OLD.read_text(encoding="utf-8")
first = source.index("EVENTS = (")
body = source[first:]
assert body.startswith('EVENTS = ("support.incident_reported"'), body[:60]
a, b = body.index("def bind_of():"), body.index("def four_events(")  # the two shared helpers already stand in the target file
assert a < b and body[a - 2:a] == "\n\n" and body[b - 2:b] == "\n\n"
body = body[:a] + body[b:]
assert body.count("\ndef test_") == 2 and "def bind_of" not in body and "def staff" not in body and "\nimport " not in body and "\nfrom " not in body, "the block still carries imports or the shared helpers"
for old, new, count in ((r"\bEVENTS\b", "AUDIT_EVENTS", 3), (r"\bfour_events\b", "four_module_events", 5), (r"\blisting\(", "audit_listing(", 4)):
    body, n = re.subn(old, new, body)
    assert n == count, (old, n, count)
comment = """# AD-61 part two (threat T-06 of `docs/AMC-THREAT-MODEL-STAGE3.md`): the audit events of the four modules of stage 3 stay inside
# their tenant. Two layers keep them apart: the filter of the listing route (`GET /api/tenants/{tenant_id}/audit`, `app/main.py`)
# and, on PostgreSQL, the row policy `audit_read` of `audit_events` (`migrations/002_client_isolation.sql`), which takes the admins
# and owners of the tenant of the row. On SQLite there are no roles and no row policies, so the SQLite arm pins the route alone;
# on PostgreSQL the first test pins the route and the second one the policy, by a raw SELECT under the other tenant's owner. Each
# refusal stands next to its positive control in the same run: the listing of each owner holds the four events of their own tenant.
# The tests stand in the file of the first module of the stage because the reader of the negative-test matrix
# (`tests/test_threat_model_stage3.py`) ties every row of the section of AD-19 to a test in the four module files.
"""
block = "\n\n" + comment + body.rstrip("\n") + "\n"
raw = TARGET.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n") and raw.endswith(b"admin.dispose()\r\n"), (raw.count(b"\r\n"), raw.count(b"\n"), raw[-30:])
assert b"AUDIT_EVENTS" not in raw and b"four_module_events" not in raw and b"audit_listing" not in raw
head = git("rev-parse", "HEAD")
git("reset", "--soft", BASE)
git("rm", "-q", "-f", "tests/test_audit_tenant_isolation.py")
assert not OLD.exists()
TARGET.write_bytes(raw + block.replace("\n", "\r\n").encode("utf-8"))
check = TARGET.read_bytes()
assert check.count(b"\r\n") == check.count(b"\n"), "the file must keep CRLF line ends throughout"
print(f"superseded clone commit {head[:7]}; the clone now stands on {BASE} with one modified file")
print(git("status", "--porcelain"))
print("the real repository is untouched:", subprocess.run(["git", "-C", str(CLONE.parent.parent / "main"), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
      "| clean:", subprocess.run(["git", "-C", str(CLONE.parent.parent / "main"), "status", "--porcelain"], capture_output=True, text=True).stdout.strip() == "")
(T / "r132-moved-block.txt").write_text(block, encoding="utf-8", newline="\n")
print(f"block of {block.count(chr(10))} lines written to {TARGET.name} (bytes {len(raw)} -> {len(check)}) and kept at tmp/r132-moved-block.txt")

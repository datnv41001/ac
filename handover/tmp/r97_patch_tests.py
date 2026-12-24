"""Run 97: the tests of AD-60 part five (outcomes), written before the code. Inserts the part-five section of
r97_tests_part5.txt before the gate test, moves the startup gate of both test files to version 6 and pins the subject ids of
the new POST route in the inventory. Every anchor is asserted to match exactly once.
Usage: r97_patch_tests.py <repo> <W>"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])


def patch(path, swaps):
    s = path.read_text(encoding="utf-8")
    for old, new in swaps:
        assert s.count(old) == 1, (path.name, old[:70], s.count(old))
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8", newline="")
    print("patched", path.name)


GATE = [
    ('"UPDATE amc_acl.influence_versions SET version = 6 WHERE version = 5"', '"UPDATE amc_acl.influence_versions SET version = 7 WHERE version = 6"'),
    ('"DELETE FROM amc_acl.influence_versions WHERE version = 5"', '"DELETE FROM amc_acl.influence_versions WHERE version = 6"'),
    ('"INSERT INTO amc_acl.influence_versions VALUES (6)"', '"INSERT INTO amc_acl.influence_versions VALUES (7)"'),
]
patch(repo / "tests" / "test_influence.py", GATE)

test = repo / "tests" / "test_influence_execution.py"
snippet = (W / "tmp" / "r97_tests_part5.txt").read_text(encoding="utf-8")
assert snippet.startswith("# --- Part five: outcomes") and snippet.endswith("\n\n\n")
s = test.read_text(encoding="utf-8")
assert s.count("\n\nclass SameConnection:") == 1 and "# --- Part five: outcomes" not in s
s = s.replace("\n\nclass SameConnection:", "\n" + snippet + "class SameConnection:", 1)
test.write_text(s, encoding="utf-8", newline="")
patch(test, GATE + [
    ("def test_startup_refuses_a_partial_influence_line_at_version_5():", "def test_startup_refuses_a_partial_influence_line_at_version_6():"),
    ("With version 5 of the influence line installed the API starts; without the version table, with version 5 missing,",
     "With version 6 of the influence line installed the API starts; without the version table, with version 6 missing,"),
])
patch(repo / "tests" / "test_body_identifier_inventory.py", [
    ('    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks": (\n        "assignee_id",\n    ),\n',
     '    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks": (\n        "assignee_id",\n    ),\n'
     '    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/outcomes": (\n        "draft_id",\n        "prospect_id",\n    ),\n'),
])

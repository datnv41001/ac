"""Run 96: add the tests of AD-60 part four to tests/test_influence_execution.py (tests first), move the startup gate to
version 5 in both files of the influence line and pin the identifier field of the new POST route.
Every replacement is asserted to match exactly once. Usage: r96_patch_tests.py <repo> <W>"""
from pathlib import Path
import sys

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = repo / "tests" / "test_influence_execution.py"
s = path.read_text(encoding="utf-8")

part4 = (W / "tmp" / "r96_tests_part4.txt").read_text(encoding="utf-8").rstrip("\n")


def swap(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


# Tidying of the new text before it enters the file.
p = part4
for old, new in (
    ('    helper = staff(api, base, owner, "TaskRaceHelper", "editor")\n    client = next(iter(a["clients"]))\n    path, brief = handed(api, base, owner, editor, alice, client)\n    mine = path + f"/{brief[\'id\']}/tasks"\n    bind, tenant = bind_of(), owner["tenant"]\n',
     '    helper = staff(api, base, owner, "TaskRaceHelper", "editor")\n    viewer = staff(api, base, owner, "TaskRaceViewer", "viewer")\n    client = next(iter(a["clients"]))\n    path, brief = handed(api, base, owner, editor, alice, client)\n    mine = path + f"/{brief[\'id\']}/tasks"\n    bind, tenant = bind_of(), owner["tenant"]\n'),
    ('fresh(a=viewer_of(api, base, owner)["id"])', 'fresh(a=viewer["id"])'),
    ("        _, other = handed(api, base, owner, editor, alice, client)\n        sketch = create(", "        sketch = create("),
    ('        assert run((line.format(status="todo", version=1), fresh(b=other["id"])))\n', ""),
    ('\n\ndef viewer_of(api, base, owner):\n    """A staff member below the role of an assignee, created once per test module cache."""\n    return staff(api, base, owner, "TaskViewerOnly", "viewer")', ""),
    ("    def writes(headers, change=True):\n", "    def writes(headers):\n"),
    ("        return [request() for request in requests[:3 if change else 0]]\n", "        return [request() for request in requests]\n"),
    ("        for response in (*writes(alice[\"headers\"], change=False), *writes(viewer[\"headers\"])):\n"
     "            assert response.status_code == 404, response.text\n"
     "        assert api.post(mine, headers=alice[\"headers\"], json=event_task(assignee_id=editor[\"id\"])).status_code == 404\n"
     "        assert api.put(url + \"/done\", headers=alice[\"headers\"], json={\"expected_version\": 1}).status_code == 404\n",
     "        for response in (*writes(alice[\"headers\"]), *writes(viewer[\"headers\"])):\n"
     "            assert response.status_code == 404, response.text\n"),
):
    assert p.count(old) == 1, (old[:70], p.count(old))
    p = p.replace(old, new)
part4 = p
assert "viewer_of" not in part4 and "change=False" not in part4

# 1. The tests of part four stand before the startup gate; the journey pins the clock, so the module imports the clock types.
swap("from contextlib import contextmanager\nimport os\n", "from contextlib import contextmanager\nfrom datetime import datetime, timedelta, timezone\nimport os\n")
marker = "\n\nclass SameConnection:\n"
swap(marker, "\n\n" + part4 + "\n\n\nclass SameConnection:\n")

# 2. The startup gate at version 5, in both files of the influence line.
swap("def test_startup_refuses_a_partial_influence_line_at_version_4():", "def test_startup_refuses_a_partial_influence_line_at_version_5():")
swap("With version 4 of the influence line installed the API starts; without the version table, with version 4 missing, with",
     "With version 5 of the influence line installed the API starts; without the version table, with version 5 missing, with")
path.write_text(s, encoding="utf-8", newline="")
for name in ("test_influence_execution.py", "test_influence.py"):
    file = repo / "tests" / name
    t = file.read_text(encoding="utf-8")
    for old, new in (("SET version = 5 WHERE version = 4", "SET version = 6 WHERE version = 5"),
                     ("DELETE FROM amc_acl.influence_versions WHERE version = 4", "DELETE FROM amc_acl.influence_versions WHERE version = 5"),
                     ("INSERT INTO amc_acl.influence_versions VALUES (5)", "INSERT INTO amc_acl.influence_versions VALUES (6)")):
        assert t.count(old) == 1, (name, old, t.count(old))
        t = t.replace(old, new)
    file.write_text(t, encoding="utf-8", newline="")

# 3. The new POST route names an identifier in its body: pinned in the inventory.
pin = repo / "tests" / "test_body_identifier_inventory.py"
s = pin.read_text(encoding="utf-8")
old = '    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/agreements": (\n        "prospect_id",\n    ),\n'
assert s.count(old) == 1, s.count(old)
pin.write_text(s.replace(old, old + '    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks": (\n        "assignee_id",\n    ),\n'), encoding="utf-8", newline="")
print("patched: tests/test_influence_execution.py", len(s.split("\n")), "lines; gate at version 5 in both files; assignee_id pinned")

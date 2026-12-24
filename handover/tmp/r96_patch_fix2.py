"""Run 96: fixes found by the first lab run. (1) The route reads the membership of another user through a function of the
database on PostgreSQL (a row policy lets an editor read only their own membership). (2) The raw born-finished statement of
the isolation test keeps three expressions. (3) The status asserts of the audit test print the body when they fail.
Every replacement is asserted to match exactly once. Usage: r96_patch_fix2.py <repo>"""
from pathlib import Path
import sys

repo = Path(sys.argv[1])


def patch(path, swaps):
    s = path.read_text(encoding="utf-8")
    for old, new in swaps:
        assert s.count(old) == 1, (path.name, old[:70], s.count(old))
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8", newline="")
    print("patched", path.name)


patch(repo / "app" / "influence_execution.py", [
    ("from sqlalchemy import func, select\n", "from sqlalchemy import func, select, text\n"),
    ('def assignee_of(db, tenant_id, assignee_id):\n'
     '    """A staff member of this tenant, or 404 as for an id that exists nowhere."""\n'
     '    membership = db.get(Membership, {"tenant_id": tenant_id, "user_id": assignee_id})\n'
     '    if not membership or membership.role not in STAFF:\n'
     '        raise HTTPException(404, NOT_FOUND)\n'
     '    return membership\n',
     'def assignee_of(db, tenant_id, assignee_id):\n'
     '    """A staff member of this tenant, or 404 as for an id that exists nowhere. On PostgreSQL the membership of another\n'
     '    user is read through a function of the database: the row policy of memberships lets an editor read their own only."""\n'
     '    if db.get_bind().dialect.name == "postgresql":\n'
     '        found = db.scalar(text("SELECT amc_acl.influence_staff(:t, :u)"), {"t": tenant_id, "u": assignee_id})\n'
     '    else:\n'
     '        membership = db.get(Membership, {"tenant_id": tenant_id, "user_id": assignee_id})\n'
     '        found = membership is not None and membership.role in STAFF\n'
     '    if not found:\n'
     '        raise HTTPException(404, NOT_FOUND)\n'),
])
test = repo / "tests" / "test_influence_execution.py"
s = test.read_text(encoding="utf-8")
head, tail = s.split("# --- Part four: event tasks", 1)
for old, new in (
    ('''ins.replace("'todo', NULL, NULL, :u, 1", "'done', clock_timestamp(), :u, 1")''', '''ins.replace("'todo', NULL, NULL", "'done', clock_timestamp(), :u")'''),
    ('''    assert api.put(url + "/assignee", headers=owner["headers"], json={"assignee_id": owner["id"], "expected_version": 1}).status_code == 200\n''',
     '''    assigned = api.put(url + "/assignee", headers=owner["headers"], json={"assignee_id": owner["id"], "expected_version": 1})
    assert (assigned.status_code, assigned.json().get("assignee_id"), assigned.json().get("version")) == (200, owner["id"], 2), assigned.text\n'''),
    ('''    assert api.put(url + "/done", headers=editor["headers"], json={"expected_version": 2}).status_code == 200\n''',
     '''    finished = api.put(url + "/done", headers=editor["headers"], json={"expected_version": 2})
    assert (finished.status_code, finished.json().get("status"), finished.json().get("version")) == (200, "done", 3), finished.text\n'''),
):
    assert tail.count(old) == 1, (old[:70], tail.count(old))
    tail = tail.replace(old, new)
test.write_text(head + "# --- Part four: event tasks" + tail, encoding="utf-8", newline="")
print("patched", test.name)

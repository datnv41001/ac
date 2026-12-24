"""Run 96: three fixes found by the first SQLite run. (1) The journey's data: the host task is due after noon, so that nothing
is overdue at noon. (2) The raw helper of the SQLite arm keeps the message of the database for the assertion. (3) The PUT route
that changes the assignee names an identifier in its body: pinned in the inventory.
Usage: r96_patch_fix1.py <repo>"""
from pathlib import Path
import sys

repo = Path(sys.argv[1])
test = repo / "tests" / "test_influence_execution.py"
s = test.read_text(encoding="utf-8")
head, tail = s.split("# --- Part four: event tasks", 1)


def swap(old, new):
    global tail
    assert tail.count(old) == 1, (old[:70], tail.count(old))
    tail = tail.replace(old, new)


swap('host = create(api, mine, editor, event_task(title="Confirm the host", deadline="2027-03-01T08:00:00+07:00", assignee_id=editor["id"]))\n',
     'host = create(api, mine, editor, event_task(title="Confirm the host", deadline="2027-03-01T09:30:00+07:00", assignee_id=editor["id"]))\n')
swap('        ("Confirm the host", "2027-03-01T01:00:00+00:00", False), ("Print the backdrops", "2027-03-01T02:00:00+00:00", False), ("Book the venue", "2027-03-01T03:00:00+00:00", False)]\n',
     '        ("Print the backdrops", "2027-03-01T02:00:00+00:00", False), ("Confirm the host", "2027-03-01T02:30:00+00:00", False), ("Book the venue", "2027-03-01T03:00:00+00:00", False)]\n')
swap('    assert [row["overdue"] for row in api.get(mine, headers=editor["headers"]).json()] == [False, True, False]\n',
     '    assert [row["overdue"] for row in api.get(mine, headers=editor["headers"]).json()] == [True, False, False]\n')
swap('        def run(*statements):\n            """One transaction of raw statements; True when the database refused it."""\n            try:\n'
     '                with Session(bind) as s, s.begin():\n                    for statement, values in statements:\n                        s.execute(text(statement), values)\n            except DBAPIError:\n                return True\n            return False\n',
     '        def run(*statements):\n            """One transaction of raw statements; True when the database refused it (the message is kept for the assertion)."""\n            try:\n'
     '                with Session(bind) as s, s.begin():\n                    for statement, values in statements:\n                        s.execute(text(statement), values)\n            except DBAPIError as error:\n'
     '                refused.append(str(error.orig))\n                return True\n            return False\n')
swap('        def run(*statements):\n            """One transaction of raw statements; True when', '        refused = []\n\n        def run(*statements):\n            """One transaction of raw statements; True when')
assert tail.count("        assert not run((line.format(status=\"todo\", version=1), fresh()))\n") == 1
tail = tail.replace("        assert not run((line.format(status=\"todo\", version=1), fresh()))\n", "        assert not run((line.format(status=\"todo\", version=1), fresh())), refused[-1:]\n")
swap('        assert not run((moving.format(who=":a", step=1), {"id": row["id"], "a": helper["id"]}))\n',
     '        assert not run((moving.format(who=":a", step=1), {"id": row["id"], "a": helper["id"]})), refused[-1:]\n')
swap('        assert not run((finishing.format(time=", done_at=CURRENT_TIMESTAMP, done_by=:u", step=1), {"id": row["id"], "u": editor["id"]}))\n',
     '        assert not run((finishing.format(time=", done_at=CURRENT_TIMESTAMP, done_by=:u", step=1), {"id": row["id"], "u": editor["id"]})), refused[-1:]\n')
test.write_text(head + "# --- Part four: event tasks" + tail, encoding="utf-8", newline="")
pin = repo / "tests" / "test_body_identifier_inventory.py"
p = pin.read_text(encoding="utf-8")
old = '    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks": (\n        "assignee_id",\n    ),\n'
assert p.count(old) == 1, p.count(old)
pin.write_text(p.replace(old, old + '    "PUT /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks/{task_id}/assignee": (\n        "assignee_id",\n    ),\n'), encoding="utf-8", newline="")
print("fix1 applied")

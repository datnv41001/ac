"""Run 95: an update policy that matches no row refuses silently (no SQLSTATE, no row changed), so the raw step of a contract by
a client contact is read with the number of rows it changed. Usage: r95_patch_silent.py <repo>"""
from pathlib import Path
import sys

repo = Path(sys.argv[1])
test = repo / "tests" / "test_influence_execution.py"
s = test.read_text(encoding="utf-8")
old = '''def prospect(**changes):
    """The body of a new prospect, with synthetic facts about a synthetic person or outlet."""
'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, '''def raw_update(bind, who, tenant, statement, names):
    """One raw UPDATE outside the API: its SQLSTATE and None when the database refused it, or None and the number of rows it
    changed when it went through (an update policy that matches no row refuses silently). The transaction is rolled back."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            rows = db.execute(text(statement), names).rowcount
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate, None
    return None, rows


''' + old)
old = '    assert raw_sqlstate(bind, alice, tenant, moving.format(which="sent_outside"), {"a": plain["id"]}) == "42501"\n'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, '    # The update policy of a line is for staff: the step by a client contact matches no row, which the database answers with\n'
                   '    # no error and no row changed; the same step by an editor changes one row.\n'
                   '    assert raw_update(bind, alice, tenant, moving.format(which="sent_outside"), {"a": plain["id"]}) == (None, 0)\n'
                   '    assert raw_update(bind, editor, tenant, moving.format(which="sent_outside"), {"a": plain["id"]}) == (None, 1)\n')
test.write_text(s, encoding="utf-8", newline="")
print("raw_update added")

"""Run 95: add the tests of AD-60 part three to tests/test_influence_execution.py (tests first), move the rival helpers of the
draft rival test to module level, add the owed message-level assertions of part two, and move the startup gate to version 4.
Every replacement is asserted to match exactly once. Usage: r95_patch_tests.py <repo> <W>"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = repo / "tests" / "test_influence_execution.py"
s = path.read_text(encoding="utf-8")


def swap(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


# 1. The nested helpers of the draft rival test become wrappers around the module-level helpers. The rival test of part one
# keeps its own copies, so every change of this step is counted inside the draft rival test alone.
head, s = s.split("def test_rival_writes_reach_every_refusal_of_the_draft_paths", 1)
s = "def test_rival_writes_reach_every_refusal_of_the_draft_paths" + s
swap("    import app.influence_execution as execution\n\n    owner, base, ((alice, a), _) = agency\n    editor = staff(api, base, owner, \"DraftRaceEditor\", \"editor\")\n",
     "    owner, base, ((alice, a), _) = agency\n    editor = staff(api, base, owner, \"DraftRaceEditor\", \"editor\")\n")
swap("    bind = bind_of()\n    real_clock = execution.clock\n\n    def run_with_rival(rival, call):\n", "    bind = bind_of()\n\n    def run_with_rival(rival, call):\n")
nested = re.compile(r"    def run_with_rival\(rival, call\):\n.*?(?=    ins = \"\"\"INSERT INTO influence_drafts)", re.S)
assert len(nested.findall(s)) == 1, len(nested.findall(s))
wrappers = '''    def rival(who, statement, names):
        return rival_of(bind, who, owner["tenant"], statement, names)

    def run_with_rival(rival, call):
        return with_rival(monkeypatch, rival, call)

    def run_with_flush_error(exc_factory, call):
        return with_flush_error(exc_factory, call)

'''
s = nested.sub(lambda match: wrappers, s)

# 2. The owed message-level assertions of part two: the two except IntegrityError branches by their text.
swap('        assert run_with_rival(rival(editor, rev, lambda: race(row)), lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER_CLEAN))).status_code == 409\n',
     '        refused(run_with_rival(rival(editor, rev, lambda: race(row)), lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER_CLEAN))), 409, "already changed")\n')
swap('        assert run_with_rival(rival(editor, chk, lambda: race(clean) | {"r": clean["current_revision"], "dg": clean["digest"]}), lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(clean))).status_code == 409\n',
     '        refused(run_with_rival(rival(editor, chk, lambda: race(clean) | {"r": clean["current_revision"], "dg": clean["digest"]}), lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(clean))), 409, "already found within scope")\n')
swap('        assert refused_by(dup, lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER))) == 409\n',
     '        refused(run_with_flush_error(dup, lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER))), 409, "already changed")\n')
swap('        assert refused_by(dup, lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(row))) == 409\n',
     '        refused(run_with_flush_error(dup, lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(row))), 409, "already found within scope")\n')
swap("    and answering 409. On SQLite the same branches are reached by a failure injected at the flush, and the guards of the\n    three tables are read directly.\"\"\"\n",
     "    and answering 409, the two branches of a taken number by their text. On SQLite the same branches are reached by a failure\n    injected at the flush, and the guards of the three tables are read directly.\"\"\"\n")
assert "def refused_by(exc_factory, call):" in s
s = head + s

# 3. The tests of part three stand before the startup gate.
part3 = (W / "tmp" / "r95_tests_part3.txt").read_text(encoding="utf-8").rstrip("\n")
marker = "\n\nclass SameConnection:\n"
swap(marker, "\n\n" + part3 + "\n\n\nclass SameConnection:\n")

# 4. The startup gate at version 4, in both files of the influence line.
swap("def test_startup_refuses_a_partial_influence_line_at_version_3():", "def test_startup_refuses_a_partial_influence_line_at_version_4():")
swap("With version 3 of the influence line installed the API starts; without the version table, with version 3 missing, with",
     "With version 4 of the influence line installed the API starts; without the version table, with version 4 missing, with")
path.write_text(s, encoding="utf-8", newline="")
for name in ("test_influence_execution.py", "test_influence.py"):
    file = repo / "tests" / name
    t = file.read_text(encoding="utf-8")
    for old, new in (("SET version = 4 WHERE version = 3", "SET version = 5 WHERE version = 4"),
                     ("DELETE FROM amc_acl.influence_versions WHERE version = 3", "DELETE FROM amc_acl.influence_versions WHERE version = 4"),
                     ("INSERT INTO amc_acl.influence_versions VALUES (4)", "INSERT INTO amc_acl.influence_versions VALUES (5)")):
        assert t.count(old) == 1, (name, old, t.count(old))
        t = t.replace(old, new)
    file.write_text(t, encoding="utf-8", newline="")
print("patched: tests/test_influence_execution.py", len(s.split("\n")), "lines; gate moved to version 4 in both files")

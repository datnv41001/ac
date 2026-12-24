# r121m_patch7.py — run 121, main session, patch 7 (applied once, marker file), after the first running-mode rehearsal
# (r121m-rehearse-running-2.log): the dry run of r121.py in the mode «suite still running» stopped with
# «NameError: name 'PREV_SQL' is not defined» — the variable (run 120's targeted numbers, read from its log) was defined
# inside the finished branch only, while the facts file names it in both modes. It is now read right after the test list.
# The finished branch computes the same values as before. Every anchor must occur the stated number of times.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch7.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)
path = T / "r121.py"
text = path.read_bytes().decode("utf-8")
OLD1 = ("    if SAME_LIST:\n"
        "        PREV_SQL = re.search(r\"(\\d+) passed, (\\d+) skipped\", c.log(\"AD-59f-sqlite-1.log\"))\n"
        "        assert PREV_SQL, \"the old targeted numbers of run 120 (the same four test files) must be readable from its log\"\n"
        "        c.fact(old_sqlite=[int(PREV_SQL.group(1)), int(PREV_SQL.group(2))])\n"
        "    FLOORMOVED = FLOOR != OLDFLOOR\n")
NEW1 = "    FLOORMOVED = FLOOR != OLDFLOOR\n"
OLD2 = ("c.fact(test_list=TESTLIST, same_list_as_run120=SAME_LIST, old_four=OLD_FOUR)\n")
NEW2 = ("c.fact(test_list=TESTLIST, same_list_as_run120=SAME_LIST, old_four=OLD_FOUR)\n"
        "PREV_SQL = None  # run 120's targeted numbers (the same four test files), read in BOTH modes: the facts file names them\n"
        "if SAME_LIST:\n"
        "    PREV_SQL = re.search(r\"(\\d+) passed, (\\d+) skipped\", c.log(\"AD-59f-sqlite-1.log\"))\n"
        "    assert PREV_SQL, \"the old targeted numbers of run 120 (the same four test files) must be readable from its log\"\n"
        "    c.fact(old_sqlite=[int(PREV_SQL.group(1)), int(PREV_SQL.group(2))])\n")
assert text.count(OLD1) == 1, text.count(OLD1)
assert text.count(OLD2) == 1, text.count(OLD2)
text = text.replace(OLD1, NEW1).replace(OLD2, NEW2)
path.write_bytes(text.encode("utf-8"))
MARK.write_text("patch 7 applied: PREV_SQL read in both modes (NameError in the running mode)\n", encoding="utf-8")
print("patch 7 applied")

"""Run 133 (main session): exact-match re-anchoring of the GENERATED lock-phase shell scripts (name-substituted copies of the
run-132 tools). Every replacement must be found exactly as often as stated (default once); nothing else changes. The tool may
be called again: a pair that is already applied is skipped. The clock times, the floor numbers and the commit of the item are
never typed here: the scripts read them from files and Git.
Usage: r133m_fix_shell.py"""
from pathlib import Path

T = Path(__file__).resolve().parent


def fix(name, pairs):
    path = T / name
    text = path.read_text(encoding="utf-8")
    done = 0
    for old, new, *count in pairs:
        want = count[0] if count else 1
        if text.count(old) == 0 and text.count(new) >= want:  # a second call of this tool: the pair was applied before
            continue
        assert text.count(old) == want, (name, old[:70], text.count(old), want)
        text = text.replace(old, new)
        done += 1
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"re-anchored {name}: {done} replacements")


ONE = '[ "${#TESTS[@]}" -eq 1 ] || { echo "THE TEST LIST MUST HOLD THE ONE NEW TEST (${#TESTS[@]})"; exit 1; }'
TWO = '[ "${#TESTS[@]}" -eq 2 ] || { echo "THE TEST LIST MUST HOLD THE TWO NEW TESTS (${#TESTS[@]})"; exit 1; }'

fix("r133_a.sh", [
    ('[ "$(git rev-parse --short HEAD)" = "cef150e" ]', '[ "$(git rev-parse --short HEAD)" = "a8eaa79" ]'),
])
fix("r133_item.sh", [
    ("tests/test_support_desk.py, a file that exists — part two adds two test functions to it",
     "tests/test_error_response_hygiene.py, a file that exists — part three adds one parametrized test function to it"),
    ("ruff runs on the file, the two new", "ruff runs on the file, the new"),
    ("tests (tmp/r133-item-tests.txt) run on SQLite (AMC_TEST_PG unset)", "test (tmp/r133-item-tests.txt) runs on SQLite (AMC_TEST_PG unset)"),
    ('= "cef150e" ] || { echo "HEAD IS NOT cef150e"; exit 1; }', '= "a8eaa79" ] || { echo "HEAD IS NOT a8eaa79"; exit 1; }'),
    (TWO, ONE),
    ("(part two adds tests to an existing file)", "(part three adds a test to an existing file)"),
    ("# ---- ruff on the file, then the two new tests on SQLite", "# ---- ruff on the file, then the new test on SQLite"),
    ("AD-61 part two tests, targeted tests on SQLite", "AD-61 part three tests, targeted tests on SQLite"),
])
fix("r133_lab.sh", [
    ("lab arm of the two new tests (tmp/r133-item-tests.txt)", "lab arm of the new test (tmp/r133-item-tests.txt)"),
    ("AD-61 part two tests, targeted tests on the lab", "AD-61 part three tests, targeted tests on the lab", 2),
    (TWO, ONE),
])
fix("r133_c.sh", [
    ("(cef150e or the item", "(a8eaa79 or the item"),
    ('"AD-61 part two tests:"*) HAS_ITEM=1 ;;', '"AD-61 part three tests:"*) HAS_ITEM=1 ;;'),
    ('= "cef150e" ] || { echo "REHEARSAL HEAD IS NEITHER THE ITEM COMMIT NOR cef150e"; exit 1; }',
     '= "a8eaa79" ] || { echo "REHEARSAL HEAD IS NEITHER THE ITEM COMMIT NOR a8eaa79"; exit 1; }'),
    ('= "cef150e" ] || { echo "HEAD MOVED WITHOUT AN ITEM COMMIT"; exit 1; }', '= "a8eaa79" ] || { echo "HEAD MOVED WITHOUT AN ITEM COMMIT"; exit 1; }'),
])

# ---- the sandbox test of the lock script: every anchor moves to run 133; case 18 needs a commit BEFORE the tests of part two
OLD18 = """echo "=== 18. the floor check with a copy of the lock script whose floor differs OUTSIDE docs/ (13eddc9: before the page change of run 127 and the tests of part one — must refuse)"
sed 's/FLOOR=45abeb3/FLOOR=13eddc9/' "$L" > "$S/r133m_lock_floor.sh"; cmp -s "$L" "$S/r133m_lock_floor.sh" && { echo "NOT OK the sed changed nothing"; FAIL=$((FAIL + 1)); }
check REFUSE "THE CODE TREE IS NOT THE TREE OF THE FLOOR:" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$S/r133m_lock_floor.sh"
grep -a -c "app/static/billing-desk.js" "$S/last.out" | grep -q '^1$' && echo "OK    the refusing output names app/static/billing-desk.js" || { echo "NOT OK the file outside docs/ is not named"; FAIL=$((FAIL + 1)); }"""
NEW18 = """echo "=== 18. the floor check with a copy of the lock script whose floor differs OUTSIDE docs/ (cef150e: the records commit of run 132, before the tests of part two — must refuse)"
sed 's/FLOOR=40b689d/FLOOR=cef150e/' "$L" > "$S/r133m_lock_floor.sh"; cmp -s "$L" "$S/r133m_lock_floor.sh" && { echo "NOT OK the sed changed nothing"; FAIL=$((FAIL + 1)); }
check REFUSE "THE CODE TREE IS NOT THE TREE OF THE FLOOR:" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$S/r133m_lock_floor.sh"
grep -a -c "tests/test_support_desk.py" "$S/last.out" | grep -q '^1$' && echo "OK    the refusing output names tests/test_support_desk.py" || { echo "NOT OK the file outside docs/ is not named"; FAIL=$((FAIL + 1)); }"""
path = T / "r133m_locktest.sh"
text = path.read_text(encoding="utf-8")
if text.count(OLD18) == 1:
    text = text.replace(OLD18, "@@BLOCK18@@")
    assert text.count("FLOOR=45abeb3") == 1 and text.count("cef150e") == 9, (text.count("FLOOR=45abeb3"), text.count("cef150e"))
    text = text.replace("FLOOR=45abeb3", "FLOOR=40b689d").replace("cef150e", "a8eaa79").replace("@@BLOCK18@@", NEW18)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("re-anchored r133m_locktest.sh: anchors moved to run 133")
else:
    assert text.count(NEW18) == 1 and "cef150e~1" not in text and text.count("a8eaa79") >= 8, "the sandbox test is neither the copy of run 132 nor re-anchored"
    print("r133m_locktest.sh: already re-anchored")

# ---- the mutation step: a new header (the mutants of part three live in memory, no scratch copy) and the first line of its log
HEADER = """# Run 133, part MUTATE (REAL mode ONLY; under the lock, AFTER the lab arm has ended and BEFORE the default suite — the order
# the sheet names): the mutation driver $W/tmp/q133_mutate.py (3 mutants + 2 controls, part three of AD-61: three mutants IN
# MEMORY by the pytest plugin $W/tmp/r133mut.py — the app answers an unhandled exception with its own text, with its traceback,
# with the SQL statement and its bound values; no scratch copy of the lab database is made), with --label=lock (its per-attempt
# logs under $W/tmp/r133-w0/logs are named r133-lock-… and a repeated label overwrites them), on the CLEAN tree of the item
# commit, the lab environment sourced in a subshell exactly as r125_mutate.sh does (never printed), AMC_TEST_PG=1, PYTHONPATH=.
# from the repo, cwd = the repo.
# The output goes to logs/AD-61d-mut-lab-N.log (NEVER overwritten: the next free number), first line «tree <item short
# hash> uncommitted=0 | mutations of part three of AD-61 (q133_mutate.py, in memory only), started HH:MM:SS on
# YYYY-MM-DD», last line «exit=N». The script stops unless the RESULT line says 3 of 3 mutants killed and 2 of 2 controls
# stayed green, the exit is 0, the tree line says the tree is unchanged, and git status is clean. The lab's test database gets
# the rows of the test only; the driver still counts the databases under amc_test_r133% at the end (the log must end with
# zero left). NO migrate in this run: the script refuses if a migrate log exists.
# Refuses under REHEARSAL=1 (the rehearsal stands on the placeholder mutation log of the workspace).""".split("\n")
path = T / "r133_mutate.sh"
lines = path.read_text(encoding="utf-8").split("\n")
if lines[1].startswith("# Run 133, part MUTATE (REAL mode ONLY; under the lock, AFTER the lab arm has ended and BEFORE"):
    print("r133_mutate.sh: already re-anchored")
else:
    assert lines[1].startswith("# Run 133, part MUTATE") and lines[14] == "set -uo pipefail", (lines[1][:40], lines[14])
    lines[1:14] = HEADER
    text = "\n".join(lines)
    OLD = "mutations of part two of AD-61 (q133_mutate.py, scratch copies only), started"
    assert text.count(OLD) == 1, text.count(OLD)
    text = text.replace(OLD, "mutations of part three of AD-61 (q133_mutate.py, in memory only), started")
    path.write_text(text, encoding="utf-8", newline="\n")
    print("re-anchored r133_mutate.sh: new header, first line of the log")

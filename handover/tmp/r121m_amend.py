# r121m_amend.py — run 121, main session, UNDER THE LOCK, right after the item commit and before anything else consumed its
# hash: the subject of the item commit said «4 new lab-only test functions» while only two of the four new test functions are
# lab-only (the other two run on SQLite too — that is why the floor gains 2 passed and 3 skipped). The message is corrected
# from the diff (counts by command) and the commit is amended: same tree (asserted), same parent, same author date.
# The new short hash goes to tmp/r121-item-commit.txt (the only file outside Git that held the old one; checked by grep).
import pathlib, re, subprocess, sys

W = pathlib.Path(sys.argv[1])
repo = W / "main"
T = W / "tmp"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


OLD7 = git("rev-parse", "--short", "HEAD")
assert (T / "r121-item-commit.txt").read_text(encoding="utf-8").strip() == OLD7, "the item-commit file names another commit"
assert git("rev-parse", "--short", "HEAD~1") == "e10d011" and git("status", "--porcelain") == "", "the item commit sits on the records of run 120 and the tree is clean"
subject = git("log", "-1", "--format=%s")
OLD_FIRST = "AD-59 part two tests and mutations: 4 new lab-only test functions in tests/test_billing_balance.py"
assert subject == OLD_FIRST, subject
added = [l[1:] for l in git("show", "--format=", "--unified=0", "HEAD", "--", "tests/test_billing_balance.py").splitlines() if l.startswith("+") and not l.startswith("+++")]
funcs = [m.groups() for m in (re.match(r"def (test_\w+)\((.*)\)", l) for l in added) if m]
LABONLY = [name for name, args in funcs if args.split(",")[0].strip() == "lab"]
assert len(funcs) == 4 and len(LABONLY) == 2, (funcs, LABONLY)
TREE_BEFORE = git("rev-parse", "HEAD^{tree}")
msg = T / "r121-commit-msg-item.txt"
text = msg.read_text(encoding="utf-8")
first, rest = text.split("\n", 1)
NEW_FIRST = f"AD-59 part two tests and mutations: {len(funcs)} new test functions ({len(LABONLY)} of them lab-only) in tests/test_billing_balance.py"
assert first == OLD_FIRST
msg.write_text(NEW_FIRST + "\n" + rest, encoding="utf-8", newline="\n")
subprocess.run(["git", "-C", str(repo), "commit", "--amend", "-q", "-F", str(msg)], check=True)
NEW7 = git("rev-parse", "--short", "HEAD")
assert git("rev-parse", "HEAD^{tree}") == TREE_BEFORE, "the amend must not change the tree"
assert git("rev-parse", "--short", "HEAD~1") == "e10d011" and git("status", "--porcelain") == ""
assert git("log", "-1", "--format=%s").startswith("AD-59 part two tests and mutations: 4 new test functions (2 of them lab-only)")
assert git("show", "--numstat", "--format=", "HEAD").strip() == "175\t0\ttests/test_billing_balance.py"
(T / "r121-item-commit.txt").write_text(NEW7 + "\n", encoding="utf-8", newline="\n")
print(f"amended: {OLD7} -> {NEW7}; tree {TREE_BEFORE[:12]} unchanged; parent e10d011; subject: {git('log', '-1', '--format=%s')}")
print("lab-only:", ", ".join(LABONLY))

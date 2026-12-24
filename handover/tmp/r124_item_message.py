"""Run 124: the message of the item commit of the refund decision note. Every number is read from the logs of this run
(the targeted tests on SQLite and on the lab), from the append log of the fingerprint and from Git (the diff that is
about to be committed); nothing is typed by hand. The commit carries exactly the item files of tmp/r124-item-files.txt
plus the runtime lock record the append wrote.
Usage: r124_item_message.py <repo> <W>   (after part FP, before the item commit)"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59j"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r124-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
LOCKREC = "migrations/registry-runtime.lock.json"
CHANGED = sorted(line[3:].strip().replace("\\", "/") for line in git("status", "--porcelain").splitlines() if line.strip())
assert CHANGED == sorted(FILES + [LOCKREC]), CHANGED  # the tree holds exactly the item files plus the lock record (new files included)
sql = (W / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
lab = (W / "logs" / f"{LB}-lab-1.log").read_text(encoding="utf-8", errors="replace")
S = re.search(r"^(\d+) passed, (\d+) skipped in ([\d.]+)s", sql, re.M)
L = re.search(r"^(\d+) passed in ([\d.]+)s", lab, re.M)
assert S and L, (S, L)
assert "pytest exit=0" in sql and "pytest exit=0" in lab
assert int(L.group(1)) == int(S.group(1)) + int(S.group(2)), (S.groups(), L.groups())  # the lab arm runs what SQLite skips
append = (W / "logs" / f"{LB}-fp-append.out").read_text(encoding="utf-8", errors="replace")
FP = re.search(r"^recorded ([0-9a-f]{64}) for", append, re.M)
assert FP, append[-200:]
NO = len(json.loads((repo / LOCKREC).read_text(encoding="utf-8"))["fingerprints"])
CONTRACT = (repo / "migrations" / "billing_contract.py").read_text(encoding="utf-8")
assert "[1, 2, 3, 4, 5]" in CONTRACT
SQL = (repo / "migrations" / "billing" / "005_refund_note.sql").read_text(encoding="utf-8")
SQLLINES = len(SQL.rstrip().split("\n"))
assert "decision_note varchar(160) NOT NULL DEFAULT ''" in SQL and SQL.rstrip().endswith("INSERT INTO amc_acl.billing_versions VALUES (5);")
SHEET = (W / "tmp" / "r124-sheet-commit.txt").read_text(encoding="utf-8").strip()
FUNCS = len(re.findall(r"^def test_", (repo / "tests" / "test_billing_payments.py").read_text(encoding="utf-8"), re.M))
NEWIDS = 3  # asserted below by name against the diff of the test file
DIFFPAY = git("diff", f"SHEET~0".replace("SHEET~0", "HEAD"), "--", "tests/test_billing_payments.py") if False else git("diff", "HEAD", "--", "tests/test_billing_payments.py")
assert "def test_the_note_of_a_refund_decision_is_kept_with_the_refund" in DIFFPAY and "def test_the_note_of_a_refund_decision_is_kept_by_the_database" in DIFFPAY, "the new tests of the note"
text = f"""AD-59 decision note code: the note of a refund decision is kept with the refund — 005_refund_note.sql raises the billing line to [1, 2, 3, 4, 5]

The sheet of the note was amended and committed BEFORE this code ({SHEET}: fields 8, 9 and 11). One commit of
{len(FILES)} item files plus the runtime lock record:

- migrations/billing/005_refund_note.sql (new, {SQLLINES} lines): the column decision_note varchar(160) NOT NULL DEFAULT ''
  on billing_refunds; CREATE OR REPLACE of amc_acl.billing_refund_step (one new line: the note is fixed once the refund
  left 'requested') and of amc_acl.refund_decide (the UPDATE writes decision_note=p_note; SECURITY DEFINER kept); the
  billing line ends with the version row 5.
- migrations/apply.py: the publisher registers 005_refund_note.sql; migrations/billing_contract.py: the startup gate
  demands [1, 2, 3, 4, 5]; tests/test_billing.py keeps its gate test true (the tamper numbers move to 6 and 7, the
  untouched line reads [1, 2, 3, 4, 5]).
- app/billing_models.py: the column and the SQLite mirror of the trigger in GUARDS (the record step refuses a change of
  the note); app/billing_payments.py: the SQLite write path stores the note, refund_view returns it as decision_note,
  the audit event billing.refund_decided carries it as note. The page is NOT changed in this run; the note stays
  optional (empty when nothing typed); «a rejection needs a note» stays an open question.
- tests/test_billing_payments.py ({FUNCS} test functions): {NEWIDS} new collected ids for the note —
  test_the_note_of_a_refund_decision_is_kept_with_the_refund[sqlite] and [postgres] and the lab-only
  test_the_note_of_a_refund_decision_is_kept_by_the_database (tests-first: red on the old code with
  KeyError: 'decision_note'; the SQLite mirror red on the old GUARDS with «assert not blocked»).

The fingerprint of the uncommitted tree was recorded before the migrate command of the lock phase (no. {NO}, {FP.group(1)[:12]});
that migrate APPLIED 005_refund_note.sql on the real lab (the lab still stood at [1, 2, 3, 4]; the draft had run on two
scratch copies of the lab database in the pre-lock rehearsal, where the publisher path refused the first draft —
«function result type must be specified», a lost RETURNS trigger — repaired before the lock);
targeted tests on SQLite {S.group(1)} passed {S.group(2)} skipped ({S.group(3)} s), {L.group(1)} passed on the lab branch ({L.group(2)} s);
ruff clean. The default suite follows on the clean tree of this commit; run 124 records its numbers
(a new floor: the new tests of the note add tests to the default suite).
"""
out = W / "tmp" / "r124-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files + the lock record, SQLite {S.group(1)}/{S.group(2)}, lab {L.group(1)}, fingerprint {FP.group(1)[:12]} no. {NO}, {SQLLINES} SQL lines, {FUNCS} test functions")

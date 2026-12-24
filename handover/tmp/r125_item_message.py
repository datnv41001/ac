"""Run 125: the message of the item commit of part three except tests. Every number is read from the logs of this run
(the targeted tests on SQLite and on the lab), from the append log of the fingerprint and from Git (the diff that is
about to be committed); nothing is typed by hand. The commit carries exactly the item files of tmp/r125-item-files.txt
plus the runtime lock record the append wrote (fingerprint no. 223; NO migrate in this run: nothing of the database
changes — the lab keeps the billing line [1, 2, 3, 4, 5]).
Usage: r125_item_message.py <repo> <W>   (after part FP, before the item commit)"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59k"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r125-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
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
SHEET = (W / "tmp" / "r125-sheet-commit.txt").read_text(encoding="utf-8").strip()
NUM = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1]))
       for line in git("diff", "--numstat", "HEAD", "--", *FILES).strip().split("\n")}
CODEADD, CODEDEL = NUM["app/billing_payments.py"]
TESTADD, TESTDEL = NUM["tests/test_billing_payments.py"]
assert (CODEDEL, TESTADD, TESTDEL) == (6, 171, 1), NUM  # six lines of the two guard copies; the tests grow
PAY = (repo / "app/billing_payments.py").read_text(encoding="utf-8")
GUARDS = len(re.findall(r"if attempt\.state != \"scheduled\":", PAY))
assert GUARDS == 1, GUARDS  # after the fix exactly one guard block stands in write_run
FUNCS = len(re.findall(r"^def test_", (repo / "tests" / "test_billing_payments.py").read_text(encoding="utf-8"), re.M))
DIFFPAY = git("diff", "HEAD", "--", "tests/test_billing_payments.py")
NEWIDS = ["test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing[sqlite]",
          "test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing[postgres]",
          "test_a_draft_invoice_is_not_paid_until_it_is_issued[sqlite]",
          "test_a_draft_invoice_is_not_paid_until_it_is_issued[postgres]",
          "test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund"]
for nid in NEWIDS:
    assert f"def {nid.split('[')[0]}" in DIFFPAY, nid  # the new test functions stand in the diff about to be committed
text = f"""AD-59 part three except tests: the refusals and `except` branches of part three measured — app/billing_payments.py
loses the two copies of the guard of write_run (six lines, behaviour unchanged), tests/test_billing_payments.py gains
the tests

The sheet of part three was amended and committed BEFORE this code ({SHEET}: fields 8 and 11). One commit of
{len(FILES)} item files plus the runtime lock record:

- app/billing_payments.py (-{CODEDEL} lines, behaviour unchanged): the SAME guard block `if attempt.state != "scheduled":
  ... continue` stood THREE times in a row in write_run since c054c7b; the two copies are removed (the mutation of the
  guard was masked by its copies: on a clone of the unfixed tree the driver run --masked reported SURVIVED on both arms
  and the plain spec was BROKEN, «occurs 3 times»; a decision row of archive part B records the de-duplication).
  app/ is inside the fingerprint scope, so this run records a NEW fingerprint (no. {NO}) and does NOT migrate: nothing
  of the database changes and the lab keeps the billing line [1, 2, 3, 4, 5].
- tests/test_billing_payments.py (+{TESTADD}/-{TESTDEL}, {FUNCS} test functions): the refusal and `except` branches of
  the six writing routes, the shared helper conflict_of, the SQLite arm writers, the policy arm and the guard of
  write_run now have tests — {len(NEWIDS)} new collected ids on SQLite
  ({', '.join(NEWIDS)}) and the lab-only test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes;
  two existing tests gained assertions (a stale version at the record of a refund; a first policy with a version other
  than 0) and the word a refusal test looks for was made precise («thành công» -> «chỉ hoàn tiền cho», because both
  refusals of a refund carry «thành công» and mutation 25 survived the first rehearsal).

The fingerprint of the uncommitted tree was recorded before any lab command (no. {NO}, {FP.group(1)[:12]}); the targeted
tests on SQLite ran {S.group(1)} passed {S.group(2)} skipped ({S.group(3)} s) and the lab arm of the five test files
{L.group(1)} passed ({L.group(2)} s); ruff clean. The mutation measurement on the lab and the default suite follow on
the clean tree of this commit; run 125 records their numbers (a new floor: the new tests add tests to the default suite).
"""
out = W / "tmp" / "r125-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files + the lock record, app -{CODEDEL}, tests +{TESTADD}/-{TESTDEL}, guards left {GUARDS}, SQLite {S.group(1)}/{S.group(2)}, lab {L.group(1)}, fingerprint {FP.group(1)[:12]} no. {NO}, {FUNCS} test functions")

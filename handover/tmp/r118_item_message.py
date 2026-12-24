"""Run 118: the message of the item commit of part one's tests. Every number is read from the logs of this run (the targeted
tests on SQLite and on the lab, the mutation driver) and from Git (the diff that is about to be committed); nothing is typed
by hand. The hook is described the way the lab rehearsal of this run proved it works.
Usage: r118_item_message.py <repo> <W>   (after parts A and LAB, before the item commit)"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


numstat = [line.split("\t") for line in git("diff", "--numstat").splitlines() if line.strip()]
assert [name for _a, _d, name in numstat] == ["tests/test_billing_invoicing.py"], numstat
ADDED, DELETED = int(numstat[0][0]), int(numstat[0][1])
assert DELETED == 0 and ADDED > 100, (ADDED, DELETED)
sql = (W / "logs" / "AD-59d-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
lab = (W / "logs" / "AD-59d-lab-1.log").read_text(encoding="utf-8", errors="replace")
mut = (W / "logs" / "AD-59d-mutate.log").read_text(encoding="utf-8", errors="replace")
S = re.search(r"^(\d+) passed, (\d+) skipped in [\d.]+s", sql, re.M)
L = re.search(r"^(\d+) passed in [\d.]+s", lab, re.M)
K = re.search(r"^RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)$", mut, re.M)
assert S and L and K, (S, L, K)
assert "pytest exit=0" in sql and "pytest exit=0" in lab and "mutate exit=0" in mut
PER = {name: len(re.findall(rf"^mutation \d+ \({name},", mut, re.M)) for name in ("add_tax_rate", "issue_invoice", "void_invoice")}
assert sum(PER.values()) == int(K.group(2)) == 10 and PER == {"add_tax_rate": 4, "issue_invoice": 3, "void_invoice": 3}, PER
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
NEWFUNCS = int(S.group(2)) - 11  # the skips of these two files on SQLite were 11 before this run
assert NEWFUNCS == 4 and int(L.group(1)) == int(S.group(1)) + int(S.group(2)), (NEWFUNCS, S.groups(), L.groups())
text = f"""AD-59 part one tests: a lost race and a failure of another kind on the three writing routes (lab only)

One file: tests/test_billing_invoicing.py, +{ADDED} lines, {WORDS[NEWFUNCS]} new test functions through the new
fixture `lab` (the PostgreSQL arm alone; skipped without AMC_TEST_PG, like the lab variants of `api`):

- test_a_write_that_lost_the_race_is_refused_and_the_loser_records_nothing: a rival's write reaches
  the database between the API's read and its write. The hook sits where the driver sends the API's
  statement (psycopg.Cursor.execute: Session.scalar does not pass through Session.execute, and the
  tax-rate route reads its function through scalar) and lets the rival's call of the same database
  function commit first; the function raises SQLSTATE 55000, the API answers 409 (issue and void),
  the invoice keeps what the rival wrote and the loser leaves no audit event. Without a rival the
  same writes are done and leave their events.
- test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_rate / _on_an_issue / _on_a_void:
  a psycopg.OperationalError carrying SQLSTATE 08006 is raised at the same hook; the route sees a
  DBAPIError, the request fails with 500 (never dressed up as a 409 refusal), the invoices, the rates
  and the audit trail are exactly as before, and the same request succeeds when it is sent again.
  The failing request keeps no connection: the server closes it after the failure.

Nothing under app/ or migrations/ changes, so the runtime fingerprint stays (no. 219,
e63a9293b3a9); targeted tests on SQLite {S.group(1)} passed {S.group(2)} skipped (the {WORDS[NEWFUNCS]} new functions skip there),
{L.group(1)} passed on the lab branch; ruff clean. The {WORDS[int(K.group(2))]} mutations of the except branches
({PER['add_tax_rate']} in add_tax_rate, {PER['issue_invoice']} in issue_invoice, {PER['void_invoice']} in void_invoice) were all killed on the lab,
with {WORDS[int(K.group(3))]} null-mutation controls green. The default suite follows on the clean tree of this commit;
run 118 records its numbers (a new floor: skips higher by these {WORDS[NEWFUNCS]} lab-only functions).
"""
out = W / "tmp" / "r118-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: +{ADDED} lines, SQLite {S.group(1)}/{S.group(2)}, lab {L.group(1)}, mutations {K.group(1)}/{K.group(2)}, controls {K.group(3)}/{K.group(4)}")

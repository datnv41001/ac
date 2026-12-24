"""Run 119: the message of the item commit of part two's code. Every number is read from the logs of this run (the
targeted tests on SQLite and on the lab), from the append log of the fingerprint and from Git (the diff that is about
to be committed); nothing is typed by hand. The commit carries exactly the item files of tmp/r119-item-files.txt plus
the runtime lock record the append wrote.
Usage: r119_item_message.py <repo> <W>   (after part FP, before the item commit)"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59e"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r119-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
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
assert "[1, 2, 3]" in CONTRACT
BAL = (repo / "app" / "billing_balance.py").read_text(encoding="utf-8")
ROUTES = len(re.findall(r"^@router\.(?:post|get)\(", BAL, re.M))
FUNCS = len(re.findall(r"^def test_", (repo / "tests" / "test_billing_balance.py").read_text(encoding="utf-8"), re.M))
SHEET = (W / "tmp" / "r119-sheet-commit.txt").read_text(encoding="utf-8").strip()
text = f"""AD-59 part two code: proration preview, trial and credits — 003_balance.sql raises the billing line to [1, 2, 3]

The sheet of part two was amended and committed BEFORE this code ({SHEET}: fields 8, 9 and 11). One commit of
{len(FILES)} item files plus the runtime lock record:

- migrations/billing/003_balance.sql (new): billing line version 3 — the trial_end column of subscriptions, written
  once at subscribe time, and the append-only table billing_credits of one tenant; the fixed-column trigger of the
  subscription gains trial_end; the ledger ends with the version row.
- migrations/apply.py: the publisher registers 003_balance.sql (the design brief had omitted it; the main session
  added the registration on the clone before the lab rehearsal).
- migrations/billing_contract.py: the startup gate demands [1, 2, 3]; tests/test_billing.py keeps its gate test true.
- app/billing_models.py: Subscription.trial_end and the BillingCredit mirror; app/billing.py: the trial
  (Subscribe.trial_days, GET /subscription answers trial_end); app/billing_invoicing.py: the trial period opens no
  invoice; app/billing_balance.py (new): the proration preview that writes nothing and the credits routes
  ({ROUTES} routes in the new module); app/main.py includes the new router. Rule added in review: an invoice that
  carries credit is not voided (409 in void_invoice, before any write).
  Known limit: this check sits in the route and locks no row; on PostgreSQL a use and a void of the same invoice at the
  same instant could both pass it. A rule at the database level belongs to part three.
- tests/test_billing_balance.py (new, {FUNCS} test functions, the pure arithmetic with the hand numbers of the design);
  tests/test_body_identifier_inventory.py pins POST /credits (invoice_id, credit_id).

The fingerprint of the uncommitted tree was recorded before the migrate command of the lock phase (no. {NO}, {FP.group(1)[:12]});
that command found the lab already at version 3: 003_balance.sql had first been applied during the pre-lock rehearsal on a
scratch clone whose own lock record carried the same runtime tree;
targeted tests on SQLite {S.group(1)} passed {S.group(2)} skipped ({S.group(3)} s), {L.group(1)} passed on the lab branch ({L.group(2)} s);
ruff clean. The default suite follows on the clean tree of this commit; run 119 records its numbers
(a new floor: the new test file adds tests to the default suite).
"""
out = W / "tmp" / "r119-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files + the lock record, SQLite {S.group(1)}/{S.group(2)}, lab {L.group(1)}, fingerprint {FP.group(1)[:12]} no. {NO}, {ROUTES} routes, {FUNCS} new test functions")

"""Run 122: the message of the item commit of part three's code. Every number is read from the logs of this run (the
targeted tests on SQLite and on the lab), from the append log of the fingerprint and from Git (the diff that is about
to be committed); nothing is typed by hand. The commit carries exactly the item files of tmp/r122-item-files.txt plus
the runtime lock record the append wrote.
Usage: r122_item_message.py <repo> <W>   (after part FP, before the item commit)"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59h"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r122-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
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
assert "[1, 2, 3, 4]" in CONTRACT
PAY = (repo / "app" / "billing_payments.py").read_text(encoding="utf-8")
ROUTES = len(re.findall(r"^@router\.(?:post|get)\(", PAY, re.M))
FUNCS = len(re.findall(r"^def test_", (repo / "tests" / "test_billing_payments.py").read_text(encoding="utf-8"), re.M))
SHEET = (W / "tmp" / "r122-sheet-commit.txt").read_text(encoding="utf-8").strip()
text = f"""AD-59 part three code: assumed gateway, payments, refunds and dunning — 004_payments.sql raises the billing line to [1, 2, 3, 4]

The sheet of part three was amended and committed BEFORE this code ({SHEET}: fields 8, 9 and 11). One commit of
{len(FILES)} item files plus the runtime lock record:

- migrations/billing/004_payments.sql (new): billing line version 4 — the append-only tables billing_payments,
  billing_refunds, billing_dunning_attempts and billing_dunning_policies, all RLS ENABLE and FORCE with no write grant
  for amc_runtime: every write goes through a SECURITY DEFINER function that takes the tenant's advisory lock; the
  subscription gains past_due and unpaid, the invoice gains paid (with paid_at); the void rule moves to the database
  (the invoice trigger and invoice_void keep the advisory lock and refuse a covered invoice); the ledger ends with the
  version row.
- migrations/apply.py: the publisher registers 004_payments.sql; migrations/billing_contract.py: the startup gate
  demands [1, 2, 3, 4]; tests/test_billing.py keeps its gate test true.
- app/billing_payments.py (new): the Gateway interface and the ONE assumed gateway in process (deterministic on
  simulated_outcome, no network, no secret; {ROUTES} routes: the payment, its list, the refund, its decision and its
  record, the dunning run, the schedule and the policy); app/billing.py: past_due keeps work, unpaid grants nothing but
  pays and cancels again; app/billing_models.py mirrors the four tables and paid_at; app/billing_invoicing.py refuses a
  void of a paid or credit-covered invoice before any write; app/billing_balance.py subtracts the covered amount in
  due_minor; app/main.py includes the new router.
- tests/test_billing_payments.py (new, {FUNCS} test functions, the assumed gateway, a payment that pays, the request
  key, the dunning schedule, the refund ceiling, the roles; SQLite and the lab branch); the identifier inventory keeps
  its entries (the invoice, the payment and the refund are path parameters).

The fingerprint of the uncommitted tree was recorded before the migrate command of the lock phase (no. {NO}, {FP.group(1)[:12]});
that command found the lab already at version 4: 004_payments.sql ran first on a scratch copy of the rebuilt lab database (where the
lab arm of the tests was red twice for two faults of the tests — the pinned policy count of the subscription tables, and the state read
of the moved-rules test — then green; the migration and the code were not changed for it) and was then applied to the lab during the
pre-lock rehearsal on a scratch clone whose own lock record carried the same runtime tree;
targeted tests on SQLite {S.group(1)} passed {S.group(2)} skipped ({S.group(3)} s), {L.group(1)} passed on the lab branch ({L.group(2)} s);
ruff clean. The default suite follows on the clean tree of this commit; run 122 records its numbers
(a new floor: the new test file adds tests to the default suite).
"""
out = W / "tmp" / "r122-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files + the lock record, SQLite {S.group(1)}/{S.group(2)}, lab {L.group(1)}, fingerprint {FP.group(1)[:12]} no. {NO}, {ROUTES} routes, {FUNCS} new test functions")

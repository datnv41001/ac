"""Run 116, under the lock, after the second lab arm: two expectations of the tests, not of the law.
(1) tests/test_billing.py, the startup gate: «UPDATE amc_acl.billing_versions SET version = 3» now meets two rows (versions 1 and
    2) and turns both into 3, which the primary key refuses before the gate is reached; the statement makes [3, 2] instead.
(2) tests/test_billing_invoicing.py, the raw-SQL negatives of PostgreSQL: a change of an issued invoice by raw SQL that is not a
    move (no version step) is refused by the first check of the trigger with SQLSTATE 55000 («a move is the next version»), before
    the state machine speaks; the expected code was 42501. Nothing is written either way.
Usage: r116_patch4.py <repo or clone>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
gate = repo / "tests" / "test_billing.py"
text = gate.read_text(encoding="utf-8")
old = '"UPDATE amc_acl.billing_versions SET version = 3",'
assert text.count(old) == 1, text.count(old)
gate.write_text(text.replace(old, '"UPDATE amc_acl.billing_versions SET version = 3 WHERE version = 1",'), encoding="utf-8", newline="\n")
raw = repo / "tests" / "test_billing_invoicing.py"
text = raw.read_text(encoding="utf-8")
old = '    assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_invoices SET tax_minor = 0 WHERE id=:inv", names) == "42501"\n'
assert text.count(old) == 1, text.count(old)
new = ('    # Not a move (the version does not step): the first check of the trigger refuses it, before the state machine speaks.\n'
       '    assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_invoices SET tax_minor = 0 WHERE id=:inv", names) == "55000"\n')
raw.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print(f"patched {repo}: startup gate 1 edit, raw-SQL expectation 1 edit")

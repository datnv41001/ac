"""Run 116: build the STUB item files for the rehearsal of the lock-phase scripts (part A, part LAB's fingerprint steps, part COMMIT)
on a scratch clone. The stubs have the names of the item files of part one; their content is only enough to exercise the mechanics
(copy, comparison, test run, commit, fingerprint append). The real files come from r116-clone after the code review.
Usage: r116_stub_setup.py <repo at 462654e, read-only> <stub folder>"""
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
CHANGED = ["app/billing_models.py", "app/main.py", "migrations/billing_contract.py", "tests/test_billing.py", "tests/test_body_identifier_inventory.py"]
NEW = {
    "migrations/billing/002_invoicing.sql": "-- stub of the rehearsal, not product code\nCREATE TABLE public.billing_stub (id integer);\n",
    "app/billing_invoicing.py": '"""Stub of the rehearsal, not product code."""\nSTUB = 1\n',
    "tests/test_billing_invoicing.py": '"""Stub of the rehearsal, not a test of the product."""\n\n\ndef test_stub_of_the_rehearsal():\n    assert 1 == 1\n',
}
for name in CHANGED:
    blob = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{name}"], capture_output=True, check=True).stdout
    target = out / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(blob)
for name, text in NEW.items():
    target = out / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
print("stub files:", len(CHANGED) + len(NEW), "under", out)

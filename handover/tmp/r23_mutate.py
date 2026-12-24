"""Temporary mutation for the power check of tests/test_body_identifier_grants.py.
Usage: r23_mutate.py <repo> scope   (validate_scope no longer compares tenant and client)
       r23_mutate.py <repo> client  (change_client_scope no longer checks that the client belongs to the tenant)"""
import sys
from pathlib import Path

root, mode = Path(sys.argv[1]), sys.argv[2]
if mode == "scope":
    path, old, new = root / "app" / "delivery.py", "if not brand or (brand.tenant_id, brand.client_id) != (tenant_id, client_id):", "if not brand:"
else:
    path, old, new = root / "app" / "main.py", "    target(db, Client, tenant_id, body.client_id)\n", ""
text = open(path, encoding="utf-8", newline="").read()
eol = "\r\n" if "\r\n" in text else "\n"
old, new = old.replace("\n", eol), new.replace("\n", eol)
assert text.count(old) == 1, (mode, text.count(old))
open(path, "w", encoding="utf-8", newline="").write(text.replace(old, new))
print("mutation added:", mode)

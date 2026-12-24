"""Temporary mutation for the power check of the client scope test: change_client_scope no longer checks the client's tenant."""
import re, sys
from pathlib import Path

path = Path(sys.argv[1]) / "app" / "main.py"
text = open(path, encoding="utf-8", newline="").read()
pattern = r"    target\(db, Client, tenant_id, body\.client_id\)\r?\n(?=    record = db\.get\(Membership, \(tenant_id, member_id\), with_for_update=True\))"
assert len(re.findall(pattern, text)) == 1
open(path, "w", encoding="utf-8", newline="").write(re.sub(pattern, "", text))
print("mutation added: client")

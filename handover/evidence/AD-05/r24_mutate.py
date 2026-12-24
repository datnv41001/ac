"""Temporary mutation for the power check of tests/test_body_identifier_misc.py.
Usage: r24_mutate.py <repo> task      (an internal task no longer checks the campaign's tenant)
       r24_mutate.py <repo> workspace (the workspace key no longer includes the user)"""
import sys
from pathlib import Path

root, mode = Path(sys.argv[1]), sys.argv[2]
if mode == "task":
    path, old, new = root / "app" / "c3_tasks.py", 'campaign.tenant_id != tenant_id:', "False:"
else:
    path, old, new = root / "app" / "identity.py", 'f"amc:workspace:{user.id}:{body.request_id}"', 'f"amc:workspace:{body.request_id}"'
text = open(path, encoding="utf-8", newline="").read()
assert text.count(old) == 1, (mode, text.count(old))
open(path, "w", encoding="utf-8", newline="").write(text.replace(old, new))
print("mutation added:", mode)

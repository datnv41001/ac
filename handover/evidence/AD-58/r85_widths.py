"""Run 85: verify every varchar column in migrations/quotes/003_contracts.sql is wide enough for the longest value app/contracts.py can write."""
import re
import sys
from pathlib import Path

sql = Path(sys.argv[1]).read_text(encoding="utf-8")
cols = re.findall(r"^\s+([a-z_]+)\s+varchar\((\d+)\)", sql, re.M)
MAX_LEN = {
    "id": 36, "tenant_id": 36, "client_id": 36, "sow_id": 36, "sow_digest": 64, "title": 160, "currency": 3,
    "effective_from": 10, "effective_until": 10, "state": 10, "digest": 64, "author_id": 36, "request_key": 96,
    "request_digest": 64, "signed_by": 36, "contract_id": 36,
}
bad = 0
for col, width in cols:
    w, need = int(width), MAX_LEN[col]
    ok = w >= need
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {col}: varchar({w}) >= {need}")
print(f"checked: {len(cols)} | columns too narrow: {bad}")
sys.exit(1 if bad else 0)

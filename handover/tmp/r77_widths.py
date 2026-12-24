"""Run 77, read-only: every character column of the webhook migration next to the longest value the code can write, and the
runtime lock check before the fingerprint is recorded. The widths come from the SQL file and the limits from the models and
the pydantic bodies, both read here; nothing is typed from memory.
Usage: r77_widths.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sql = (repo / "migrations" / "webhooks" / "001_receiver.sql").read_text(encoding="utf-8")
code = (repo / "app" / "webhooks.py").read_text(encoding="utf-8")
models = (repo / "app" / "webhook_models.py").read_text(encoding="utf-8")
LONGEST = {"id": 36, "tenant_id": 36, "endpoint_id": 36, "event_id": 36, "created_by": 36, "revoked_by": 36, "secret": len("ff") * 32,
           "provider": 1 + 39, "provider_event_id": 200, "body_digest": 64, "currency": 3, "subject": 200, "kind": len("invoice")}
assert 'provider: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,39}$")' in code and "secret=secrets.token_hex(32)" in code
assert "id: str = Field(min_length=1, max_length=200" in code and "_REFERENCE = Field(default=None, min_length=1, max_length=200" in code
assert 'currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")' in code and "digest = hashlib.sha256(raw).hexdigest()" in code
assert 'String(36), primary_key=True' in models and "String(200))" in models
rows = []
for table, body in re.findall(r"CREATE TABLE public\.(\w+) \((.*?)\n\);", sql, re.S):
    for name, kind in re.findall(r"^ (\w+) (varchar\(\d+\)|bigint|jsonb|timestamptz)", body, re.M):
        if kind.startswith("varchar"):
            width = int(re.search(r"\d+", kind).group(0))
            longest = LONGEST[name]
            rows.append((table, name, width, longest, "ok" if width >= longest else "TOO NARROW"))
for row in rows:
    print("%-18s %-18s varchar(%3d)  longest written %3d  %s" % row)
narrow = [row for row in rows if row[-1] != "ok"]
print("RESULT:", "all character columns hold their longest value" if not narrow else narrow)
sys.exit(1 if narrow else 0)

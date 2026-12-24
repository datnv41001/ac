import sys
from pathlib import Path
path = Path(sys.argv[1]) / "migrations" / "apply.py"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
old = '''        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,)]:
            conn.execute((HERE / "billing" / "002_invoicing.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,), (2,)]:
            raise ValueError("Unsupported billing schema version")
'''
new = '''        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,)]:
            conn.execute((HERE / "billing" / "002_invoicing.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,)]:
            conn.execute((HERE / "billing" / "003_balance.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,), (2,), (3,)]:
            raise ValueError("Unsupported billing schema version")
'''
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("apply.py: migration 003 of the billing line registered")

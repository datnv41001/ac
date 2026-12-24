"""Run 70: wire the influence line into the migration publisher, the startup check and the router, and pin the new route in the
identifier inventory. Every edit is one replacement of a text that must occur exactly once; nothing is typed from memory:
each anchor is read from the file and printed before it is used.
Usage: r70_wire.py <repo> [--write]"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
CRLF = "\r\n"


def edit(name, changes):
    path = repo / name
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    body = raw.decode("utf-8").replace(CRLF, "\n")
    for old, new in changes:
        assert body.count(old) == 1, (name, body.count(old), old)
        print(f"--- {name}: anchor found once\n{old.rstrip()}")
        body = body.replace(old, new)
    out = body.replace("\n", CRLF) if crlf else body
    print(f"    crlf={crlf} lines {len(raw.decode('utf-8').splitlines())} -> {len(body.splitlines())}")
    if WRITE:
        path.write_bytes(out.encode("utf-8"))


edit("migrations/apply.py", [(
    """        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,)]:
            raise ValueError("Unsupported billing schema version")
""",
    """        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,)]:
            raise ValueError("Unsupported billing schema version")
        # The influence module is an independent line with its own version table, like the billing module.
        if not conn.execute("SELECT to_regclass('amc_acl.influence_versions')").fetchone()[0]:
            conn.execute((HERE / "influence" / "001_briefs.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() != [(1,)]:
            raise ValueError("Unsupported influence schema version")
""")])
edit("app/database.py", [(
    """        if not billing_installed(conn):
            raise RuntimeError("Run the migration publisher to install the billing module")
""",
    """        if not billing_installed(conn):
            raise RuntimeError("Run the migration publisher to install the billing module")
        # The influence module keeps its own version table; a partial install must not start.
        from migrations.influence_contract import influence_installed
        if not influence_installed(conn):
            raise RuntimeError("Run the migration publisher to install the influence module")
""")])
edit("app/main.py", [
    ("""from .billing import router as billing_router
""", """from .billing import router as billing_router
from .influence import router as influence_router
"""),
    ("""app.include_router(billing_router)
""", """app.include_router(billing_router)
app.include_router(influence_router)
"""),
])
# The pinned table is kept in the order of the route paths: the new route goes right after the last entry that sorts before it.
path = repo / "tests" / "test_body_identifier_inventory.py"
raw = path.read_bytes()
crlf = b"\r\n" in raw
body = raw.decode("utf-8").replace(CRLF, "\n")
head = body[:body.index("\n}\n", body.index("PINNED = {")) + 1]
import re

names = re.findall(r'^    "(POST|PUT|PATCH|DELETE) ([^"]+)": [({]', head, re.M)
keys = [f"{method} {route}" for method, route in names]
assert len(keys) == 42, len(keys)
NEW = "POST /api/tenants/{tenant_id}/influence/briefs"
after = sorted(keys + [NEW])
assert after[after.index(NEW) + 1] == "POST /api/tenants/{tenant_id}/invitations", after[after.index(NEW) + 1]
print("previous entry: " + after[after.index(NEW) - 1])
anchor = '    "POST /api/tenants/{tenant_id}/invitations": (\n'
assert head.count(anchor) == 1, head.count(anchor)
print("--- tests/test_body_identifier_inventory.py: anchor found once")
print(anchor.rstrip())
entry = ('    "POST /api/tenants/{tenant_id}/influence/briefs": (\n'
         '        "brand_id",\n'
         '        "client_id",\n'
         '    ),\n')
body = body.replace(anchor, entry + anchor)
print(f"    crlf={crlf} lines {len(raw.decode('utf-8').splitlines())} -> {len(body.splitlines())}")
if WRITE:
    path.write_bytes((body.replace("\n", CRLF) if crlf else body).encode("utf-8"))
print("WRITE" if WRITE else "DRY")

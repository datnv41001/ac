"""Run 118: second repair of the new lab-only tests, found by the lab rehearsal BEFORE the lock (log
tmp/r118-w0/logs/AD-59d-rehearsal-lab-1.log: 2 failed, 25 passed).
(1) The tax-rate route reads its database function through `Session.scalar`, which does not pass through `Session.execute`
    (sqlalchemy 2.0.58: it calls `_execute_internal`), so the hook on `Session.execute` never fired there (201 instead of 500).
    The hook now sits where the driver sends the statement: `psycopg.Cursor.execute`.
(2) After the failure the server closes the connection; the next request of the test went out on that closed connection
    (WinError 10053). The failing request now asks for no kept connection.
The file keeps its line endings. Usage: r118_patch_tests3.py <clone>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_invoicing.py"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8")
PAIRS = [
    ("from sqlalchemy.sql.elements import TextClause" + eol, ""),
    ('''    the database between the API's read and the API's write, or a failure of another kind."""''',
     '''    the database between the API's read and the API's write, or a failure of another kind. Hooked where the driver sends the
    statement: the tax-rate route reads its function through `Session.scalar`, which does not pass through `Session.execute`."""'''),
    ('''    original, done = Session.execute, []

    def execute(self, statement, *args, **kwargs):
        if not done and isinstance(statement, TextClause) and statement.text.lstrip().startswith(call):
            done.append(True)
            what()
        return original(self, statement, *args, **kwargs)

    monkeypatch.setattr(Session, "execute", execute)''',
     '''    original, done = psycopg.Cursor.execute, []

    def execute(self, query, *args, **kwargs):
        if not done and str(query).lstrip().startswith(call):
            done.append(True)
            what()
        return original(self, query, *args, **kwargs)

    monkeypatch.setattr(psycopg.Cursor, "execute", execute)'''),
    ("class ConnectionLost(Exception):", "class ConnectionLost(psycopg.OperationalError):"),
    ('''    before_the_write(monkeypatch, call, lose)
    failed = lab.post(url, headers=owner["headers"], json=body)
''',
     '''    before_the_write(monkeypatch, call, lose)
    # The failed request keeps no connection: the server closes it after the failure, and a later request sent on a closed
    # connection would fail for that reason alone.
    failed = lab.post(url, headers={**owner["headers"], "Connection": "close"}, json=body)
'''),
    ('        raise DBAPIError("the write the API is about to send", {}, ConnectionLost(), False)',
     '        raise ConnectionLost("the write the API is about to send")'),
]
for old, new in PAIRS:
    old = old.replace("\r\n", "\n").replace("\n", eol)  # this script may have CRLF line endings of its own
    new = new.replace("\r\n", "\n").replace("\n", eol)
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"test file patched ({len(PAIRS)} replacements, eol {'CRLF' if eol != chr(10) else 'LF'}): hook at the driver, no kept connection")

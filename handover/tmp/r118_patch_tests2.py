"""Run 118: the hook of the new lab-only tests must recognise the API's own text statements only (a Select has no `.text`; the
first form read `getattr(statement, "text", "")`, the second names the class). The file keeps its line endings.
Usage: r118_patch_tests2.py <clone>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_invoicing.py"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8")
for old, new in (
    ("from sqlalchemy.orm import Session" + eol, "from sqlalchemy.orm import Session" + eol + "from sqlalchemy.sql.elements import TextClause" + eol),
    ('if not done and getattr(statement, "text", "").lstrip().startswith(call):', 'if not done and isinstance(statement, TextClause) and statement.text.lstrip().startswith(call):'),
):
    assert text.count(old) == 1, (text.count(old), old[:50])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"test file patched (eol {'CRLF' if eol != chr(10) else 'LF'}): the hook recognises TextClause statements only")

import sys
from pathlib import Path
path = Path(sys.argv[1]) / "tests" / "test_billing_invoicing.py"
text = path.read_bytes().decode("utf-8")
for old, new in (
    ("from sqlalchemy import select, text\n", "from sqlalchemy import select, text\nfrom sqlalchemy.sql.elements import TextClause\n"),
    ('if not done and getattr(statement, "text", "").lstrip().startswith(call):', 'if not done and isinstance(statement, TextClause) and statement.text.lstrip().startswith(call):'),
):
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("test file patched: the hook recognises the API's own text statements only")

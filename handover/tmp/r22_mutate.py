"""Temporary mutation for the power check of tests/test_body_identifier_scope.py.
Usage: r22_mutate.py <repo> main   (drop the body identifier check of the brand and campaign routes)
       r22_mutate.py <repo> schema (add a tenant_id field to one request body model)"""
import re, sys
from pathlib import Path

root, mode = Path(sys.argv[1]), sys.argv[2]
path = root / "app" / ("main.py" if mode == "main" else "schemas.py")
text = open(path, encoding="utf-8", newline="").read()
if mode == "main":
    for kind, following in (("Client", "Brand"), ("Brand", "Campaign")):
        pattern = rf"    target\(db, {kind}, tenant_id, body\.\w+\)\r?\n(?=    item = {following}\()"
        assert len(re.findall(pattern, text)) == 1, kind
        text = re.sub(pattern, "", text)
else:
    eol = "\r\n" if "\r\n" in text else "\n"
    old = "class BrandIn(BaseModel):" + eol + "    client_id: str" + eol
    assert text.count(old) == 1
    text = text.replace(old, old + "    tenant_id: str | None = None" + eol)
open(path, "w", encoding="utf-8", newline="").write(text)
print("mutation added:", mode)

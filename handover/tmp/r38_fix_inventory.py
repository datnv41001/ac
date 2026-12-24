import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ('''        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from walk(route.app.routes, route.path)
        elif isinstance(route, APIRoute):''',
     '''        if hasattr(route, "routes") and not isinstance(route, APIRoute):
            # Mounted sub-applications and the groups of included routers of FastAPI 0.165.
            yield from walk(route.routes, getattr(route, "path", None) or getattr(route, "prefix", None) or "")
        elif isinstance(route, APIRoute):'''),
    ('''        annotation = getattr(parameter, "annotation", None) or getattr(parameter, "type_", None)''',
     '''        info = getattr(parameter, "field_info", None)
        annotation = (getattr(parameter, "annotation", None) or getattr(info, "annotation", None)
                      or getattr(parameter, "type_", None) or getattr(info, "type_", None))'''),
    ('''old = {(row["app"], row["method"], row["path"]): row for row in json.loads(first.read_text(encoding="utf-8"))}''',
     '''old = {(row["app"], row["method"], row["path"]): row for row in json.loads(first.read_text(encoding="utf-8"))
       if row["method"] in ("post", "put", "patch")}'''),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:50])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="")
print("inventory script fixed", len(pairs))

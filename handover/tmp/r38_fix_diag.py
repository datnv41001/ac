import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = '''guard.app.post("/api/diagnostic-in-memory-route")(lambda body: Diagnostic) if False else None
guard.app.add_api_route("/api/diagnostic-in-memory-route", lambda body: {"ok": body.tenant_id}, methods=["POST"])
'''
new = '''def endpoint(body: Diagnostic):
    return {"ok": body.tenant_id}


guard.app.add_api_route("/api/diagnostic-in-memory-route", endpoint, methods=["POST"])
'''
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8", newline="")
print("diag fixed")

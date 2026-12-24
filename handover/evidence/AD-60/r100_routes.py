"""Run 100, read-only: the facts of the 29 routes of app/influence_execution.py for the screen-route-role table, read from the
syntax tree (decorator, handler, the role rule, the body model and its fields, the guards on the brief and the row).
Usage: r100_routes.py <repo> <out>"""
import ast
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
source = (repo / "app" / "influence_execution.py").read_text(encoding="utf-8")
tree = ast.parse(source)
models_tree = ast.parse((repo / "app" / "influence_execution_models.py").read_text(encoding="utf-8"))
models = {}
for node in ast.walk(models_tree):
    if isinstance(node, ast.ClassDef):
        fields = [(stmt.target.id, ast.unparse(stmt.annotation)) for stmt in node.body if isinstance(stmt, ast.AnnAssign)]
        models[node.name] = fields
classes = {}
for node in tree.body:
    if isinstance(node, ast.ClassDef):
        bases = [ast.unparse(b) for b in node.bases]
        fields = [(stmt.target.id, ast.unparse(stmt.annotation), ast.unparse(stmt.value) if stmt.value is not None else "") for stmt in node.body if isinstance(stmt, ast.AnnAssign)]
        classes[node.name] = (bases, fields)


def fields_of(name):
    bases, fields = classes[name]
    own = [f[0] for f in fields]
    for base in bases:
        if base in classes:
            own = [f[0] for f in classes[base][1]] + own
    return own


res = []
count = 0
for node in tree.body:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        continue
    routes = [d for d in node.decorator_list if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and isinstance(d.func.value, ast.Name) and d.func.value.id == "router"]
    if not routes:
        continue
    count += 1
    d = routes[0]
    method, path = d.func.attr.upper(), ast.literal_eval(d.args[0]).replace("/{brief_id}", "")
    body = next((a.annotation.id for a in node.args.args if a.arg == "body" and isinstance(a.annotation, ast.Name)), None)
    code = ast.unparse(node)
    rules = []
    for call in ast.walk(node):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "require_tenant" and len(call.args) >= 4:
            rules.append("require_tenant role>=" + ast.unparse(call.args[3]).strip("'\""))
    for sub in ast.walk(node):
        if isinstance(sub, ast.Compare):
            text = ast.unparse(sub)
            if "membership.role" in text or "brief.status" in text or "row.status" in text or "row.outcome" in text:
                rules.append(text)
    raises = sorted({ast.unparse(s.exc.args[0]) for s in ast.walk(node) if isinstance(s, ast.Raise) and isinstance(s.exc, ast.Call) and s.exc.args and isinstance(s.exc.args[0], ast.Constant)})
    doc = (ast.get_docstring(node) or "").split("\n")[0]
    res.append(f"{method:6} {path:42} {node.name:22} body={body}{'(' + ', '.join(fields_of(body)) + ')' if body else ''}")
    res.append(f"       rules: {' | '.join(rules) if rules else '(none found)'}")
    res.append(f"       raises: {', '.join(raises)}")
assert count == 29, count
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(count, "routes;", len(res), "lines")

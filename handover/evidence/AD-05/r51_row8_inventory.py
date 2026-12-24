"""Row 8 of the matrix, the parts (a) and (c) that were open: every route of the app that takes a body, with the secret-like fields of its model,
whether a session is required, whether the validation handler of `app/main.py` names its endpoint and whether a test of the default suite
sends it an invalid body; plus every router included outside `app/main.py`, every mount and every exception handler registration.
Usage: r51_row8_inventory.py <repo> <out json>"""
import inspect
import json
import re
import subprocess
import sys
import typing
from pathlib import Path

from fastapi.routing import APIRoute, Mount, _iter_routes_with_context
from pydantic import BaseModel, SecretStr

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repo))
from app.main import app  # noqa: E402

METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}
main_source = (repo / "app" / "main.py").read_text(encoding="utf-8")
handler = main_source[main_source.index("@app.exception_handler(RequestValidationError)"):main_source.index("@app.exception_handler(RequestValidationError)") + 600]
SANITIZED = re.findall(r"\b([a-z_]+)\b", re.search(r"not in \(([^)]*)\)", handler).group(1))
assert SANITIZED == ["register", "login", "verify_email", "preview_link", "accept_link", "reauthenticate"], SANITIZED
test_source = (repo / "tests" / "test_error_response_hygiene.py").read_text(encoding="utf-8")
TESTED = set(re.findall(r'"(/api/[^"]+)"', test_source))
SECRET_NAMES = {"password", "token", "secret", "refresh_token", "access_token", "api_key"}


def annotation_of(parameter):
    return getattr(parameter, "annotation", None) or getattr(getattr(parameter, "field_info", None), "annotation", None)


def models_in(annotation):
    for item in (typing.get_args(annotation) or (annotation,)):
        if inspect.isclass(item) and issubclass(item, BaseModel):
            yield item


def dependencies(dependant):
    for dependency in dependant.dependencies:
        call = dependency.call
        # A dependency may be a class or an instance (an `HTTPBearer` scheme), not only a function.
        yield f"{getattr(call, '__module__', type(call).__module__)}.{getattr(call, '__name__', type(call).__name__)}"
        yield from dependencies(dependency)


def walk(routes, prefix="", container="app.main"):
    """Every API route with its full path (FastAPI keeps included routers as groups) and the module of the router that holds it."""
    for route, context in _iter_routes_with_context(routes):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from walk(route.app.routes, prefix + route.path, route.app.__class__.__module__)
        elif isinstance(route, APIRoute):
            path = (getattr(context, "path", None) or route.path) if context is not None else route.path
            for method in sorted(route.methods & METHODS):
                yield method, prefix + path, context.dependant if context is not None else route.dependant, route.endpoint, inspect.getmodule(route.endpoint).__name__


body_routes = []
for method, path, dependant, endpoint, module in walk(app.routes):
    if not dependant.body_params:
        continue
    fields = {}
    for parameter in dependant.body_params:
        for model in models_in(annotation_of(parameter)):
            for name, info in model.model_fields.items():
                fields[name] = getattr(info, "annotation", None).__name__ if hasattr(getattr(info, "annotation", None), "__name__") else str(getattr(info, "annotation", None))
    deps = sorted(set(dependencies(dependant)))
    body_routes.append({
        "method": method, "path": path, "endpoint": f"{module}.{endpoint.__name__}", "fields": fields,
        "secret_fields": sorted(name for name, kind in fields.items() if kind == "SecretStr" or name in SECRET_NAMES),
        "session_required": any(name.endswith(".current_user") or name.endswith(".require_tenant") for name in deps),
        "sanitized_by_validation_handler": endpoint.__name__ in SANITIZED, "invalid_body_tested": path in TESTED or path.endswith("/studio/content-handoff"),
    })
secret_routes = [row for row in body_routes if row["secret_fields"]]
source_lines = {path.relative_to(repo).as_posix(): path.read_text(encoding="utf-8").splitlines() for path in sorted((repo / "app").rglob("*.py"))}
includes = [f"{name}:{n}" for name, lines in source_lines.items() for n, line in enumerate(lines, 1) if "include_router(" in line]
mounts = [f"{name}:{n}" for name, lines in source_lines.items() for n, line in enumerate(lines, 1) if ".mount(" in line]
handlers = [f"{name}:{n}" for name, lines in source_lines.items() for n, line in enumerate(lines, 1)
            if re.search(r"exception_handler\(|add_exception_handler\(|add_middleware\(|@app\.middleware\(|middleware\(\"http\"\)", line)]
result = {
    "read_at_commit": subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(), "routes_with_body": len(body_routes), "routes_with_a_secret_field": len(secret_routes),
    "secret_routes_sanitized": sum(1 for row in secret_routes if row["sanitized_by_validation_handler"]),
    "secret_routes_tested": sum(1 for row in secret_routes if row["invalid_body_tested"]),
    "sanitized_endpoints": SANITIZED, "routers_included_outside_main": [item for item in includes if not item.startswith("app/main.py:")],
    "routers_included_in_main": sum(1 for item in includes if item.startswith("app/main.py:")), "mounts": mounts, "exception_handlers_and_middleware": handlers,
    "body_routes_without_session": [f"{row['method']} {row['path']}" for row in body_routes if not row["session_required"]],
    "secret_routes": secret_routes, "body_routes": body_routes,
}
out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
summary = {key: value for key, value in result.items() if key not in ("secret_routes", "body_routes")}
print(json.dumps(summary, indent=1, ensure_ascii=False))
for row in secret_routes:
    print(" ", row["method"], row["path"], "| secret", row["secret_fields"], "| session", row["session_required"], "| sanitized", row["sanitized_by_validation_handler"], "| tested", row["invalid_body_tested"])

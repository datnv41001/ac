"""What stands between the network and the application: limits on sensitive routes, the policy every answer carries, the trusted proxy.

`python -X utf8 -m app.edge_guard` prints every sensitive route with its limit. The list is computed from the code of the routes."""

import base64
from functools import lru_cache
import hashlib
import inspect
import ipaddress
import mimetypes
import re
import sys
import types
from typing import get_args

from fastapi import Depends, Request, routing
from pydantic import BaseModel, SecretStr
from sqlalchemy.orm import Session
from starlette.datastructures import Headers, MutableHeaders

from . import identity, identity_quota
from .database import get_db
from .models import User, new_id
from .security import check_password, current_user, hash_password, require_tenant
from .webhooks import ENDPOINT_HEADER, SIGNATURE_HEADER

# The page of a landing preview runs in a sandboxed frame that inherits this policy. These are the scripts app/production_landing.py
# has written so far; the first is only in the oldest stored packages. The test names a script that is missing here.
LANDING_SCRIPTS = ("6ftwJh57xvHHxBwxEVLy+33S+lFulFJQBurNQv2bDw8=", "5rIOeILLWoDSx53rLwQKz6294SrPSLchgX9ZVio8r0k=",
                   "VSPUqf5M6bK14Pd4y9lvrMTAHz3upj2RRMiG21CpxeU=")
# Inline <style> stays possible because the same previews bring their own; style attributes in markup do not.
FIXED = ("default-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; connect-src 'self'; ")
POLICY = (FIXED + "script-src 'self' " + " ".join(f"'sha256-{digest}'" for digest in LANDING_SCRIPTS)
          + "; style-src 'self' 'unsafe-inline'; style-src-attr 'none'; img-src 'self' data:; media-src data:; font-src 'self'; "
          "trusted-types default; require-trusted-types-for 'script'")
HEADERS = {
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin",
    "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": ", ".join(name + "=()" for name in ("camera", "microphone", "geolocation", "payment", "usb", "serial", "bluetooth", "display-capture"))}


# Limits for routes that had none. They reuse actions of migrations/021_quota_policy.json, so a running database needs no change.
def session_limit(request: Request, db: Session = Depends(get_db)):
    identity_quota.admit(db, request, "login", address="session:" + request.headers.get("x-amc-session", ""))


def delivery_limit(request: Request, db: Session = Depends(get_db)):
    """Counted per delivery and per origin, never per endpoint alone: a stranger must not be able to lock an endpoint."""
    identity_quota.admit(db, request, "login", address="webhook:" + ":".join(request.headers.get(name, "") for name in (ENDPOINT_HEADER, SIGNATURE_HEADER)))


def redeem_limit(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    identity_quota.admit(db, request, "verification_redeem", actor=user.id)


def work_limit(tenant_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Membership first, so nobody uses up the allowance of a foreign tenant. There is no recipient here: that window never fills.
    require_tenant(db, user, tenant_id, "editor")
    identity_quota.admit(db, request, "invitation", actor=user.id, tenant=tenant_id, address="work:" + new_id())


@lru_cache
def starts_work(endpoint):
    from . import workforce
    return workforce.queue in reached(endpoint, set())


def start_limit(tenant_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Stands on the routers that can start AI work and charges only the routes that do, the ones added later included."""
    if starts_work(request.scope["endpoint"]):
        work_limit(tenant_id, request, user, db)


def behind_tls(scope):
    if scope["scheme"] == "https":
        return True
    try:
        peer = ipaddress.ip_address(scope["client"][0])
    except (TypeError, ValueError):
        return False
    return (any(peer in network for network in identity_quota.TRUSTED_PROXIES)
            and Headers(scope=scope).getlist("x-forwarded-proto") == ["https"])


def reference_policy(html):
    """FastAPI's API reference loads its viewer from a public host: only the addresses and scripts of that very page."""
    links = " ".join(sorted(set(re.findall(r'(?:src|href)="(https://[^"?]+)', html))))
    inline = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()}'"
                      for script in re.findall(r"<script>(.*?)</script>", html, re.S))
    return (f"{FIXED}script-src {links} {inline}; style-src {links} 'unsafe-inline'; img-src {links} data:; "
            "font-src https://fonts.gstatic.com; worker-src blob:")


class Guard:
    def __init__(self, app, reference):
        self.app, self.reference = app, reference

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        held = None

        async def guarded(message):
            nonlocal held
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Content-Security-Policy"] = POLICY
                for name, value in HEADERS.items():
                    headers.setdefault(name, value)
                if behind_tls(scope):
                    headers["Strict-Transport-Security"] = "max-age=31536000"
                if scope["path"] in self.reference and message["status"] == 200:
                    held = message
                    return
            elif held:
                MutableHeaders(scope=held)["Content-Security-Policy"] = reference_policy(message.get("body", b"").decode())
                await send(held)
                held = None
            await send(message)

        await self.app(scope, receive, guarded)


def install(app):
    if any(network.prefixlen < 8 for network in identity_quota.TRUSTED_PROXIES):
        raise RuntimeError("AMC_IDENTITY_TRUSTED_PROXIES must name the proxy, not a large part of the internet")
    # With nosniff a browser runs a script only by its type, and the Windows registry can name another one.
    mimetypes.add_type("text/javascript", ".js")
    # Around the whole stack, because Starlette writes the answer to an unexpected error outside every middleware.
    build = app.build_middleware_stack
    app.build_middleware_stack = lambda: Guard(build(), {app.docs_url, app.redoc_url} - {None})


def reached(call, seen):
    """Every function of the product this one can call by name, followed through modules and local imports."""
    call = inspect.unwrap(call) if callable(call) else call
    if not isinstance(call, types.FunctionType) or call in seen or not (call.__module__ or "").startswith("app.") and seen:
        return seen
    seen.add(call)
    codes = [call.__code__]
    for code in codes:
        codes += [item for item in code.co_consts if isinstance(item, types.CodeType)]
        known = [call.__globals__.get(name) for name in code.co_names]
        known += [sys.modules.get(name if name.startswith("app.") else "app." + name) for name in code.co_names]
        for item in known + [getattr(place, name, None) for place in known if isinstance(place, types.ModuleType) and place.__name__.startswith("app.")
                             for name in code.co_names]:
            reached(item, seen)
    return seen


def holds_secret(name, annotation):
    if annotation is SecretStr or name in ("password", "token", "secret"):
        return True
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return any(holds_secret(key, field.annotation) for key, field in annotation.model_fields.items())
    return any(holds_secret("", item) for item in get_args(annotation))


def dependencies(dependant):
    for item in dependant.dependencies:
        yield item.call
        yield from dependencies(item)


def inventory(app):
    """Sensitive routes: what makes each one sensitive, and the quota actions its code charges."""
    rows = []
    # Contexts, not routes: a limit can stand on the line that includes a router. Older FastAPI copies the routes instead.
    for route in getattr(routing, "iter_route_contexts", list)(app.routes):
        dependant, code = getattr(route, "dependant", None), set()
        writes = (getattr(route, "methods", None) or set()) - {"GET", "HEAD", "OPTIONS"}
        if dependant is None:  # the page files, FastAPI's own reference pages, or a bare Starlette route
            if writes:
                rows.append({"route": f"{'/'.join(sorted(writes))} {route.path}", "reasons": ["public"], "limits": []})
            continue
        for call in (route.endpoint, *dependencies(dependant)):
            if call is not start_limit or starts_work(route.endpoint):
                code |= reached(call, set())
        reasons = [name for name, found in {
            "mail": identity.deliver in code,
            "password": code & {check_password, hash_password},
            "public": writes and current_user not in code,
            "secret": any(holds_secret(field.name, field.field_info.annotation) for field in dependant.body_params + dependant.query_params + dependant.path_params),
            "rendering": any((getattr(value, "__name__", "") or "").startswith("PIL") for call in code for value in call.__globals__.values()
                             if isinstance(value, types.ModuleType)),
            "AI work": starts_work(route.endpoint)}.items() if found]
        charged = {item for call in code if "admit" in call.__code__.co_names for item in call.__code__.co_consts if item in identity_quota.POLICY}
        if reasons:
            rows.append({"route": f"{'/'.join(sorted(route.methods))} {route.path}", "reasons": reasons, "limits": sorted(charged)})
    return sorted(rows, key=lambda row: row["route"])


if __name__ == "__main__":
    from .main import app as product
    from .edge_guard import inventory as listed
    for row in listed(product):
        # Only mail has a recipient: work_limit never fills that window.
        terms = [f"{name} " + ", ".join(f"{n}/{s}s per {scope}" for scope, (n, s) in identity_quota.POLICY.get(name, {}).items()
                                        if scope != "recipient" or "mail" in row["reasons"]) for name in row["limits"]]
        print(row["route"], "|", ", ".join(row["reasons"]), "|", "; ".join(terms) or "NO LIMIT")

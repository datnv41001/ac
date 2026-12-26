"""A request body has a limit that is checked before login, and a browser asks again for every screen file after a release.

Bodies are sent both with a Content-Length and in chunks: only the first can be refused before a byte is read."""
import json
import math
import os
import time
from collections import Counter

import psycopg
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.applications import Starlette
from starlette.testclient import TestClient

from agency_fixtures import account, create
from app import http_limits
from app.database import Base
from app.main import app
from app.webhooks import signature
from knowledge_fixtures import accepted
from test_marketing_catalog import paths
from test_webhooks import ENDPOINT, PATH, PROVIDER, SIGNATURE, STAMP, bind_of, deliver, event

JSON = {"content-type": "application/json"}
SENT = pytest.mark.parametrize("chunked", [False, True], ids=["content-length", "chunked"])


def rows(only=""):
    """The content of every table, so a changed row counts too; on PostgreSQL read by the migration owner, whom no row policy narrows."""
    tables, bind = [name for name in Base.metadata.tables if name.startswith(only)], bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            present = [name for name in tables if monitor.execute("SELECT to_regclass(%s)", (name,)).fetchone()[0]]
            return {name: sorted(text for text, in monitor.execute(f'SELECT whole_row::text FROM "{name}" AS whole_row')) for name in present}
    with Session(bind) as db:
        return {name: sorted(repr(tuple(row)) for row in db.execute(select(Base.metadata.tables[name]))) for name in tables}


def pieces(raw):
    for start in range(0, len(raw), 65536):
        yield raw[start:start + 65536]


def send(api, path, raw, chunked, headers=()):
    reply = api.post(path, content=pieces(raw) if chunked else raw, headers={**JSON, **dict(headers)})
    assert ("content-length" in reply.request.headers) is not chunked
    return reply


def padded(body, size):
    """Valid JSON of exactly `size` bytes."""
    raw = json.dumps(body).encode()
    return raw + b" " * (size - len(raw))


@SENT
def test_a_body_over_the_limit_is_refused_before_login_and_writes_nothing(api, chunked):
    owner = account(api, "BodyLimit")
    clients = f"/api/tenants/{owner['tenant']}/clients"
    register = {"email": "large@example.com", "password": "a long enough password", "organization_name": "Xưởng gốm", "mode": "agency"}
    before = rows()
    assert len(before["users"]) >= 1
    for path, body in ((clients, {"name": "Xưởng gốm Bát Tràng"}), ("/api/auth/register", register), ("/api/auth/login", owner)):
        reply = send(api, path, padded(body, http_limits.MAX_BODY + 1), chunked)
        assert reply.status_code == 413, (path, reply.status_code, reply.text[:200])
        assert "Traceback" not in reply.text and owner["email"] not in reply.text
    # Being signed in does not lift the limit.
    assert send(api, clients, padded({"name": "Xưởng gốm Bát Tràng"}, http_limits.MAX_BODY + 1), chunked, owner["headers"]).status_code == 413
    assert rows() == before
    # At the limit the request takes its normal way: no login is a 401, the owner creates the customer.
    exact = padded({"name": "Xưởng gốm Bát Tràng"}, http_limits.MAX_BODY)
    assert send(api, clients, exact, chunked).status_code == 401
    assert send(api, clients, exact, chunked, owner["headers"]).status_code == 201
    assert len(rows()["clients"]) == len(before["clients"]) + 1


def test_a_route_without_a_body_does_not_act_and_then_answer_413(api):
    """FastAPI reads no body for such a route, so on its own it runs the route and only then replaces the answer by a 413."""
    owner = account(api, "NoBody")
    path = f"/api/tenants/{owner['tenant']}{PATH}/endpoints"
    made = create(api, path, owner, {"provider": PROVIDER})
    before = rows()
    large = b" " * (http_limits.MAX_BODY + 1)
    assert send(api, f"{path}/{made['id']}/revoke", large, False, owner["headers"]).status_code == 413
    assert api.get(path, headers=owner["headers"]).json()[0]["revoked_at"] is None and rows() == before
    assert api.post(f"{path}/{made['id']}/revoke", headers=owner["headers"]).status_code == 200


@pytest.mark.parametrize("escaped", [False, True], ids=["utf-8", "escaped"])
def test_the_largest_page_check_still_gets_its_normal_answer(api, escaped):
    owner = account(api, "LargePage")
    root, _ = paths(api, owner)
    line = "<p>Gạch ốp lát giá rẻ tại Hà Nội, đặt hàng ở đường Nguyễn Huệ</p>"
    whole, tail = divmod(600_000, len(line))
    # The longest escaped page consists of letters that all need an escape; markup is shorter.
    html = "ệ" * 600_000 if escaped else line * whole + "ệ" * tail
    raw = json.dumps({"html": html}, ensure_ascii=escaped).encode()
    assert len(html) == 600_000 and (len(raw) == 3_600_012 if escaped else 600_000 < len(raw)) and len(raw) <= http_limits.MAX_BODY
    small = accepted(api.post(root + "/page-check", headers=owner["headers"], json={"html": line}))
    reply = accepted(send(api, root + "/page-check", raw, False, owner["headers"]))
    assert (reply["verdict"], reply["products"]) == (small["verdict"], small["products"])
    # One character more is the rule of the input model, not the size limit.
    more = json.dumps({"html": html + "ệ"}, ensure_ascii=escaped).encode()
    assert send(api, root + "/page-check", more, False, owner["headers"]).status_code == 422


def largest(node, schemas, seen=()):
    """Bytes of the largest compact JSON a schema accepts, six per character (\\uXXXX); infinite when the model names no bound."""
    if "$ref" in node:
        name = node["$ref"].rsplit("/", 1)[1]
        return math.inf if name in seen else largest(schemas[name], schemas, (*seen, name))
    if options := node.get("anyOf") or node.get("oneOf"):
        return max(largest(option, schemas, seen) for option in options)
    if "const" in node or "enum" in node:
        return max(len(json.dumps(value)) for value in node.get("enum", [node.get("const")]))
    kind = node.get("type")
    if node.get("contentEncoding") == "base64" and "maxLength" in node:
        return node["maxLength"] * 2 + 2  # none of its letters needs \\uXXXX; some clients write / as \\/
    if kind == "string":
        return node["maxLength"] * 6 + 2 if "maxLength" in node else 80 if "pattern" in node or "format" in node else math.inf
    if kind == "array":
        return node["maxItems"] * (largest(node["items"], schemas, seen) + 1) + 2 if "maxItems" in node and "items" in node else math.inf
    if kind == "object":
        if node.get("additionalProperties") or "properties" not in node:
            return math.inf
        return 2 + sum(len(name) + 4 + largest(value, schemas, seen) for name, value in node["properties"].items())
    return 25 if kind else math.inf


def test_every_input_model_with_a_bound_fits_into_the_limit():
    document = app.openapi()
    sizes = {(method, path): largest(route["requestBody"]["content"]["application/json"]["schema"], document["components"]["schemas"])
             for path, routes in document["paths"].items() for method, route in routes.items()
             if "application/json" in route.get("requestBody", {}).get("content", {})}
    bounded = {route: size for route, size in sizes.items() if size < math.inf}
    assert len(bounded) > 100
    assert max(bounded.values()) >= 3_600_000 and {route: size for route, size in bounded.items() if size > http_limits.MAX_BODY} == {}


@SENT
def test_a_webhook_over_its_own_limit_is_refused_before_the_signature_and_records_nothing(api, chunked, monkeypatch):
    owner = account(api, "HookLimit")
    base = f"/api/tenants/{owner['tenant']}"
    made = create(api, base + PATH + "/endpoints", owner, {"provider": PROVIDER})
    checked = []
    monkeypatch.setattr("app.webhooks.signature", lambda *given: checked.append(len(given[2])) or signature(*given))

    def signed(size):
        raw, now = padded(event("spend"), size), str(int(time.time()))
        return send(api, "/api/webhooks/" + PROVIDER, raw, chunked, {ENDPOINT: made["id"], STAMP: now, SIGNATURE: signature(made["secret"], now, raw)})

    before = rows("webhook"), rows("audit_events")
    assert len(before[0]) == 3
    # Correctly signed, so only the size can be the reason.
    assert signed(http_limits.MAX_WEBHOOK + 1).status_code == 413
    assert checked == [] and (rows("webhook"), rows("audit_events")) == before
    assert signed(http_limits.MAX_WEBHOOK).status_code == 201 and checked == [http_limits.MAX_WEBHOOK]
    usual = deliver(api, event("invoice"), endpoint=made["id"], secret=made["secret"])
    assert usual.status_code == 201 and usual.json()["effect"]["subject"] == "INV-2026-0042"
    kinds = Counter(item["kind"] for item in api.get(base + PATH + "/events", headers=owner["headers"]).json())
    assert kinds == {"spend": 1, "invoice": 1}


@pytest.mark.parametrize("path", ["/", "/static/app.js", "/static/style.css"])
def test_a_screen_file_is_asked_for_again_and_costs_a_304_when_unchanged(api, path):
    first = api.get(path)
    assert first.status_code == 200 and first.headers["cache-control"] == "no-cache" and first.content
    again = api.get(path, headers={"If-None-Match": first.headers["etag"]})
    assert (again.status_code, again.content, again.headers["cache-control"], again.headers["etag"]) == (304, b"", "no-cache", first.headers["etag"])
    old = api.get(path, headers={"If-None-Match": '"the-release-before"'})
    assert old.status_code == 200 and old.content == first.content


def test_a_release_replaces_the_file_a_browser_kept(tmp_path):
    script = tmp_path / "desk.js"
    script.write_bytes(b"old()")
    site = Starlette()
    site.mount("/static", http_limits.FreshFiles(directory=tmp_path))
    browser = TestClient(site)
    kept = browser.get("/static/desk.js").headers["etag"]
    script.write_bytes(b"newer()")
    fresh = browser.get("/static/desk.js", headers={"If-None-Match": kept})
    assert (fresh.status_code, fresh.content) == (200, b"newer()")


def test_the_answers_of_the_api_keep_their_own_cache_rule(api):
    owner = account(api, "ApiCache")
    login = api.post("/api/auth/login", json={"email": owner["email"], "password": owner["password"]})
    assert login.status_code == 200 and login.headers["cache-control"] == "no-store"
    assert "no-cache" not in api.get("/api/me", headers=owner["headers"]).headers.get("cache-control", "")
    assert "cache-control" not in api.get("/static/not-there.js").headers

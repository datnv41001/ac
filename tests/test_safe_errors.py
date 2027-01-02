"""AD-15: a refused request names the field and the rule and never carries back what was sent; the API pages are off; a 500 arrives."""

import ast
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import socket
import sys
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator
import pytest

from agency_fixtures import account
from app import api_reference, redaction, safe_errors
from app.main import app
from app.security import current_user
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_input_rules import filled, operations, workplace
from test_redaction import server
from test_task_stop import desk  # noqa: F401  (a fixture)
from test_tool_broker import META, WRITER, Agent, desk_of

ROOT = Path(__file__).resolve().parents[1]
MAIL, PHONE, SECRET = "nguyen.an@khach.example", "0901 234 567", "Tr0ng-Dong-9f3kQz7LmX2vB8"
SENT = f"{MAIL} {PHONE} {SECRET}"


def carried(response):
    return [part for part in (*SENT.split(" "), "khach.example", "Dong") if part in response.text]


def shaped(schema, defs, leaf, depth=0):
    """A body of the declared shape with the same leaf everywhere, so a refusal comes from the deepest rule too."""
    if "$ref" in schema:
        schema = defs[schema["$ref"].rsplit("/", 1)[1]]
    for choice in schema.get("anyOf", schema.get("oneOf", ())):
        return shaped(choice, defs, leaf, depth)
    if schema.get("type") == "array" and depth < 6:
        return [shaped(schema.get("items", {}), defs, leaf, depth + 1)]
    if (schema.get("type") == "object" or "properties" in schema) and depth < 6:
        return {name: shaped(item, defs, leaf, depth + 1) for name, item in schema.get("properties", {}).items()} | {SENT: leaf}
    return leaf


def test_no_route_sends_back_what_a_refused_request_carried(api):
    owner, ids = workplace(api, "Orchard")
    defs, refused = app.openapi()["components"]["schemas"], 0
    for method, path, operation in operations():
        address, sent = filled(path, **ids), []
        query = {p["name"]: SENT for p in operation.get("parameters", ()) if p["in"] == "query"}
        if query:
            sent.append({"params": query})
        schema = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
        if schema:
            whole = shaped(schema, defs, SENT)
            names = whole if isinstance(whole, dict) else {}
            sent += [{"json": body} for body in (whole, SENT, [SENT], dict.fromkeys(names, SENT), dict.fromkeys(names, {SENT: SENT}), dict.fromkeys(names, [SENT]))]
        for body in sent:
            response = api.request(method, address, headers=owner["headers"], **body)
            if response.status_code < 400:
                continue
            assert not carried(response), (method, path, response.text[:600])
            if response.status_code == 422 and isinstance(detail := response.json()["detail"], list):
                refused += 1
                assert detail and all(error["loc"] and error["msg"] and error["type"] and set(error) == {"type", "loc", "msg"} for error in detail), detail
    assert refused > 600, refused


def test_the_refusal_still_names_the_field_and_the_rule(api):
    owner = account(api, "Bakery")
    path = f"/api/tenants/{owner['tenant']}/clients"
    [error] = api.post(path, headers=owner["headers"], json={"name": "Bếp Lửa", "sector": SENT * 4}).json()["detail"]
    assert error == {"type": "string_too_long", "loc": ["body", "sector"], "msg": "String should have at most 160 characters"}
    [error] = api.post(path, headers=owner["headers"], json={}).json()["detail"]
    assert error == {"type": "missing", "loc": ["body", "name"], "msg": "Field required"}


class Card(BaseModel):
    kind: Literal["card"]


class Cash(BaseModel):
    kind: Literal["cash"]


class Order(BaseModel, extra="forbid"):
    reference: UUID | None = None
    payment: Annotated[Card | Cash, Field(discriminator="kind")] | None = None
    contact: str | None = None

    @field_validator("contact")
    @classmethod
    def known(cls, value):
        raise ValueError("No customer is called " + value)


@pytest.fixture
def small():
    """A small application with the same handlers: what a route or a validator of tomorrow may do wrong."""
    small = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    safe_errors.install(small)
    small.add_exception_handler(RequestValidationError, lambda request, exc: safe_errors.refusal(exc))  # as app/main.py does

    @small.post("/orders")
    def order(body: Order):
        return body

    @small.post("/quoted")
    def quoted(body: dict):
        try:
            Order.model_validate(body)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @small.post("/told")
    def told(body: dict):
        raise HTTPException(409, f"Nobody answers at {body['at']}", {"X-Kept": "yes"})

    with TestClient(small) as client:
        yield client


@pytest.mark.parametrize("body, field, words", [
    ({"reference": "zq" + "0" * 30}, "reference", "UUID"), ({"payment": {"kind": SENT}}, "payment", "'card', 'cash'"),
    ({"contact": SENT}, "contact", "No customer is called"), ({"contact": "Hoa Mai"}, "contact", "No customer is called"),
    ({SENT: 1}, "?", "not permitted"), ({"nmae": 1}, "nmae", "not permitted")])
def test_a_rule_whose_words_quote_the_value_is_told_without_it(small, body, field, words):
    [error] = small.post("/orders", json=body).json()["detail"]
    assert error["loc"][:2] == ["body", field] and words in error["msg"]
    assert not any(part in json.dumps(error) for part in (*SENT.split(" "), "Hoa", "Mai", "zq", "`z`")), error


def test_the_text_of_an_exception_never_carries_the_request(small):
    for body in ({"payment": {"kind": SENT}}, {"reference": SENT}, {"contact": SENT}, {SENT: SENT}):
        answer = small.post("/quoted", json=body)
        assert answer.status_code == 409 and not carried(answer) and "input_value" not in answer.text, answer.text
        assert next(iter(body)) in answer.json()["detail"] or SENT in body
    for value in (MAIL, PHONE, "Bearer " + SECRET):
        answer = small.post("/told", json={"at": value})
        assert answer.json()["detail"].startswith("Nobody answers at ") and not carried(answer), answer.text
        assert answer.headers["x-kept"] == "yes"


def test_a_refused_brand_record_names_its_field(api):
    """The data of a record is checked inside the route, by its kind. The screen reads the field out of `loc`."""
    owner, ids = workplace(api, "Florist")
    path = filled("/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/revisions", **ids)
    record = {"subject": "price-list", "kind": "source", "expected_revision": 0, "visibility": "internal", "key": uuid4().hex}
    answer = api.post(path, headers=owner["headers"], json=record | {"data": {"publisher": "Florist", "document": "List", "entries": [], "valid_until": SENT, SENT: 1}})
    assert answer.status_code == 422 and not carried(answer), answer.text
    assert {tuple(error["loc"]) for error in answer.json()["detail"]} == {("body", "data", "valid_until"), ("body", "data", "?")}


def test_a_password_in_the_email_field_is_not_described(api):
    """The rule for an address counts the letters it does not allow; of a password that is a part."""
    owner = account(api, "Tailor")
    for typed in ("Mk!Lan#77(hoa)@", "Lan (chị) <0901234567>@khach.example"):
        answer = api.post(f"/api/tenants/{owner['tenant']}/members", headers=owner["headers"], json={"email": typed, "role": "viewer"})
        assert answer.json() == {"detail": [{"type": "value_error", "loc": ["body", "email"], "msg": "Value is not a valid email address"}]}


def test_a_plan_that_names_a_person_where_a_task_belongs(desk):  # noqa: F811
    """The refusal comes from the route, after the shape was accepted, and quotes the names it does not know."""
    person = "Trần Thị Lan 0901"
    for wrong in ({"owners": {person: "landing"}}, {"stops": {person: {"last_day": 9}}}):
        told = desk.propose(409, **wrong)["detail"]
        assert "?" in told and not any(part in told for part in person.split()), told
    assert "newsletter" in desk.propose(409, stops={"newsletter": {"last_day": 9}})["detail"]  # a mistyped task is still named


def test_the_tool_endpoint_of_a_model_does_not_repeat_what_it_was_sent(api, agency):
    """It answers in the words of JSON-RPC, so no handler of the application sees its refusals."""
    editor = reader(api, agency[0], "editor")
    broker, campaign, _ = desk_of(api, agency)
    agent = Agent(api, accepted(broker.open(editor, WRITER, broker.listed(editor, WRITER, ["campaign_brief"]))))
    version = "io.modelcontextprotocol/protocolVersion"
    for answer, words in (
            (agent.send("tools/call", {"name": SECRET, "arguments": {}}), "Unknown tool: ?"),
            (agent.send("tools/call", {"name": "campaign_brief", "arguments": {"campaign_id": campaign, SENT: SENT}}), "?: Extra inputs"),
            (agent.send("tools/call", {"name": "campaign_brief", "arguments": {"campaign_id": SENT * 9}}), "campaign_id: String should"),
            (agent.send("tools/list", {"_meta": META | {version: SECRET}}, headers={"MCP-Protocol-Version": SECRET}), '"requested":"?"')):
        assert words in answer.text and not carried(answer), answer.text


def raised():
    for file in sorted((ROOT / "app").glob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                yield file.name, node


def test_the_words_of_the_product_are_not_taken_for_a_secret():
    told = [arg.value for _, node in raised() if node.func.id in ("HTTPException", "conflict", "invalid", "ValueError") for arg in node.args
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str)]
    assert len(told) > 900
    assert [text for text in told if redaction.mask(text) != text] == []


def test_the_api_pages_do_not_exist_unless_the_operator_turns_them_on(client):
    for path in ("/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"):
        assert client.get(path).status_code == 404, path


def test_the_api_page_of_the_operator_loads_nothing_and_shows_every_route():
    code = """
import json
from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)
page, schema = client.get("/docs"), client.get("/openapi.json")
print(json.dumps({"status": [page.status_code, schema.status_code, client.get("/redoc").status_code], "policy": page.headers["content-security-policy"],
                  "html": page.text, "paths": sorted(schema.json()["paths"])}))"""
    done = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=ROOT, capture_output=True, encoding="utf-8", timeout=120,
                          env=os.environ | {"AMC_API_REFERENCE": "on", "DATABASE_URL": "sqlite://"})
    assert done.returncode == 0, done.stderr[-2000:]
    seen = json.loads(done.stdout)
    assert seen["status"] == [200, 200, 404]
    assert "https:" not in seen["policy"] and "script-src 'none'" in seen["policy"]
    assert not re.search(r"<(?:script|link|img|iframe)|\b(?:src|href)=[\"'](?!/openapi\.json|#)|@import|url\(", seen["html"])
    assert len(seen["paths"]) > 250 and all(path in seen["html"] for path in seen["paths"])


def test_the_api_page_writes_names_as_text(monkeypatch):
    monkeypatch.setenv("AMC_API_REFERENCE", "on")
    odd = FastAPI(title="<img src=x>", docs_url=None, redoc_url=None, openapi_url=None)

    @odd.get("/shops", summary="<script>alert(1)</script>")
    def shops(q: str = "<b>"):
        return q

    api_reference.install(odd)
    with TestClient(odd) as client:
        html = client.get("/docs").text
    assert "&lt;script&gt;alert(1)" in html and "<script" not in html and "<img" not in html and "<b>" not in html


@pytest.mark.parametrize("route", ["/api/auth/logout", "/api/tenants/none/clients"])
@pytest.mark.parametrize("letters", [20, 2_000_000])
def test_a_failing_request_with_a_body_always_gets_its_answer(client, route, letters):
    """Thirty requests on one kept connection. uvicorn closes it after a failure: unannounced, the next request was lost, and with a
    part of the body unread Windows threw the answer away. The first route takes no body, so nobody reads it."""
    def broken():
        raise RuntimeError("synthetic failure " + SECRET)

    app.dependency_overrides[current_user] = broken
    body = json.dumps({"name": "x" * letters})
    with server() as running:
        kept, seen = http.client.HTTPConnection("127.0.0.1", running.api.base_url.port, timeout=20), []
        for _ in range(30):
            try:
                kept.request("POST", route, body, {"Content-Type": "application/json"})
                answer = kept.getresponse()
                seen.append((answer.status, bool(answer.getheader(redaction.HEADER)), SECRET in answer.read().decode()))
            except OSError as lost:
                seen.append(type(lost).__name__)
                kept.close()
        kept.close()
    assert seen == [(500, True, False)] * 30


def test_a_sender_that_stops_halfway_still_gets_the_answer(client, monkeypatch):
    def broken():
        raise RuntimeError("synthetic failure")

    app.dependency_overrides[current_user] = broken
    monkeypatch.setattr(safe_errors, "WAIT", 0.2)
    with server() as running, socket.create_connection(("127.0.0.1", running.api.base_url.port), timeout=4) as line:
        line.sendall(b"POST /api/auth/logout HTTP/1.1\r\nHost: localhost\r\nContent-Length: 1000\r\n\r\nhalf")
        answer = line.recv(65536)
    assert answer.startswith(b"HTTP/1.1 500") and b"connection: close" in answer.lower()


DAILY = {"phone", "email", "name", "need", "due", "deadline", "response_due_at", "unit", "quantity", "budget_vnd", "budget", "recipient_id", "assignee_id",
         "owner_id", "client_id", "brand_id", "campaign_id", "amount_vnd", "price_amount", "currency", "note", "reason"}


def test_the_screen_names_the_fields_of_daily_forms_in_vietnamese():
    """The refusal no longer holds the value, so the name of the field is all a person has to correct a wrong telephone number."""
    script = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    table = re.search(r"const labels = \{(.*?)\};", script, re.S)[1]
    labels = dict(re.findall(r"(\w+):'([^']+)'", table))
    fields = {name for schema in app.openapi()["components"]["schemas"].values() for name in schema.get("properties", ())}
    assert DAILY <= set(labels) & fields, DAILY - (set(labels) & fields)
    assert not [label for label in labels.values() if "_" in label or label == label.lower()]

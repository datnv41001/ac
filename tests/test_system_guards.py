"""Two system rows of the acceptance matrix: a model reply that is not usable JSON is refused and HTML in it stays text; an audit
event has a time and nobody changes or deletes it.

The replies come from a loopback HTTP server that stands in for the model endpoint, so the real client code reads them. No model runs."""

import json
import os
import re
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import psycopg
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from identity_fixtures import invite_member
from app import dynamic_plan, registry_adapters
from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.pool_worker import run_job
from app.production_landing import produce
from app.system_guards import receive
from app.workforce_gateway import CORE, GatewayError, infer
from app.workforce_worker import process_one
from test_workforce import LOCAL, call_model, make_due, submit_and_start, workforce as workforce  # noqa: F401

STATIC = Path(__file__).resolve().parents[1] / "app/static"
MARKUP = '<script>alert("x")</script><img src=x onerror="alert(1)"></title><b>Sale</b>'
GOOD = '{"plan": "Sell the notebook to students", "source_ids": ["S1"]}'
BROKEN = {
    "empty": "",
    "prose": "Here is the plan you asked for.",
    "truncated": GOOD[:-12],
    "single quotes": GOOD.replace('"', "'"),
    "trailing comma": GOOD[:-1] + ",}",
    "text after the object": GOOD + " Done.",
    "code fence": "```json\n" + GOOD + "\n```",
    "html page": "<!doctype html><html><body>" + GOOD + "</body></html>",
    "not text": None,
}
UNSTORABLE = {  # Python reads these, the database or the digest of the draft cannot take them
    "half a surrogate pair": GOOD.replace("students", "\\ud83d"),
    "surrogate in a key": GOOD.replace("plan", "\\udc00"),
    "nul character": GOOD.replace("students", "\\u0000"),
    "nul after a backslash": GOOD.replace("students", "\\\\\\u0000"),
    "not a number": GOOD.replace('["S1"]', "NaN"),
    "infinity": GOOD.replace('["S1"]', "[1e999]"),
}


@contextmanager
def endpoint(answer):
    """A local model endpoint; `answer(request body)` gives the text of the reply."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": answer(body)}}],
                                "usage": {"prompt_tokens": 90, "completion_tokens": 36}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield replace(LOCAL, url=f"http://127.0.0.1:{server.server_port}/v1", timeout=60)
    finally:
        server.shutdown()
        server.server_close()


REQUEST = {"messages": [], "max_tokens": 640, "response_format": {"json_schema": {"name": "director"}}}


@pytest.mark.parametrize("name", [*BROKEN, *UNSTORABLE])
def test_an_unusable_reply_is_refused_and_its_usage_is_kept(name):
    with endpoint(lambda body: (BROKEN | UNSTORABLE)[name]) as config, pytest.raises(GatewayError) as refused:
        receive(config, REQUEST)
    assert str(refused.value) == "provider_or_format" and refused.value.usage == (None, 90, 36)


def test_runaway_nesting_is_refused_and_unusual_valid_text_is_not():
    with endpoint(lambda body: "[" * 200_000) as config, pytest.raises(GatewayError, match="provider_or_format"):
        receive(config, REQUEST)
    # A full surrogate pair, a newline, a backslash before "u0000" and a "<" are ordinary text.
    fine = {"plan": "Giá < 90.000 đ \U0001f4d3\n C:\\u0000", "source_ids": ["S1"]}
    with endpoint(lambda body: json.dumps(fine)) as config:
        assert receive(config, REQUEST) == (fine, 90, 36)


def asked(properties, name="c3_skills_strategy"):
    schema = {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
    return {"messages": [], "max_tokens": 640, "response_format": {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}}


STRATEGY = {  # as the skill author wrote them, with one nested object and one list of objects
    "positioning": {"type": "string"}, "rationale": {"type": "string"}, "channel_choice": {"type": "string"},
    "steps": {"type": "array", "items": {"type": "object", "properties": {"measure": {"type": "string"}, "act": {"type": "string"}, "aim": {"type": "string"}}}},
    "owner": {"type": "object", "properties": {"role": {"type": "string"}, "day": {"type": "string"}}},
    "source_ids": {"type": "array", "items": {"type": "string", "enum": ["S2", "S1"]}},
}
SETTLED = ["owner", "steps", "rationale", "source_ids", "positioning", "channel_choice"]  # name length, then name: as jsonb gave it until now


def turned(value):
    """The same JSON with every object written in the opposite order; lists keep theirs."""
    if isinstance(value, dict):
        return {key: turned(value[key]) for key in reversed(value)}
    return [turned(item) for item in value] if isinstance(value, list) else value


def test_the_order_of_the_fields_the_model_fills_is_decided_in_the_code_and_not_by_the_storage():
    """AD-51: two stored copies of one request differ only in the order of their keys, and the model is asked the same thing."""
    written, sent = asked(STRATEGY), []

    def answer(body):
        sent.append(body["response_format"]["json_schema"]["schema"]["properties"])
        return GOOD

    with endpoint(answer) as config:
        for body in (written, turned(written), json.loads(json.dumps(written, sort_keys=True))):
            before = json.dumps(body)
            receive(config, body)
            assert json.dumps(body) == before  # the stored envelope, its digest and its cost stay as they were
    assert [list(fields) for fields in sent] == [SETTLED] * 3
    assert [[list(fields["steps"]["items"]["properties"]), list(fields["owner"]["properties"])] for fields in sent] == [[["act", "aim", "measure"], ["day", "role"]]] * 3
    assert sent[0] == sent[1] == sent[2] == STRATEGY and sent[1]["source_ids"]["items"]["enum"] == ["S2", "S1"]


def released_requests():
    """The schema of every released role as its author wrote it, and the real request of the planner, whose tasks the frozen gateway orders itself."""
    run = SimpleNamespace(knowledge={"sources": {"brand": {"excerpt": "fact"}}, "required_outputs": ["content", "seo"]}, checkpoints=[], plan=[], journal=[])
    return [dynamic_plan.planner_body(run, "local"), *(asked({}, "released") | {"response_format": {"type": "json_schema", "json_schema": {
        "name": name, "schema": registry_adapters.output_schema(adapter)}}} for name, adapter in registry_adapters.runtimes().items())]


def test_the_settled_order_changes_no_request_that_the_pool_reads_from_postgresql():
    """What the gateway sent for a stored request until AD-51 and what it sends now are the same bytes, for every released role."""
    if not os.getenv("AMC_TEST_PG"):
        pytest.skip("needs PostgreSQL")
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
        stored = [conn.execute("select %s::jsonb", (json.dumps(body),)).fetchone()[0] for body in (asked(STRATEGY), *released_requests())]
    print("requests compared:", len(stored))
    assert len(stored) > 20
    sent = []
    with endpoint(lambda body: sent.append(json.dumps(body["response_format"])) or GOOD) as config:
        for body in stored:
            infer(config, json.loads(json.dumps(body)))
            receive(config, body)
    assert sent[::2] == sent[1::2]


def test_the_planner_still_writes_the_identity_of_a_task_before_its_parents():
    """The frozen gateway orders the tasks of a plan by `required`; the settled order must not undo that."""
    task = {"key": {"type": "string"}, "skill_type": {"type": "string"}, "parents": {"type": "array", "items": {"type": "string"}}, "assignment": {"type": "string"}}
    sent = []
    plan = asked({"nodes": {"type": "array", "items": {"type": "object", "properties": task, "required": list(task)}}}, "planner")
    with endpoint(lambda body: sent.append(body) or GOOD) as config:
        receive(config, turned(plan) | {"response_format": turned(plan["response_format"])})
    assert list(sent[0]["response_format"]["json_schema"]["schema"]["properties"]["nodes"]["items"]["properties"]) == list(task)


def test_the_pool_worker_reports_an_unusable_reply_instead_of_stopping():
    with endpoint(lambda body: UNSTORABLE["nul character"]) as config, pytest.raises(GatewayError, match="provider_or_format") as refused:
        run_job(config, REQUEST)
    assert refused.value.usage == (None, 90, 36)


def test_a_run_with_unusable_replies_fails_closed_through_the_worker_process(api, workforce):
    owner, _, _, base, root, scope, bind, _ = workforce
    known = {d["id"] for d in api.get(base + "/deliverables", headers=owner["headers"]).json()}
    rid = submit_and_start(api, workforce)

    def half_a_pair(body):
        """A complete reply of the right shape; only one escape in it is not a character."""
        return json.dumps(call_model(None, body)[0]).replace("notebook", "notebook \\ud83d")

    replies = iter([half_a_pair, lambda body: BROKEN["truncated"], lambda body: BROKEN["html page"]])
    with endpoint(lambda body: next(replies)(body)) as config:
        for left in (2, 1, 0):
            assert process_one(bind, scope, config)  # the default call: a separate process reads the reply
            if left:
                with Session(bind) as db:
                    make_due(db, scope, rid)
        assert not process_one(bind, scope, config)
    run = api.get(root + "/runs/" + rid, headers=owner["headers"]).json()
    assert run["state"] == "failed" and run["last_error"] == "provider_or_format"
    assert run["checkpoints"] == [] and run["deliverable_id"] is None
    assert [(j["outcome"], j["input_tokens"], j["output_tokens"]) for j in run["journal"]] == [("provider_or_format", 90, 36)] * 3
    assert {d["id"] for d in api.get(base + "/deliverables", headers=owner["headers"]).json()} == known


class Tags(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.found = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        self.found.append((tag, sorted(name for name, _ in attrs)))


def test_html_in_a_reply_stays_text_in_the_draft_and_on_the_landing_page(api, workforce):
    owner, _, _, base, root, scope, bind, _ = workforce
    rid = submit_and_start(api, workforce)

    def answer(body):
        out = call_model(None, body)[0]
        return json.dumps({k: f"{v} {MARKUP}" if isinstance(v, str) else v for k, v in out.items()})

    with endpoint(answer) as config:
        for _ in CORE:
            assert process_one(bind, scope, config, receive)
    run = api.get(root + "/runs/" + rid, headers=owner["headers"]).json()
    assert run["state"] == "awaiting_qa"
    response = api.get(base + "/deliverables/" + run["deliverable_id"], headers=owner["headers"])
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["status"] == "submitted" and MARKUP in response.json()["content"]["client_preview"]
    written = run["checkpoints"][-1]["output"]["sections"]["headline"]
    assert MARKUP in written

    def page(value, layout):
        copy = dict.fromkeys(("headline", "value_proposition", "benefit", "commercial_terms", "call_to_action"), value)
        plan = {"buyer_action": "rfq", "product_id": "p", "selling_unit": "box", "sku": value}
        files = produce({"copy": copy, "seo": {"page_title": value, "meta_description": value}}, plan, {"locale": "vi-VN", "brand": value}, layout=layout)[1]
        return Tags(files["landing.html"][1].decode()).found

    for layout in (None, "project", "specification", "quick"):
        assert page(written, layout) == page("Plain words", layout)


def test_the_screens_put_model_text_into_the_page_as_text():
    sink = re.compile(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|createContextualFragment|DOMParser")
    scripts = {p.name: p.read_text(encoding="utf-8") for p in STATIC.glob("*.js")}
    # app.js writes a draft's title through esc(); knowledge.js shows what people typed in, through html(). No other script builds HTML.
    assert {name for name, code in scripts.items() if sink.search(code)} == {"app.js", "knowledge.js"}
    assert "<strong>${esc(a.title)}</strong>" in scripts["app.js"]
    # A produced landing page is shown only in a sandboxed frame without the origin of the application.
    framed = {name for name, code in scripts.items() if "srcdoc" in code}
    assert framed == {"campaign-engine.js", "production-studios.js"}
    for name in framed:
        flags = re.findall(r"setAttribute\('sandbox','([^']*)'\)", scripts[name])
        assert len(flags) == scripts[name].count("'iframe'") and all("allow-same-origin" not in value for value in flags)


def database():
    if get_db not in app.dependency_overrides:
        return engine
    with closing(app.dependency_overrides[get_db]()) as sessions:
        return next(sessions).get_bind()


def attempts(bind, event):
    """Every way to change or remove one event with SQL and with the ORM."""
    key = {"id": event["id"]}
    yield lambda db: db.execute(text("UPDATE audit_events SET details='{}' WHERE id=:id"), key)
    yield lambda db: db.execute(text("UPDATE audit_events SET occurred_at='2020-01-01 00:00:00' WHERE id=:id"), key)
    yield lambda db: db.execute(text("UPDATE audit_events SET user_id='nobody'"))
    yield lambda db: db.execute(text("DELETE FROM audit_events WHERE id=:id"), key)
    yield lambda db: db.execute(text("DELETE FROM audit_events"))
    yield lambda db: (setattr(db.get(AuditEvent, event["id"]), "event", "nothing.happened"), db.flush())
    yield lambda db: (db.delete(db.get(AuditEvent, event["id"])), db.flush())
    columns = "(id,tenant_id,user_id,event,subject_id,details,occurred_at)"
    values = "SELECT id,tenant_id,user_id,'nothing.happened',subject_id,details,occurred_at FROM audit_events WHERE id=:id"
    if bind.dialect.name == "sqlite":
        yield lambda db: db.execute(text(f"INSERT OR REPLACE INTO audit_events {columns} {values}"), key)
        # A replaced row number removes the old event as well, under a new id.
        taken = f"SELECT rowid,'{'f' * 36}'," + values.removeprefix("SELECT id,")
        yield lambda db: db.execute(text(f"INSERT OR REPLACE INTO audit_events (rowid,{columns[1:]} {taken}"), key)
    else:
        yield lambda db: db.execute(text(f"INSERT INTO audit_events {columns} {values} ON CONFLICT (id) DO UPDATE SET event=excluded.event"), key)
        yield lambda db: db.execute(text("TRUNCATE audit_events"))


def test_an_audit_event_has_a_time_and_nobody_changes_or_deletes_it(api, agency):
    owner, base, ((reader, _), _) = agency
    editor = account(api, "AuditEditor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    listing = base + "/audit"
    before = datetime.now(timezone.utc)
    client = create(api, base + "/clients", owner, {"name": "Bakery on the corner"})
    after = datetime.now(timezone.utc)
    [event] = api.get(listing, headers=owner["headers"], params={"subject_id": client["id"]}).json()
    assert event["user_id"] == owner["id"] and event["event"]
    when = datetime.fromisoformat(event["occurred_at"])
    assert when.utcoffset() == timedelta(0) and before <= when <= after

    kept = api.get(listing, headers=owner["headers"]).json()
    times = [datetime.fromisoformat(e["occurred_at"]) for e in kept]
    assert len(times) > 1 and all(t.tzinfo for t in times) and times == sorted(times, reverse=True)
    bind = database()
    for change in attempts(bind, event):
        with Session(bind) as db:
            set_context(db, actor=owner["id"], tenant=owner["tenant"])
            with pytest.raises(DBAPIError):
                change(db)
                db.commit()
    for method in ("PUT", "PATCH", "DELETE", "POST"):
        for url in (listing, f"{listing}/{event['id']}"):
            assert api.request(method, url, headers=owner["headers"], json={"event": "nothing.happened"}).status_code in (404, 405)
    assert api.get(listing, headers=owner["headers"]).json() == kept
    admin = account(api, "AuditAdmin")
    invite_member(api, base, owner["headers"], admin["headers"], email=admin["email"], role="admin")
    kept = api.get(listing, headers=owner["headers"]).json()  # an invitation may be an event itself
    assert api.get(listing, headers=admin["headers"]).json() == kept
    assert api.get(listing, headers=owner["headers"], params={"offset": 1}).json() == kept[1:]
    assert api.get(listing, headers=owner["headers"], params={"offset": 2**63}).status_code == 422  # no database holds this number
    for stranger in (reader, editor, account(api, "OtherTenant")):
        assert api.get(listing, headers=stranger["headers"]).status_code == 404
    # The log still grows: the refusals above are not a closed table.
    create(api, base + "/clients", owner, {"name": "Dental clinic"})
    grown = api.get(listing, headers=owner["headers"]).json()
    assert grown[-len(kept):] == kept and len(grown) == len(kept) + 1


def test_every_route_of_the_audit_log_only_reads():
    routes = {path: set(methods) for path, methods in app.openapi()["paths"].items() if "audit" in path}
    assert routes == {"/api/tenants/{tenant_id}/audit": {"get"}}


def test_an_existing_sqlite_file_gets_the_protection_at_the_next_start(tmp_path):
    file = create_engine(f"sqlite:///{(tmp_path / 'old.db').as_posix()}")
    try:
        prepare_database(file)
        with file.begin() as conn:
            for name in conn.scalars(text("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'")).all():
                conn.execute(text(f"DROP TRIGGER {name}"))
            conn.execute(text("INSERT INTO tenants(id,name,mode,created_at) VALUES('t','Old','agency','2026-01-01')"))
            conn.execute(text("""INSERT INTO audit_events(id,tenant_id,user_id,event,subject_id,details,occurred_at)
                VALUES('e','t','u','tenant.created','t','{}','2026-01-01 00:00:00')"""))
        prepare_database(file)
        for statement in ("UPDATE audit_events SET event='x'", "DELETE FROM audit_events"):
            with pytest.raises(DBAPIError, match="append-only"), file.begin() as conn:
                conn.execute(text(statement))
        with file.connect() as conn:
            assert conn.execute(text("SELECT id,event FROM audit_events")).all() == [("e", "tenant.created")]
    finally:
        file.dispose()

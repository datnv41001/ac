"""When the pinned model does not answer or is not on this machine, a run waits or takes the approved template path, the receipt says
which and why, and nothing else is ever asked. A loopback HTTP server stands in for the model; no model runs."""

import json
import os
from contextlib import contextmanager
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from identity_fixtures import invite_member
from app import model_routing as routing
from app.system_guards import receive
from app.workforce_gateway import CORE, EXTRA, Gateway, GatewayError
from app.workforce_models import WorkforceRun
from app.workforce_worker import authorized_queue, claim
from test_registry import pool as pool  # noqa: F401
from test_workforce import DATA, LOCAL, call_model, make_due, submit_and_start, workforce as workforce  # noqa: F401

REQUEST = {"model": "amc-local", "messages": [], "max_tokens": 640, "response_format": {"json_schema": {"name": "director"}}}


class Fake:
    """An endpoint that lists `names` and answers completions with `status`; it keeps what it was asked."""

    def __init__(self, names=("amc-local",), status=200, location=None):
        self.names, self.status, self.location, self.asked, self.briefs = list(names), status, location, [], []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def answer(self, status, value):
                reply = json.dumps(value).encode()
                self.send_response(status)
                if fake.location:
                    self.send_header("Location", fake.location + self.path)
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

            def do_GET(self):
                fake.asked.append(("GET", self.path))
                self.answer(307 if fake.location else 200, {"data": [{"id": name} for name in fake.names]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fake.asked.append(("POST", self.path))
                if "response_format" not in body:  # the one-token trial of the circuit carries no customer text
                    return self.answer(fake.status, {"choices": []})
                fake.briefs.append(body["model"])
                content = json.dumps(call_model(None, body)[0]) if body["messages"] else "{}"
                self.answer(307 if fake.location else fake.status, {"choices": [{"finish_reason": "stop", "message": {"content": content}}],
                                                                   "usage": {"prompt_tokens": 90, "completion_tokens": 36}})

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        self.config = Gateway("local", "amc-local", self.url, 0, 0, 30)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@contextmanager
def fake(*args, **kwargs):
    server = Fake(*args, **kwargs)
    try:
        yield server
    finally:
        server.close()


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def policy(api, owner, scope, choice, seen=None):
    path = f"/api/tenants/{scope.tenant}/clients/{scope.client}/brands/{scope.brand}/model-routing"
    seen = seen or api.get(path, headers=owner["headers"]).json()
    return api.post(path, headers=owner["headers"], json={
        "key": uuid4().hex, "when_unavailable": choice, "expected_revision": seen["revision"], "expected_digest": seen["digest"]})


def report(api, w, rid):
    response = api.get(w[4] + "/runs/" + rid, headers=w[0]["headers"])
    assert response.status_code == 200, response.text
    return response.json()


def drive(bind, scope, config, circuit, turns=12):
    """What the worker process does, with the reply read in this process instead of a child."""
    return sum(bool(routing.turn(bind, scope, config, circuit, receive)) for _ in range(turns))


@pytest.mark.parametrize("url", [
    "http://10.0.0.5:8080/v1", "http://model:8080/v1", "http://host.docker.internal:18084/v1", "https://api.openai.com/v1", "http://0.0.0.0/v1",
    "http://127.0.0.1@10.0.0.5/v1", "http://127.0.0.1.example.com/v1", "http://localhost.example.com/v1", "http://[::ffff:10.0.0.5]/v1",
    "http://user:pw@127.0.0.1/v1", "http://127.0.0.1:99999/v1", "http://[broken/v1", "file://127.0.0.1/v1", "",
])
def test_the_transport_opens_no_connection_to_an_address_that_is_not_loopback(url, monkeypatch):
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: pytest.fail("a connection was prepared to " + url))
    with pytest.raises(GatewayError, match="address_not_loopback"):
        receive(replace(LOCAL, url=url), REQUEST)
    assert routing.Circuit().refuse(replace(LOCAL, url=url)) == "address_not_loopback"


def test_a_paid_provider_is_not_loopback_either(monkeypatch):
    monkeypatch.setattr(httpx, "Client", lambda *a, **k: pytest.fail("a connection was prepared"))
    with pytest.raises(GatewayError, match="address_not_loopback"):
        receive(Gateway("openai", "any", "http://127.0.0.1/v1", 1, 1, 30), REQUEST)


def test_a_container_is_used_only_under_the_name_the_operator_wrote_down(monkeypatch):
    inside = replace(LOCAL, url="http://model:8080/v1")
    assert routing.address_refusal(inside) == "address_not_loopback"
    monkeypatch.setenv("AMC_WORKFORCE_CONTAINER_HOST", "model")
    assert routing.address_refusal(inside) is None
    assert routing.address_refusal(replace(LOCAL, url="http://host.docker.internal/v1")) == "address_not_loopback"
    monkeypatch.setenv("AMC_WORKFORCE_CONTAINER_HOST", "10.0.0.5")  # not one of the two names of the gateway
    assert routing.address_refusal(replace(LOCAL, url="http://10.0.0.5/v1")) == "address_not_loopback"


def test_an_address_that_only_the_client_library_refuses_does_not_stop_the_worker():
    # A settings file with Windows line ends leaves this character behind the address.
    assert routing.Circuit().refuse(replace(LOCAL, url="http://127.0.0.1:18084/v1\r")) == "model_unreachable"


def test_neither_a_redirect_nor_a_proxy_moves_a_request_to_another_address(monkeypatch):
    with fake() as other, fake(location="http://127.0.0.1:1") as model:
        model.location = other.url.removesuffix("/v1")
        for name in ("HTTP_PROXY", "ALL_PROXY", "http_proxy"):
            monkeypatch.setenv(name, other.url)
        with pytest.raises(GatewayError, match="provider_or_format"):
            receive(model.config, REQUEST)
        assert routing.Circuit().refuse(model.config) == "model_unreachable"
        assert model.asked and other.asked == []


def test_an_outage_makes_the_run_wait_without_using_an_attempt_and_it_goes_on_when_the_model_is_back(api, workforce):
    owner, *_, scope, bind, _ = workforce
    rid, clock = submit_and_start(api, workforce), Clock()
    circuit = routing.Circuit(clock)
    model = Fake()
    model.close()  # nothing listens on this port any more
    assert drive(bind, scope, model.config, circuit) == 0
    run = report(api, workforce, rid)
    assert run["state"] == "queued" and run["checkpoints"] == [] and run["last_error"] is None
    [entry] = run["journal"]  # twelve turns, one receipt
    assert entry["outcome"] == "waiting" and entry["skill"] == "director"
    assert (entry["route"]["taken"], entry["route"]["why"]) == ("waits", "model_unreachable")
    assert run["model_route"]["waiting"] == "model_unreachable" and run["model_route"]["template_skills"] == []
    with fake() as back:
        assert drive(bind, scope, back.config, circuit) == 0 and back.asked == []  # still inside the pause
        clock.now += 600
        assert drive(bind, scope, back.config, circuit) == len(CORE)
        assert back.briefs == ["amc-local"] * len(CORE)
    run = report(api, workforce, rid)
    assert run["state"] == "awaiting_qa" and run["model_route"]["waiting"] is None
    assert [(j["route"]["taken"], j["route"]["why"]) for j in run["journal"][1:]] == [("model", "model_available")] * len(CORE)
    assert routing.LABEL not in json.dumps(run["checkpoints"], ensure_ascii=False)


@pytest.mark.parametrize("why", ["model_unreachable", "model_not_served", "address_not_loopback"])
def test_the_approved_template_path_finishes_the_draft_and_every_reader_sees_the_label(api, workforce, why):
    owner, alice, _, base, _, scope, bind, _ = workforce
    approved = policy(api, owner, scope, "deterministic")
    assert approved.status_code == 201, approved.text
    rid = submit_and_start(api, workforce, EXTRA)
    with fake(names=["another-model"]) as other:
        config = {"model_unreachable": replace(other.config, url="http://127.0.0.1:9/v1"), "model_not_served": other.config,
                  "address_not_loopback": replace(other.config, url="http://10.0.0.5/v1")}[why]
        assert drive(bind, scope, config, routing.Circuit(Clock())) == len(CORE + EXTRA)
        assert other.briefs == []  # a server with another model never receives the brief
    run = report(api, workforce, rid)
    assert run["state"] == "awaiting_qa" and run["model_route"]["template_skills"] == CORE + EXTRA
    drafts = [j for j in run["journal"] if j["outcome"] == "ok"]
    assert len(drafts) == len(CORE + EXTRA)
    for entry in drafts:
        assert (entry["provider"], entry["model"]) == ("deterministic", routing.PATH) and entry["estimated_microusd"] == 0
        assert entry["route"] == {"taken": "deterministic", "why": why, "path": routing.PATH,
                                  "policy": {"revision": 1, "digest": approved.json()["digest"]}}
    assert all(step["output"]["text"].startswith(routing.LABEL) for step in run["checkpoints"])
    draft = api.get(base + "/deliverables/" + run["deliverable_id"], headers=owner["headers"]).json()
    assert draft["status"] == "submitted" and draft["qa_approved_revision"] is None  # QA by a person stays
    preview = draft["content"]["client_preview"]
    assert preview.count(routing.LABEL) == len(CORE + EXTRA) - 1 and draft["content"]["model_route"]["template_skills"] == CORE + EXTRA
    assert DATA["offer"] in preview and DATA["sources"][0]["excerpt"] in preview
    assert run["model_route"]["template_why"] == [why]


def test_the_template_path_accepts_every_brief_the_intake_accepts(api, workforce, monkeypatch):
    owner, *_, scope, bind, _ = workforce
    monkeypatch.setitem(DATA, "objective", "a   b")  # five characters, three once it stands on one line
    monkeypatch.setitem(DATA, "audience", "x" * 1800)
    monkeypatch.setitem(DATA, "offer", "Á " + "ồ" * 1700)
    assert policy(api, owner, scope, "deterministic").status_code == 201
    rid = submit_and_start(api, workforce, EXTRA)
    assert drive(bind, scope, replace(LOCAL, url="http://127.0.0.1:9/v1"), routing.Circuit(Clock())) == len(CORE + EXTRA)
    run = report(api, workforce, rid)
    assert run["state"] == "awaiting_qa" and {j["outcome"] for j in run["journal"]} == {"routing_policy", "ok"}


def test_a_model_that_lists_itself_but_fails_is_paused_and_a_trial_without_the_brief_reopens_it(api, workforce):
    owner, *_, scope, bind, _ = workforce
    submit_and_start(api, workforce)
    clock = Clock()
    circuit = routing.Circuit(clock)
    with fake(status=500) as model:
        assert drive(bind, scope, model.config, circuit) == 1 and len(model.briefs) == 1
        for pause in (5, 10, 20, 40, 80, 160, 300, 300):
            before = len(model.asked)
            clock.now += pause - 1
            assert circuit.refuse(model.config) == "model_failing" and len(model.asked) == before  # silent during the pause
            clock.now += 1
            assert circuit.refuse(model.config) == "model_failing" and len(model.asked) == before + 2  # the list and one trial
        assert len(model.briefs) == 1
        model.status = 200
        clock.now += 300
        assert circuit.refuse(model.config) is None


def test_only_an_approver_of_the_brand_decides_and_only_on_what_was_read(api, workforce):
    owner, alice, bob, base, root, scope, _, _ = workforce
    path = f"{base}/clients/{scope.client}/brands/{scope.brand}/model-routing"
    start = api.get(path, headers=owner["headers"]).json()
    assert (start["when_unavailable"], start["revision"], start["approved_by"]) == ("wait", 0, None)
    body = {"key": "outage", "when_unavailable": "deterministic", "expected_revision": 0, "expected_digest": start["digest"]}
    editor, viewer = account(api, "RouteEditor"), account(api, "RouteViewer")
    for person, role in ((editor, "editor"), (viewer, "viewer")):
        invite_member(api, base, owner["headers"], person["headers"], email=person["email"], role=role)
        assert api.get(path, headers=person["headers"]).json() == start
        assert api.post(path, headers=person["headers"], json=body).status_code == 404
    stranger = account(api, "RouteStranger")
    for person in (alice, bob, stranger):
        assert api.get(path, headers=person["headers"]).status_code == 404
        assert api.post(path, headers=person["headers"], json=body).status_code == 404
    # The other client of the same tenant does not own this brand.
    other = create(api, base + "/clients", owner, {"name": "Dental clinic"})
    for method in ("GET", "POST"):
        wrong = path.replace(scope.client, other["id"])
        assert api.request(method, wrong, headers=owner["headers"], json=body if method == "POST" else None).status_code == 404
    assert api.post(path, headers=owner["headers"], json=body | {"expected_digest": "0" * 64}).status_code == 412
    assert api.post(path, headers=owner["headers"], json=body | {"when_unavailable": "other-model"}).status_code == 422
    saved = api.post(path, headers=owner["headers"], json=body)
    assert saved.status_code == 201 and api.post(path, headers=owner["headers"], json=body).json() == saved.json()
    assert api.get(path, headers=editor["headers"]).json() == saved.json()
    assert saved.json()["revision"] == 1 and saved.json()["approved_by"] == owner["id"]
    assert api.post(path, headers=owner["headers"], json=body | {"key": "again"}).status_code == 412
    # Another brand of the same client keeps waiting.
    second = create(api, base + "/brands", owner, {"client_id": scope.client, "name": "Second brand"})
    assert api.get(path.replace(scope.brand, second["id"]), headers=owner["headers"]).json()["when_unavailable"] == "wait"


def test_an_editor_gives_a_waiting_run_the_policy_that_was_approved_during_the_outage(api, workforce):
    owner, alice, _, base, root, scope, bind, _ = workforce
    rid, clock = submit_and_start(api, workforce), Clock()
    dead, circuit = replace(LOCAL, model="amc-local", url="http://127.0.0.1:9/v1"), routing.Circuit(clock)
    assert drive(bind, scope, dead, circuit, 2) == 0
    approved = policy(api, owner, scope, "deterministic").json()
    assert drive(bind, scope, dead, circuit, 2) == 0  # the terms of a queued run do not change behind its back
    editor = account(api, "RunEditor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    path, body = f"{root}/runs/{rid}/model-routing", {"expected_revision": 1, "expected_digest": approved["digest"]}
    assert api.post(path, headers=owner["headers"], json=body).status_code == 403  # the approver decides, an editor applies
    for person in (alice, account(api, "RunStranger")):
        assert api.post(path, headers=person["headers"], json=body).status_code == 404
    viewer = account(api, "RunViewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    assert api.post(path, headers=viewer["headers"], json=body).status_code == 404
    assert api.post(path, headers=editor["headers"], json=body | {"expected_revision": "1"}).status_code == 422
    assert api.post(path, headers=editor["headers"], json=body | {"expected_revision": 0}).status_code == 412
    first = api.post(path, headers=editor["headers"], json=body)
    assert first.status_code == 200, first.text
    assert api.post(path, headers=editor["headers"], json=body).json() == first.json()
    assert sum(j["outcome"] == "routing_policy" for j in report(api, workforce, rid)["journal"]) == 1
    assert drive(bind, scope, dead, circuit, 1) == 1
    withdrawn = policy(api, owner, scope, "wait").json()
    again = api.post(path, headers=editor["headers"], json={"expected_revision": 2, "expected_digest": withdrawn["digest"]})
    assert again.status_code == 200 and drive(bind, scope, dead, circuit) == 0
    run = report(api, workforce, rid)
    assert run["model_route"]["template_skills"] == ["director"] and run["model_route"]["waiting"] == "model_unreachable"


def test_a_lost_worker_and_a_returning_model_leave_an_exact_receipt_for_every_step(api, workforce):
    owner, *_, scope, bind, _ = workforce
    policy(api, owner, scope, "deterministic")
    rid, clock = submit_and_start(api, workforce), Clock()
    dead, circuit = replace(LOCAL, model="amc-local", url="http://127.0.0.1:9/v1"), routing.Circuit(clock)
    with Session(bind) as db:
        assert claim(db, scope, dead)  # this worker never comes back
    assert drive(bind, scope, dead, circuit) == 0  # its lease still holds
    with Session(bind) as db:
        make_due(db, scope, rid)
    assert drive(bind, scope, dead, circuit, 1) == 1
    clock.now += 600
    with fake() as back:
        assert drive(bind, scope, back.config, circuit) == len(CORE) - 1
    run = report(api, workforce, rid)
    assert [(j["outcome"], j.get("route", {}).get("taken")) for j in run["journal"]] == [
        ("routing_policy", None), ("lease_expired", None), ("ok", "deterministic"), *[("ok", "model")] * (len(CORE) - 1)]
    assert run["model_route"]["template_skills"] == ["director"]
    assert [step["output"]["text"].startswith(routing.LABEL) for step in run["checkpoints"]] == [True] + [False] * (len(CORE) - 1)


def test_a_run_without_an_approved_path_is_not_drafted_when_another_run_has_one(api, workforce):
    owner, alice, _, _, root, scope, bind, _ = workforce
    waiting = submit_and_start(api, workforce)
    policy(api, owner, scope, "deterministic")
    brief = create(api, root + "/briefs", owner, {"campaign_id": scope.campaign, "recipient_id": alice["id"], "title": "Second kit"})
    drafted = submit_and_start(api, (*workforce[:-1], brief))
    assert drive(bind, scope, replace(LOCAL, url="http://127.0.0.1:9/v1"), routing.Circuit(Clock())) == len(CORE)
    assert report(api, workforce, drafted)["state"] == "awaiting_qa"
    assert report(api, workforce, waiting)["state"] == "queued" and report(api, workforce, waiting)["checkpoints"] == []


def test_an_address_outside_this_machine_starts_a_worker_that_waits(monkeypatch):
    for name in [n for n in os.environ if n.startswith(("AMC_WORKFORCE_", "AMC_LOCAL_"))]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("AMC_LOCAL_MODEL_URL", "http://10.0.0.5:8080/v1")
    config = routing.configured()
    assert routing.Circuit().refuse(config) == "address_not_loopback"
    monkeypatch.setenv("AMC_MODEL_TIMEOUT", "1")
    with pytest.raises(ValueError):
        routing.configured()
    monkeypatch.setenv("AMC_MODEL_TIMEOUT", "30")
    monkeypatch.setenv("AMC_WORKFORCE_PROVIDER", "other")
    with pytest.raises(ValueError):
        routing.configured()


def test_the_worker_process_itself_takes_the_routed_way(api, workforce, monkeypatch):
    """`python -m app.workforce_worker --once`, with the test database in place of the configured one."""
    from app import workforce_worker as worker

    *_, scope, bind, _ = workforce
    rid = submit_and_start(api, workforce)
    monkeypatch.setattr(worker, "engine", bind)
    monkeypatch.setattr(worker, "prepare_database", lambda *a, **k: None)
    monkeypatch.setattr("dotenv.dotenv_values", dict)
    monkeypatch.setattr("sys.argv", ["workforce_worker", "--once"])
    for name in ("tenant", "client", "brand", "campaign", "operator"):
        monkeypatch.setenv("AMC_WORKER_" + name.upper(), getattr(scope, name))
    monkeypatch.setenv("AMC_WORKFORCE_PROVIDER", "local")
    monkeypatch.setenv("AMC_WORKFORCE_MODEL", "amc-local")
    monkeypatch.setenv("AMC_LOCAL_MODEL_URL", "http://10.0.0.5/v1")
    worker.main()
    assert report(api, workforce, rid)["model_route"]["waiting"] == "address_not_loopback"
    with fake() as model:
        monkeypatch.setenv("AMC_LOCAL_MODEL_URL", model.url)
        worker.main()  # the reply comes through the child process
        assert model.asked == [("GET", "/v1/models"), ("POST", "/v1/chat/completions")]
    run = report(api, workforce, rid)
    assert [step["skill"] for step in run["checkpoints"]] == ["director"] and run["journal"][-1]["route"]["address"] == "127.0.0.1"


def test_the_pool_process_reports_its_model_and_never_asks_a_foreign_address(monkeypatch):
    from app import pool_worker

    beats, reports = [], []

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def execute(self, statement, values=()):
            job = None
            if "heartbeat" in statement:
                beats.append(json.loads(values[0]).get("model_refusal"))
            elif "take()" in statement:
                if reports:
                    raise KeyboardInterrupt
                job = {"id": "j", "body": REQUEST}  # an offer that was already on its way
            else:
                reports.append(values[2])
            return type("Row", (), {"fetchone": lambda self: (job,)})()

    monkeypatch.setattr(pool_worker, "reviewed_runtime", lambda: True)
    monkeypatch.setattr(pool_worker.psycopg, "connect", lambda *a, **k: Connection())
    monkeypatch.setenv("AMC_POOL_DSN", "none")
    monkeypatch.setenv("AMC_WORKFORCE_PROVIDER", "local")
    monkeypatch.setenv("AMC_LOCAL_MODEL_URL", "http://10.0.0.5/v1")
    with pytest.raises(KeyboardInterrupt):
        pool_worker.main()
    assert beats == ["address_not_loopback"] * 2 and reports == ["provider_process"]


def test_a_pool_worker_reports_the_refusal_in_its_heartbeat():
    from app.scheduler_telemetry import worker_heartbeat

    sent = []

    class Connection:
        def execute(self, statement, values):
            sent.append(json.loads(values[0]))

    worker_heartbeat(Connection(), LOCAL, "model_unreachable")
    worker_heartbeat(Connection(), LOCAL)
    assert sent[0]["model_refusal"] == "model_unreachable" and "model_refusal" not in sent[1]


def scheduler(monkeypatch, scope, rid, workers):
    """Answers the scheduler queries; the claim, its rollback and the journal are the real ones on both databases."""
    from app import pool_dispatch

    route = {"tenant": scope.tenant, "client": scope.client, "brand": scope.brand, "campaign": scope.campaign, "operator": scope.operator}
    rows, offered = [{"worker": worker, **route, "run": rid, "step": 0} for worker in workers], []

    def query(db, sql, **values):
        if "insert into amc_ops.attempts" in sql:
            offered.append((values["worker"], values["ordinal"]))
        return SimpleNamespace(mappings=lambda: SimpleNamespace(all=lambda: rows), scalar=lambda: "2026-12-01")

    monkeypatch.setattr(pool_dispatch, "query", query)
    monkeypatch.setattr(pool_dispatch, "lock_scheduler", lambda db: None)
    monkeypatch.setattr(pool_dispatch, "node_for_slot", lambda *args: None)
    monkeypatch.setattr(routing, "pool_refusal", lambda db, worker: "model_failing" if worker == "dead" else None)
    return pool_dispatch.dispatch, offered


def test_a_run_refused_to_one_worker_goes_to_the_next_as_its_first_attempt(api, workforce, monkeypatch):
    *_, scope, bind, _ = workforce
    rid = submit_and_start(api, workforce)
    dispatch, offered = scheduler(monkeypatch, scope, rid, ["dead", "live"])
    assert dispatch(bind, LOCAL) is True and offered == [("live", 1)]
    assert [(j["outcome"], j.get("attempt")) for j in report(api, workforce, rid)["journal"]] == [("running", 1)]


def test_a_refused_offer_takes_no_attempt_and_the_wait_is_written_with_the_authority_of_the_worker(api, workforce, monkeypatch):
    *_, scope, bind, _ = workforce
    rid = submit_and_start(api, workforce)
    dispatch, offered = scheduler(monkeypatch, scope, rid, ["dead"])
    written = routing.pool_wait

    def pool_wait(db, *args):
        # The rollback also took back the actor that PostgreSQL knew; only a new savepoint sets it again (access.restore_context).
        assert db.in_nested_transaction()
        written(db, *args)

    monkeypatch.setattr(routing, "pool_wait", pool_wait)
    for _ in range(2):
        assert dispatch(bind, LOCAL) is False and offered == []
    run = report(api, workforce, rid)
    assert run["state"] == "queued" and run["model_route"]["waiting"] == "model_failing"
    assert [(j["outcome"], j.get("step")) for j in run["journal"]] == [("waiting", 0)], run["journal"]
    with Session(bind) as db:
        assert db.scalar(authorized_queue(db, scope).where(WorkforceRun.id == rid)).attempts == 0


def test_a_wait_is_not_counted_as_an_attempt_in_the_cost_of_a_unit():
    from app.campaign_operations_cost import inventory

    run = SimpleNamespace(journal=[routing.entry("routing_policy", policy={"revision": 1, "digest": "0" * 64})])
    routing.wait(run, "model_unreachable")
    unit = {"scope": {}, "status": "incomplete", "plan_id": "p", "id": "u", "run_id": "r", "labor": [], "worker_journal": run.journal}
    assert len(run.journal) == 2 and inventory(unit)["attempts"] == [] and "attempt_inventory" in inventory(unit)["missing"]


@pytest.mark.skipif(os.getenv("AMC_TEST_PG") != "1", reason="requires PostgreSQL")
def test_a_linear_run_of_the_pool_is_not_promised_a_template_path():
    from app.main import app
    from pool_lab import Lab, lab_client

    with lab_client(app) as client:
        lab = Lab(client, os.environ["AMC_MIGRATION_DSN"])
        try:
            from app.scheduler_telemetry import worker_heartbeat

            base, admin, _, client_id, _ = lab.cases[0]
            for worker in lab.workers:
                assert worker.take() is None
                worker_heartbeat(worker.conn, lab.config, "model_unreachable")
            for _ in range(3):
                assert not lab.dispatch()
            [row] = _model_waits(client, base, admin, client_id=client_id)["items"]
            assert row["id"] == lab.runs[0] and row["waiting"] == "model_unreachable" and row["template_path"] is False
            shown = client.get(f"{base}/workforce/runs/{lab.runs[0]}", headers=admin["headers"]).json()
            assert shown["graph"] is None and shown["model_route"]["template_path"] is False
        finally:
            lab.close()


@pytest.mark.skipif(os.getenv("AMC_TEST_PG") != "1", reason="requires PostgreSQL")
def test_the_dispatcher_offers_no_model_work_to_a_worker_whose_model_is_gone(pool):
    from app.scheduler_telemetry import worker_heartbeat

    def journals():
        return [pool.owner.execute("select journal,attempts from workforce_runs where id=%s", (rid,)).fetchone() for rid in pool.runs]

    for worker in pool.workers:
        assert worker.take() is None
        worker_heartbeat(worker.conn, pool.config, "model_unreachable")
    for _ in range(3):
        assert not pool.dispatch()
    for journal, attempts in journals():
        assert attempts == 0 and [(j["outcome"], j["route"]["taken"], j["route"]["why"]) for j in journal] == [("waiting", "waits", "model_unreachable")]
    for worker in pool.workers:
        worker_heartbeat(worker.conn, pool.config)
    assert pool.dispatch()


def _model_waits(api, base, actor, **params):
    response = api.get(base + "/model-waits", headers=actor["headers"], params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_model_waits_requires_a_wait_receipt_and_keeps_it_until_the_worker_resumes(api, workforce):
    from test_claim_desk import reader

    owner, _, _, base, root, scope, bind, _ = workforce
    editor = reader(api, owner, "editor")
    rid = submit_and_start(api, workforce)
    empty = {"total": 0, "items": []}
    assert report(api, workforce, rid)["state"] == "queued"
    assert _model_waits(api, base, owner) == empty
    # Reject the empty address locally before any connection can be attempted.
    unavailable, circuit = replace(LOCAL, url=""), routing.Circuit(Clock())
    assert drive(bind, scope, unavailable, circuit, 1) == 0
    item = {"id": rid, "campaign_id": scope.campaign, "client_id": scope.client, "brand_id": scope.brand,
            "campaign": "Launch", "brand": "Paper Street", "waiting": "address_not_loopback", "template_path": True,
            "pinned": None, "policy": {"revision": 0, "when_unavailable": "wait"}, "policy_changed": False}
    assert _model_waits(api, base, owner) == {"total": 1, "items": [item]}
    approved = policy(api, owner, scope, "deterministic")
    assert approved.status_code == 201
    current = {"revision": 1, "when_unavailable": "deterministic"}
    item.update(policy=current, policy_changed=True)
    assert _model_waits(api, base, owner) == {"total": 1, "items": [item]}
    assert drive(bind, scope, unavailable, circuit, 1) == 0
    pinned = api.post(f"{root}/runs/{rid}/model-routing", headers=editor["headers"],
                      json={"expected_revision": 1, "expected_digest": approved.json()["digest"]})
    assert pinned.status_code == 200
    item.update(pinned=current, policy_changed=False)
    assert _model_waits(api, base, owner) == {"total": 1, "items": [item]}
    # A later approval of the same choice is still a different revision from the pin.
    assert policy(api, owner, scope, "deterministic").status_code == 201
    item.update(policy={**current, "revision": 2}, policy_changed=True)
    assert _model_waits(api, base, owner) == {"total": 1, "items": [item]}
    assert drive(bind, scope, unavailable, circuit) == len(CORE)
    assert report(api, workforce, rid)["state"] == "awaiting_qa"
    assert _model_waits(api, base, owner) == empty
    assert api.get(base + "/model-waits/" + rid, params={"client_id": scope.client}, headers=owner["headers"]).status_code == 404


def test_model_waits_is_private_to_tenant_approvers_and_the_selected_client(api, workforce, agency):
    from test_claim_desk import reader

    owner, alice, bob, base, _, scope, bind, _ = workforce
    admin = reader(api, owner, "admin")
    rid = submit_and_start(api, workforce)
    assert drive(bind, scope, replace(LOCAL, url=""), routing.Circuit(Clock()), 1) == 0
    own = _model_waits(api, base, owner, client_id=scope.client)
    def detail(actor, client=scope.client):
        return api.get(base + "/model-waits/" + rid, params={"client_id": client}, headers=actor["headers"])

    assert own == _model_waits(api, base, admin)
    assert detail(admin).json() == own["items"][0]
    assert own["total"] == 1 and [row["id"] for row in own["items"]] == [rid]
    other_client = next(iter(agency[2][1][1]["clients"]))
    assert detail(owner, other_client).status_code == 404
    assert _model_waits(api, base, admin, client_id=other_client) == {"total": 0, "items": []}
    foreign = account(api, "OtherAgency")
    for actor in (alice, bob, reader(api, owner, "viewer"), reader(api, owner, "editor"), foreign):
        assert detail(actor).status_code == 404
        assert api.get(base + "/model-waits", headers=actor["headers"]).status_code == 404
    away = "/api/tenants/" + foreign["tenant"]
    client = create(api, away + "/clients", foreign, {"name": "Other client"})
    assert _model_waits(api, away, foreign) == {"total": 0, "items": []}
    assert api.get(base + "/model-waits", headers=owner["headers"], params={"client_id": client["id"]}).status_code == 404


def test_model_waits_pages_ignore_unstarted_work_and_cover_both_waits(api, workforce, monkeypatch):
    owner, alice, _, base, root, scope, bind, _ = workforce
    monkeypatch.setattr(routing, "WAIT_PAGE", 1)
    first = submit_and_start(api, workforce)
    unavailable = replace(LOCAL, url="")
    assert drive(bind, scope, unavailable, routing.Circuit(Clock()), 1) == 0
    brief = create(api, root + "/briefs", owner, {"campaign_id": scope.campaign, "recipient_id": alice["id"], "title": "Another brief"})
    second = submit_and_start(api, (*workforce[:-1], brief))
    assert "next_offset" not in _model_waits(api, base, owner)
    assert drive(bind, scope, unavailable, routing.Circuit(Clock()), 1) == 0
    page = _model_waits(api, base, owner)
    more = _model_waits(api, base, owner, offset=page["next_offset"])
    assert page["next_offset"] == 1 and more["previous_offset"] == 0 and "next_offset" not in more
    assert {row["id"] for row in page["items"] + more["items"]} == {first, second}
    assert api.get(base + "/model-waits", params={"offset": -1}, headers=owner["headers"]).status_code == 422

"""Row 8 of the mandatory negative tests: an accidental error or log response reveals no secret and no other tenant's data."""

import os
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import DBAPIError, StatementError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from agency_fixtures import account, create, postgres_api
from app import billing, commercial, influence, main, support_desk
from app.database import Base, get_db

ROUTES = ("clients", "brands", "campaigns")


@pytest.fixture(params=["sqlite", "postgres"])
def quiet(request):
    """The app behind a server that answers an unhandled exception with a 500 response instead of raising it into the test."""
    if request.param == "postgres":
        if os.environ.get("AMC_TEST_PG") != "1":
            pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
        with postgres_api() as real:
            yield real
        return
    # Same in-memory database as the shared client fixture, but built with raise_server_exceptions=False.
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _fk(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    main.app.dependency_overrides[get_db] = override_db
    with TestClient(main.app, raise_server_exceptions=False) as client:
        yield client
    main.app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def markers():
    """A signing key, a connection string with a password, and a note that belongs to another tenant; all synthetic."""
    nonce = uuid4().hex
    return {"secret": f"SYNTHETIC-SIGNING-KEY-{nonce}", "dsn": f"postgresql://app:SYNTHETIC-PASSWORD-{nonce}@db.invalid/amc",
            "other": f"SYNTHETIC-NOTE-OF-ANOTHER-TENANT-{nonce}"}


def failing(marks, kind, where=main):
    """The patch target of one forced failure: the audit helper of the app (or of the module named by `where`), or the commit of every session."""
    if kind == "service":
        def audit(*args, **kwargs):
            raise RuntimeError(f"synthetic service failure {marks['secret']} {marks['other']}")
        return (where, "audit", audit)
    def commit(self):
        raise StatementError("synthetic database failure " + marks["dsn"], "INSERT INTO synthetic (note, key) VALUES (%(note)s, %(key)s)",
                             {"note": marks["other"], "key": marks["secret"]}, None)
    return (Session, "commit", commit)


def request(client, method, url, **kwargs):
    """None when the real server of the lab closed the connection instead of answering (AD-53): a closed connection reveals nothing.
    The closed connection may be the pooled one the next request starts on, so that request is sent once more."""
    for attempt in (1, 2):
        try:
            return client.request(method, url, **kwargs)
        except httpx.ReadError:
            if attempt == 2:
                return None


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize("kind", ["service", "database"])
def test_failed_request_returns_one_generic_body_and_leaves_no_row(quiet, monkeypatch, route, kind):
    marks = markers()
    owner, other = account(quiet, "AgencyA"), account(quiet, "WorkspaceB")
    bases = {}
    for actor, label in ((owner, "A"), (other, "B")):
        base = bases[actor["id"]] = f"/api/tenants/{actor['tenant']}"
        actor["client"] = create(quiet, base + "/clients", actor, {"name": f"Client {label}"})["id"]
        actor["brand"] = create(quiet, base + "/brands", actor, {"client_id": actor["client"], "name": f"Brand {label}"})["id"]
    name = "Refused " + uuid4().hex

    def payload(actor):
        return {"clients": lambda: {"name": name},
                "brands": lambda: {"client_id": actor["client"], "name": name},
                "campaigns": lambda: {"brand_id": actor["brand"], "name": name, "brief": "Synthetic marketing brief",
                                      "objective": "Verify error hygiene"}}[route]()

    bodies = []
    with monkeypatch.context() as patch:
        patch.setattr(*failing(marks, kind))
        for actor in (owner, other):
            response = request(quiet, "POST", bases[actor["id"]] + "/" + route, headers=actor["headers"], json=payload(actor))
            if response is not None:
                assert response.status_code == 500, response.text
                assert not any(value in response.text for value in marks.values()), response.text
                assert "Traceback" not in response.text and 'File "' not in response.text
            bodies.append(None if response is None else response.content)
    if all(body is not None for body in bodies):
        assert bodies[0] == bodies[1]
    listing = request(quiet, "GET", bases[owner["id"]] + "/" + route, headers=owner["headers"])
    assert listing is not None and listing.status_code == 200 and name not in listing.text


def test_audit_listing_holds_no_event_or_secret_of_another_tenant(api):
    owner, other = account(api, "AgencyA"), account(api, "WorkspaceB")
    for actor, label in ((owner, "A"), (other, "B")):
        base = f"/api/tenants/{actor['tenant']}"
        actor["made"] = [create(api, base + "/clients", actor, {"name": f"Client {label}"})["id"]]
        actor["made"].append(create(api, base + "/brands", actor, {"client_id": actor["made"][0], "name": f"Brand {label}"})["id"])
    for viewer, stranger in ((owner, other), (other, owner)):
        response = api.get(f"/api/tenants/{viewer['tenant']}/audit", headers=viewer["headers"])
        assert response.status_code == 200, response.text
        rows = response.json()
        assert set(viewer["made"]) <= {row["subject_id"] for row in rows}
        theirs = {*stranger["made"], stranger["id"], stranger["tenant"], stranger["email"]}
        assert not theirs & {value for row in rows for value in row.values() if isinstance(value, str)}
        for secret in (viewer["password"], viewer["headers"]["Authorization"], stranger["password"], stranger["headers"]["Authorization"]):
            assert secret not in response.text


@pytest.mark.parametrize("path", ["/api/auth/register", "/api/auth/login"])
def test_invalid_authentication_input_is_not_echoed(api, path):
    password = "SYNTHETIC-PASSWORD-" + uuid4().hex
    response = api.post(path, json={"email": 123, "password": password})
    assert response.status_code == 422, response.text
    assert password not in response.text and "123" not in response.text


SECRET_ROUTES = [("/api/auth/verify-email", "token"), ("/api/me/invitation-link", "token"), ("/api/me/invitation-link/accept", "token"),
                 ("/api/auth/reauthenticate", "password")]
OTHER_SECRET = {"token": "password", "password": "token"}


@pytest.mark.parametrize("path, field", SECRET_ROUTES)
def test_secret_of_a_logged_in_route_is_not_echoed_by_an_invalid_body(api, path, field):
    """The four routes outside register and login whose body carries a password or a token answer 422 with one generic line per error."""
    secret = "SYNTHETIC-SECRET-" + uuid4().hex
    actor = account(api, "AgencyA")
    refused = api.post(path, headers=actor["headers"], json={field: 123, OTHER_SECRET[field]: secret})
    assert refused.status_code == 422, refused.text
    errors = refused.json()["detail"]
    assert all(error["loc"] == ["body"] and error["msg"] == "Invalid authentication input" for error in errors), refused.text
    assert secret not in refused.text and "123" not in refused.text
    # Control: a well-formed body reaches the route, which answers from its own check and does not echo the secret either.
    reached = api.post(path, headers=actor["headers"], json={field: secret + secret})
    assert reached.status_code in (400, 401, 403, 404), reached.text
    assert secret not in reached.text


def test_router_included_outside_main_answers_through_the_app_validation_handler(api):
    """The Studio handoff router is included by the Studio router, not by `app/main.py`; its validation failures still come from the app's handler."""
    actor = account(api, "AgencyA")
    path = f"/api/tenants/{actor['tenant']}/deliverables/{uuid4()}/studio/content-handoff"
    refused = api.post(path, headers=actor["headers"], json={})
    assert refused.status_code == 422 and "Traceback" not in refused.text and 'File "' not in refused.text, refused.text
    assert refused.json()["detail"][0]["loc"][0] == "body"
    # Control: without a session the same route is refused before its body is read.
    assert api.post(path, json={}).status_code == 401


def test_static_mount_answers_a_missing_file_without_a_traceback():
    """`/static` is a mount, not a router: an existing file is served, a missing one is a bare 404."""
    client = TestClient(main.app)
    present = sorted((main.ROOT / "static").glob("*.js"))[0].name
    assert client.get("/static/" + present).status_code == 200
    missing = client.get("/static/" + uuid4().hex + ".js")
    assert missing.status_code == 404 and "Traceback" not in missing.text and str(main.ROOT) not in missing.text


def test_bound_values_stay_out_of_database_error_text(api):
    """A failed statement must not carry its bound values in the exception text, which the server writes to its log."""
    from sqlalchemy import text

    from app.database import engine

    if engine.dialect.name != "postgresql":
        # The default suite must not open the file engine; the setting is what the error text depends on.
        assert engine.hide_parameters is True
        return
    secret, note = "SYNTHETIC-SIGNING-KEY-" + uuid4().hex, "SYNTHETIC-NOTE-" + uuid4().hex
    with pytest.raises(DBAPIError) as caught:
        with engine.connect() as connection:
            connection.execute(text("INSERT INTO synthetic_missing_table (secret, note) VALUES (:secret, :note)"), {"secret": secret, "note": note})
    assert secret not in str(caught.value) and note not in str(caught.value)


# AD-61 part three (threat T-06 of `docs/AMC-THREAT-MODEL-STAGE3.md`): the error-response body of a route of each stage-3 module.
# Each module has its own `audit` helper; the helper is what the service failure replaces, so the create route of that module
# is the one that fails. The agency owner may call the four create routes, so the two tenants are the two owners as above.
MODULES = {"support": support_desk, "commercial": commercial, "billing": billing, "influence": influence}
MODULE_PATHS = {"support": "/support/incidents", "commercial": "/commercial/sows", "billing": "/billing/subscription", "influence": "/influence/briefs"}


def module_request(module, base, actor, label):
    """The create route of one module, one valid body, and the name a row of that route would carry."""
    key, name = uuid4().hex, "Refused " + label + " " + uuid4().hex[:8]
    if module == "support":
        body = {"request_key": key, "title": name, "detail": "Synthetic detail of a refused report", "kind": "quality", "severity": "p2"}
    elif module == "commercial":
        body = {"client_id": actor["client"], "title": name, "scope": "Synthetic scope", "price_amount": "12000000", "currency": "VND",
                "request_key": key}
    elif module == "billing":
        body = {"plan_code": "sandbox-starter"}
    else:
        body = {"client_id": actor["client"], "title": name, "request_key": key}
    return base + MODULE_PATHS[module], body, name


@pytest.mark.parametrize("module", sorted(MODULES))
@pytest.mark.parametrize("kind", ["service", "database"])
def test_failed_request_on_a_module_route_returns_one_generic_body_and_leaves_no_row(quiet, monkeypatch, module, kind):
    """A forced failure on the create route of each of the four modules answers as the first modules do: 500, one body for two
    tenants, no secret, no bound value, no traceback, and no row left behind. The control runs right after, in the same test:
    the same request without the failure is accepted for both tenants and stands in the listing. The subscription of billing is
    one per tenant: its listing is empty until the control creates it."""
    marks = markers()
    owner, other = account(quiet, "AgencyA"), account(quiet, "WorkspaceB")
    calls = {}
    for actor, label in ((owner, "A"), (other, "B")):
        base = f"/api/tenants/{actor['tenant']}"
        actor["client"] = create(quiet, base + "/clients", actor, {"name": f"Client {label}"})["id"]
        calls[actor["id"]] = module_request(module, base, actor, label)

    def rows(actor):
        """The rows of the listing of this actor that the request would have created."""
        path, body, name = calls[actor["id"]]
        response = request(quiet, "GET", path, headers=actor["headers"])
        assert response is not None
        if module == "billing":
            found = [response.json()] if response.status_code == 200 else []
            return [row for row in found if row["plan"] == body["plan_code"]]  # the view of a subscription names its plan «plan»
        assert response.status_code == 200, response.text
        return [row for row in response.json() if row["title"] == name]

    assert [len(rows(actor)) for actor in (owner, other)] == [0, 0]
    bodies = []
    with monkeypatch.context() as patch:
        patch.setattr(*failing(marks, kind, where=MODULES[module]))
        for actor in (owner, other):
            path, body, _ = calls[actor["id"]]
            response = request(quiet, "POST", path, headers=actor["headers"], json=body)
            if response is not None:
                assert response.status_code == 500, response.text
                assert not any(value in response.text for value in marks.values()), response.text
                assert "Traceback" not in response.text and 'File "' not in response.text
            bodies.append(None if response is None else response.content)
    if all(body is not None for body in bodies):
        assert bodies[0] == bodies[1]
    assert [len(rows(actor)) for actor in (owner, other)] == [0, 0]
    for actor in (owner, other):
        path, body, _ = calls[actor["id"]]
        accepted = request(quiet, "POST", path, headers=actor["headers"], json=body)
        assert accepted is not None and accepted.status_code == 201, accepted.text
    assert [len(rows(actor)) for actor in (owner, other)] == [1, 1]

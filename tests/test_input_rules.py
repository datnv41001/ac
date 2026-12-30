"""Bad input never becomes a server error: half a surrogate pair, NaN, a NUL character, a giant offset and a number where a time is
expected each get a clear 4xx on every route, nothing is stored, and ordinary text, times and numbers still arrive as they were written."""

import importlib
import json
import pkgutil
import re
from datetime import date, datetime, time, timedelta
from typing import get_args
from uuid import uuid4

import pytest
from fastapi.exceptions import RequestValidationError
from pydantic import AwareDatetime, BaseModel, FutureDate, FutureDatetime, NaiveDatetime, PastDate, PastDatetime, TypeAdapter, ValidationError
from sqlalchemy import insert
from sqlalchemy.dialects.postgresql import psycopg

import app as package
from agency_fixtures import account, create
from app import billing_payments, campaign_operations_contracts, knowledge_contracts
from app.input_rules import Day, Moment, Time, problem
from app.input_rules import refusal as refusal_answer
from app.knowledge_store import canonical, digest
from app.main import app
from app.webhook_models import WebhookEffect
from test_webhooks import PROVIDER, STAMP, deliver, event

# JSON as it goes over the wire: Python's own encoder would refuse to write some of it.
BAD = {
    "half a surrogate pair": r'"Cafe \ud83d"',
    "the other half alone": r'"Cafe \ude00"',
    "low half first": r'"\ude00\ud83d"',
    "NUL character": r'"Cafe \u0000"',
    "not a number": "NaN",
    "infinity": "-Infinity",
    "a number that overflows": "1e999",
    "a number one past 64 bits": str(2**63),
    "a giant number": "9" * 30,
    "a number no float can hold": "9" * 400,
    "a giant fraction": "1e30",
    "runaway nesting": "[" * 400 + "]" * 400,
}
GIANT = "9" * 30
NUMBERS = [20260503, 20260503.5, "20260503", " 20260503 ", 0, "0", "-1", 1e9, True]


def send(api, actor, method, path, raw):
    return api.request(method, path, headers=actor["headers"] | {"Content-Type": "application/json"}, content=raw.encode())


def refusal(response):
    """The answer is a 422 a client can read, and it never sends the bad value back."""
    assert response.status_code == 422, response.text[:300]
    detail = response.json()["detail"]
    assert detail and all(set(error) >= {"loc", "msg", "type"} and error["msg"] for error in detail)
    response.text.encode("utf-8")
    assert "NaN" not in response.text and "\\ud" not in response.text and "\\u0000" not in response.text
    return detail


def operations():
    for path, methods in app.openapi()["paths"].items():
        for method, operation in methods.items():
            yield method.upper(), path, operation


def filled(path, **ids):
    return re.sub(r"\{(\w+)\}", lambda name: str(ids.get(name[1], uuid4())), path)


@pytest.mark.parametrize("name", BAD)
def test_every_route_with_a_body_refuses_a_value_that_cannot_be_stored(api, name):
    owner = account(api, "Orchard")
    count = 0
    for method, path, operation in operations():
        if "requestBody" not in operation:
            continue
        for body in ('{"name": %s}', '{"data": {"lines": ["Fresh pears", {"note": %s}]}}'):
            detail = refusal(send(api, owner, method, filled(path, tenant_id=owner["tenant"]), body % BAD[name]))
            assert detail[0]["loc"][0] == "body", (method, path)
        count += 1
    assert count > 100


def test_a_refused_body_stores_nothing_and_names_the_field(api):
    owner = account(api, "Ceramics")
    base = "/api/tenants/" + owner["tenant"]
    client = create(api, base + "/clients", owner, {"name": "Kiln"})
    brand = create(api, base + "/brands", owner, {"client_id": client["id"], "name": "Kiln home"})
    campaign = create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Glaze", "brief": "Synthetic brief", "objective": "Visits"})
    for value in BAD.values():
        raw = '{"campaign_id": "%s", "action_kind": "publish_social", "payload": {"posts": [{"text": %s}]}}' % (campaign["id"], value)
        detail = refusal(send(api, owner, "POST", base + "/actions", raw))
        assert detail[0]["loc"][:5] == ["body", "payload", "posts", 0, "text"]
    detail = refusal(send(api, owner, "POST", base + "/actions", r'{"payload": {"\ud83d": 1}}'))
    assert detail[0]["loc"][:2] == ["body", "payload"]
    assert api.get(base + "/actions", headers=owner["headers"]).json() == []


def test_a_password_with_a_nul_is_refused_and_never_sent_back(api):
    response = api.post("/api/auth/login", content=rb'{"email": "a@example.com", "password": "hunter-secret\u0000"}', headers={"Content-Type": "application/json"})
    assert refusal(response)[0]["msg"] == "Invalid authentication input"
    assert "hunter" not in response.text


def test_a_body_that_is_not_text_is_refused(api):
    """Without a JSON content type the framework hands over bytes, and the refusal cannot repeat them."""
    owner = account(api, "Printers")
    path = f"/api/tenants/{owner['tenant']}/clients"
    for kind, raw in (("text/plain", b"\xff\xfe\x00"), ("application/json", b'{"name": "\xff"}'), ("application/json", b'{"name": "\xed\xa0\xbd"}'),
                      ("application/json", b'{"name": ' + b"9" * 5000 + b"}"), ("application/json", b'{"name": ' + b"[" * 100_000 + b"]" * 100_000 + b"}")):
        response = api.post(path, headers=owner["headers"] | {"Content-Type": kind}, content=raw)
        assert response.status_code in (400, 422) and response.json()["detail"]


def test_ordinary_text_and_numbers_arrive_as_they_were_written(api):
    owner = account(api, "Bakery")
    path = f"/api/tenants/{owner['tenant']}/clients"
    for name in ("Bánh mì 🥖 Sài Gòn", "NaN Bakery", r"C:\u0000", "日本語 مرحبا"):
        for raw in (json.dumps({"name": name}), json.dumps({"name": name}, ensure_ascii=False)):
            response = send(api, owner, "POST", path, raw)
            assert response.status_code == 201 and response.json()["name"] == name
    assert problem({"edges": [2**63 - 1, -(2**63), 0.5, True, None], "deep": [[[]]]}) is None
    ordinary = refusal(send(api, owner, "POST", path, '{"name": ""}'))[0]
    assert ordinary["loc"] == ["body", "name"] and ordinary["input"] == ""  # an ordinary refusal still shows what was sent


def test_a_nul_in_the_address_or_a_cookie_is_refused_on_every_route(api):
    owner = account(api, "Florist")
    for method, path, operation in operations():
        names = [p["name"] for p in operation.get("parameters", ()) if p["in"] == "path"]
        for name in names:
            response = api.request(method, filled(path, **{name: "%00"}), headers=owner["headers"])
            assert refusal(response)[0]["loc"] == ["path", name], (method, path)
        response = api.request(method, filled(path), params={"q": "tulip\x00"}, headers=owner["headers"])
        assert refusal(response)[0]["loc"] in (["query", "q"], ["body"]), (method, path)  # the sign-in routes name no field
    response = api.get("/api/catalog/roles", headers=owner["headers"] | {"Cookie": r'shop="a\000b"'})
    assert refusal(response)[0]["loc"] == ["cookie", "shop"]
    assert api.get("/static/%00").status_code == 404


def workplace(api, label):
    """An owner with one client, brand and campaign, and their ids by the name a route gives them."""
    owner = account(api, label)
    base = "/api/tenants/" + owner["tenant"]
    client = create(api, base + "/clients", owner, {"name": label})
    brand = create(api, base + "/brands", owner, {"client_id": client["id"], "name": label + " brand"})
    campaign = create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Launch", "brief": "Synthetic brief", "objective": "Visits"})
    return owner, {"tenant_id": owner["tenant"], "client_id": client["id"], "brand_id": brand["id"], "campaign_id": campaign["id"]}


def test_a_giant_offset_is_refused_on_every_route(api, agency, monkeypatch):
    from test_forecast_trace import PATH as trace_path, offset_window
    from test_figure_snapshots import bring

    owner, ids = workplace(api, "Coffee")
    brand = filled("/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}", **ids)
    ids |= {"snapshot_id": bring(api, owner, brand, "Page,Clicks\n/a,1\n").json()["id"], "revision": 1}
    seen = set()
    for method, path, operation in operations():
        for parameter in operation.get("parameters", ()):
            if parameter["schema"].get("type") != "integer":
                continue
            name = parameter["name"]
            assert "maximum" in parameter["schema"], (path, name)
            needed = {"kind": "claim"} if path.endswith("/marketing/choices") else {}
            for value in (GIANT, str(2**63), "NaN"):
                if parameter["in"] == "path":
                    response = api.request(method, filled(path, **ids | {name: value}), headers=owner["headers"])
                else:
                    response = api.request(method, filled(path, **ids), params=needed | {name: value}, headers=owner["headers"])
                assert response.status_code == 422 and [parameter["in"], name] in [error["loc"] for error in response.json()["detail"]], (path, response.text)
            if "offset" in name:
                seen.add((path.rsplit("/", 1)[1], name))
                if path.endswith(trace_path):
                    # Continuations need an actual closed month, enough entries and the first page's snapshot.
                    with monkeypatch.context() as clock:
                        root, manager, query = offset_window(api, agency, clock)
                        accepted = api.request(method, root + trace_path, params=query | {name: 40}, headers=manager["headers"])
                        assert accepted.status_code == 200 and accepted.json()["offset"] == 40
                        assert accepted.json()["entries"][0]["running_variance_vnd"] == 190_000
                else:
                    accepted = api.request(method, filled(path, **ids), params=needed | {name: 40}, headers=owner["headers"])
                assert accepted.status_code == 200, (path, accepted.text)
    assert seen >= {("choices", "offset"), ("clarifications", "offset"), ("claim-desk", "claim_offset"), ("claim-desk", "source_offset"), ("qualifications", "offset")}


def models():
    """Every pydantic model of the product, with the module it lives in."""
    for module in pkgutil.iter_modules(package.__path__):
        importlib.import_module("app." + module.name)
    found, queue = set(), [BaseModel]
    while queue:
        for model in queue.pop().__subclasses__():
            if model not in found:
                found.add(model)
                queue.append(model)
    return sorted((m for m in found if m.__module__.startswith("app.")), key=lambda m: (m.__module__, m.__qualname__))


TIMES = {datetime, date, time, timedelta, AwareDatetime, NaiveDatetime, PastDate, PastDatetime, FutureDate, FutureDatetime}


def kinds(annotation):
    inner = get_args(annotation)
    return {annotation} if not inner else set().union(*(kinds(part) for part in inner))


def test_no_model_reads_a_number_as_a_time():
    checked = set()
    for model in models():
        for name, field in model.model_fields.items():
            if not kinds(field.annotation) & TIMES:
                continue
            checked.add((model.__name__, name))
            for value in NUMBERS:
                with pytest.raises(ValidationError) as refused:
                    model.model_validate({field.alias or name: value})
                assert any(error["loc"][:1] == (field.alias or name,) for error in refused.value.errors()), (model, name, value)
    assert checked >= {("Schedule", "due_at"), ("RFQ", "required_date"), ("Share", "expires_at"), ("TaxRate", "effective_from"), ("Credit", "expires_at"),
                       ("AddTask", "deadline"), ("OutcomeBody", "posted_on"), ("Source", "valid_until"), ("Availability", "observed_at"), ("Permission", "valid_until")}


def dated(schema, defs, inside=()):
    """The place of every time in the schema of a body, with the kind of command it belongs to."""
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[1]
        if name not in inside:
            yield from dated(defs[name], defs, (*inside, name))
    elif str(schema.get("format", "")).startswith("date"):
        yield {}, ()
    for option in schema.get("anyOf", []) + schema.get("oneOf", []):
        yield from dated(option, defs, inside)
    fixed = {name: value["const"] for name, value in schema.get("properties", {}).items() if "const" in value}
    for name, value in schema.get("properties", {}).items():
        for _, rest in dated(value, defs, inside):
            yield fixed, (name, *rest)


def test_every_route_that_takes_a_time_refuses_a_number_there(api):
    """The same rule as a user meets it: over HTTP, on every route whose body holds a time."""
    owner, ids = workplace(api, "Clinic")
    defs, seen = app.openapi()["components"]["schemas"], set()
    for method, path, operation in operations():
        body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
        for fixed, place in dated(body, defs):
            for value in (20260503, "20260503"):
                sent = value
                for name in reversed(place[1:]):
                    sent = {name: sent}
                response = api.request(method, filled(path, **ids), headers=owner["headers"], json=fixed | {place[0]: sent})
                places = [error["loc"] for error in refusal(response)]
                assert any(loc[0] == "body" and loc[-len(place):] == list(place) for loc in places), (method, path, place, places)
            seen.add(place[-1])
    assert seen >= {"due_at", "occurred_at", "requested_for", "required_date", "expires_at", "effective_from", "deadline", "posted_on", "source_date", "observed_at"}, seen
    # The data of a knowledge record is checked by its kind, inside the route.
    path = filled("/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/revisions", **ids)
    source = {"publisher": "Clinic", "document": "Price list", "entries": [], "valid_until": "2027-05-03T09:00:00+07:00"}
    record = {"subject": "price-list", "kind": "source", "expected_revision": 0, "visibility": "internal"}
    for name, value in (("valid_until", 20260503), ("valid_from", "20260503")):
        response = api.post(path, headers=owner["headers"], json=record | {"key": uuid4().hex, "data": source | {name: value}})
        assert response.status_code == 422 and response.json()["detail"], response.text
    kept = api.post(path, headers=owner["headers"], json=record | {"key": uuid4().hex, "data": source})
    assert kept.status_code in (200, 201), kept.text


def test_a_written_time_keeps_its_value_and_one_without_a_utc_form_is_refused():
    written = "2026-05-03T09:00:00+07:00"
    assert TypeAdapter(Moment).validate_python(written) == TypeAdapter(Time).validate_python(written) == datetime.fromisoformat(written)
    assert TypeAdapter(Moment).validate_python(datetime.fromisoformat(written)).isoformat() == written
    assert TypeAdapter(Day).validate_python("2026-05-03") == TypeAdapter(Day).validate_python(date(2026, 5, 3)) == date(2026, 5, 3)
    for edge in ("0001-01-01T00:00:00+14:00", "9999-12-31T23:59:59-14:00"):
        for kind in (Moment, Time):
            with pytest.raises(ValidationError):
                TypeAdapter(kind).validate_python(edge)
    with pytest.raises(ValidationError):
        TypeAdapter(Moment).validate_python("2026-05-03T09:00:00")


def test_a_person_who_types_a_number_for_a_date_is_told_so_and_no_rate_is_kept(api):
    owner = account(api, "Accountant")
    path = f"/api/tenants/{owner['tenant']}/billing/tax-rates"
    body = {"name": "VAT sandbox", "rate_per_mille": 80, "request_key": "rate-" + uuid4().hex}
    for value in (20260503, "20260503", "9999-12-31T23:59:59-14:00"):
        detail = refusal(api.post(path, headers=owner["headers"], json=body | {"effective_from": value}))
        assert detail[0]["loc"] == ["body", "effective_from"]
    kept = api.post(path, headers=owner["headers"], json=body | {"effective_from": "2026-05-03T09:00:00+07:00"})
    assert kept.status_code in (200, 201) and datetime.fromisoformat(kept.json()["effective_from"]) == datetime.fromisoformat("2026-05-03T09:00:00+07:00")


def test_a_credit_larger_than_the_ledger_can_hold_is_refused(api):
    owner = account(api, "Ledger")
    path = f"/api/tenants/{owner['tenant']}/billing/credits"
    for amount in (GIANT, int(GIANT), 2**31, str(2**31)):
        body = {"kind": "grant", "amount_minor": amount, "request_key": "credit-" + uuid4().hex, "note": "Synthetic"}
        assert refusal(api.post(path, headers=owner["headers"], json=body))[0]["loc"] == ["body", "amount_minor"]


@pytest.mark.parametrize("model, field", [("Payment", "amount_minor"), ("Refund", "amount_minor"), ("Decision", "expected_version"), ("Record", "expected_version"),
                                          ("Policy", "expected_version")])
def test_a_billing_number_beyond_an_integer_column_is_refused(model, field):
    """On PostgreSQL these go straight into a database function that takes an integer."""
    for value in (2**31, str(2**31), GIANT):
        with pytest.raises(ValidationError) as refused:
            getattr(billing_payments, model).model_validate({field: value})
        assert (field,) in [error["loc"] for error in refused.value.errors()]
    with pytest.raises(ValidationError) as rest:
        getattr(billing_payments, model).model_validate({field: 2**31 - 1})
    assert (field,) not in [error["loc"] for error in rest.value.errors()]


def test_the_refusal_itself_is_always_an_answer():
    """Whatever a refused input holds, also when a route raises the error itself."""
    deep = []
    for _ in range(5000):
        deep = [deep]
    for value in ("\ud83d", float("nan"), b"\xff", deep):
        answer = refusal_answer(RequestValidationError([{"type": "extra_forbidden", "loc": ("body", "\ud83d"), "msg": "Extra \ud83d", "input": value}]))
        assert answer.status_code == 422 and json.loads(answer.body)["detail"][0]["loc"] == ["body", "?"]


def test_a_signed_delivery_with_a_nul_or_a_giant_amount_records_nothing(api):
    owner = account(api, "Provider")
    base = f"/api/tenants/{owner['tenant']}/webhooks"
    endpoint = create(api, base + "/endpoints", owner, {"provider": PROVIDER})
    signed = {"endpoint": endpoint["id"], "secret": endpoint["secret"]}
    for body in (event("post", post_ref="post\x00"), event("post", post_ref="post\ud83d"), event("spend", id="a\x00b"), event("spend", amount=int(GIANT)), event("spend", amount=10**400)):
        assert deliver(api, body, **signed).status_code == 422, body
    for stamp in ("9" * 400, "9" * 5000):  # signed with the right secret, so only the number itself is wrong
        assert deliver(api, event("post"), **signed, timestamp=stamp).status_code == 401
    assert deliver(api, event("post"), **signed, timestamp="²", headers={STAMP: "²".encode("latin-1")}).status_code == 401  # a digit to Python, not a number
    assert api.get(base + "/events", headers=owner["headers"]).json() == []
    assert deliver(api, event("spend", amount=3_000_000_000), **signed).json()["effect"]["amount"] == 3_000_000_000  # more than 32 bits hold
    # PostgreSQL gets each value with a cast to the type of the model, so the model says bigint as its table does.
    assert "%(amount)s::BIGINT" in str(insert(WebhookEffect).values(amount=1).compile(dialect=psycopg.dialect()))


def test_a_text_longer_than_its_column_is_refused(api):
    """PostgreSQL refuses it inside the statement, after the route has accepted it."""
    owner = account(api, "Sector")
    path = f"/api/tenants/{owner['tenant']}/clients"
    assert refusal(api.post(path, headers=owner["headers"], json={"name": "Long", "sector": "x" * 161}))[0]["loc"] == ["body", "sector"]
    assert create(api, path, owner, {"name": "Long", "sector": "x" * 160})["name"] == "Long"


@pytest.mark.parametrize("kind", ["Key", "Name", "Note", "Ref"])
def test_the_shared_text_types_refuse_a_nul_wherever_they_are_used(kind):
    """These types also check data that never came through a route, such as the output of a worker."""
    good = "a" * 36
    for module in (knowledge_contracts, campaign_operations_contracts):
        if hasattr(module, kind):
            adapter = TypeAdapter(getattr(module, kind))
            assert adapter.validate_python(good) == good
            for bad in ("\x00" * 36, "a" * 35 + "\x00", "a" * 35 + "\ud83d"):
                with pytest.raises(ValidationError):
                    adapter.validate_python(bad)


def test_the_digests_of_stored_records_stay_the_same():
    """Computed at 7268fb0, before the types changed."""
    records = {
        "source": ({"publisher": " Hãng gốm Bát Tràng ", "document": "Bảng giá 2026", "valid_from": "2026-05-03T09:00:00+07:00", "valid_until": "2027-05-03T09:00:00.5+07:00",
                    "entries": [], "legacy_text": "Dòng 1\nDòng 2"}, "a8a535b03e30d0d03657e4f5ab610d0084bcaa29882787fe33e0218d3156843f"),
        "qualification": ({"approver_id": "a" * 36, "category": "regulated", "basis": "Đã đối chiếu", "valid_from": None, "valid_until": "2027-01-01T00:00:00Z"},
                          "684cdbbed23d32387ad7c4aa9af8c9e457b4f586b4c889e65b2b122c26195b58"),
        "profile": ({"name": "Phòng khám Răng Việt", "sells": "Khám răng", "audience": "Gia đình", "goal": "Tăng lịch hẹn"},
                    "a8edbac31948046ae119a85a2e71010e3c16899b062a066b85153823c90e016f"),
    }
    for kind, (data, kept) in records.items():
        assert digest(canonical(knowledge_contracts.TYPES[kind].model_validate(data).model_dump(mode="json"))) == kept

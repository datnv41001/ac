"""Row 8 of the negative test matrix over every route (AD-15): what a person typed stays out of the log, the refusal and the server error.

The app runs behind uvicorn as the Dockerfile starts it, access log on. The list of routes is read from the code, so a new route is swept
without any work here. A search word is the name or the phone number of a customer, so the query is swept like the path and the body."""

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote
from uuid import uuid4

import fastapi.dependencies.utils as solving
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from agency_fixtures import account
from app import device_api, handoff_outcome, identity_quota, main, redaction, webhooks
from app.security import current_user
from route_inventory import models_in, operations
from test_input_rules import filled, workplace
from test_redaction import absent, logged, served  # noqa: F401  (served is a fixture)

# The operations in which this sweep makes no failure happen, and why.
FIXED = "answers from files of the product, without the database and without anything that was sent"
NOT_ENTERED = {
    "GET /": FIXED, "GET /api/health": FIXED, "GET /api/catalog/roles": FIXED, "GET /api/catalog/company": FIXED,
    "POST /api/tenants/{tenant_id}/mcp/{invocation_id}": "asks for the key of an open invocation first; its own refusals are in "
                                                         "tests/test_safe_errors.py::test_the_tool_endpoint_of_a_model_does_not_repeat_what_it_was_sent",
}

DISPATCH = uuid4().hex + uuid4().hex


def marks():
    """One value of each kind a person may type into any field; all synthetic. The name has no pattern a mask could know."""
    nonce = uuid4().hex
    return {"name": "Nguyễn Thị Ngọc Lan", "plain_name": "Hoang Tuyetnhung", "phone": "0912 345 678", "phone_abroad": "+84987654321",
            "email": f"lan.{nonce[:8]}@khach.example", "token": f"Zq3xWv8Lk2Rt9Yp4{nonce}", "jwt": f"eyJhbGciOiJ9.eyJ{nonce}.c2ln"}


def body_of(operation, leaf):
    """A body of the declared fields with the same value everywhere, nested models included."""
    def made(model, depth=0):
        fields = {}
        for name, field in model.model_fields.items():
            inner = next(models_in(field.annotation), None)
            value = made(inner, depth + 1) if inner and depth < 4 else leaf
            fields[field.alias or name] = [value] if "list" in str(field.annotation) or "tuple" in str(field.annotation) else value
        return fields

    models = [model for parameter in operation.dependant.body_params for model in models_in(parameter.field_info.annotation)]
    return made(models[0]) if models else {leaf: leaf} if operation.dependant.body_params else None


def line_of(operation):
    return f"{operation.route.endpoint.__module__}.{operation.route.endpoint.__qualname__}"


def test_no_route_writes_what_it_was_sent_into_its_refusal_or_the_log(served):  # noqa: F811
    owner, ids = workplace(served.api, "XuongGom")
    values, sent, refused = marks(), 0, 0
    everything = " ".join(values.values())
    for operation in operations():
        own = filled(operation.path, **ids)
        named = re.sub(r"\{(\w+)\}", lambda part: ids["tenant_id"] if part[1] == "tenant_id" else quote(everything, safe=""), operation.path)
        query = dict.fromkeys([*operation.in_query, "q"], everything)
        body = body_of(operation, everything)
        requests = [dict(url=named, params=query, json=body), dict(url=own, params=query), dict(url=own, json=body), dict(url=own, params={everything: "1"})]
        for request in requests:
            answer = served.api.request(operation.method, headers=owner["headers"], **request)
            sent += 1
            assert answer.status_code < 500, (operation.name, answer.status_code)
            if answer.status_code >= 400:
                refused += 1
                absent(values, answer.text + str(answer.headers))
    log = logged(served, "never in the log")
    absent(values, log)
    # Control: the log is there, one line for each request, and says which route was called.
    assert log.count(' HTTP/1.1" ') >= sent and "?[hidden]" in log and "/[hidden]" in log
    assert refused > 1000, refused


def fail_inside(monkeypatch, user, text):
    """Whatever was sent, the route is entered; then its first use of the database fails, and the exception quotes everything."""
    params, body = solving.request_params_to_args, solving.request_body_to_args

    def any_params(fields, received):
        found, _ = params(fields, received)
        return {**{field.name: text for field in fields}, **found}, []

    async def any_body(body_fields, received_body, embed_body_fields):
        found, _ = await body(body_fields, received_body, embed_body_fields)
        for field in body_fields:
            model = next(models_in(field.field_info.annotation), None)
            found.setdefault(field.name, model.model_construct(**dict.fromkeys(model.model_fields, text)) if model else {text: text})
            if found[field.name] is None:
                found[field.name] = model.model_construct(**dict.fromkeys(model.model_fields, text)) if model else {text: text}
        return found, []

    def broken(self, *args, **kwargs):
        raise OperationalError("SELECT synthetic WHERE word = :word", {"word": text}, Exception("connection lost near " + text))

    monkeypatch.setattr(solving, "request_params_to_args", any_params)
    monkeypatch.setattr(solving, "request_body_to_args", any_body)
    for name in ("execute", "scalar", "scalars", "get", "flush", "commit", "query"):
        monkeypatch.setattr(Session, name, broken)
    # The limits of sign-in, mail and webhooks answer 503 by themselves when the database is away: they are let through here.
    for module in [module for module in sys.modules.values() if getattr(module, "admit", None) is identity_quota.admit]:
        monkeypatch.setattr(module, "admit", lambda *args, **kwargs: None)
    monkeypatch.setenv("AMC_SANDBOX_DISPATCH_KEY", DISPATCH)
    main.app.dependency_overrides[current_user] = lambda: user


def test_every_route_that_fails_answers_and_logs_without_the_values(served, monkeypatch):  # noqa: F811
    owner = account(served.api, "XuongGom")
    values, outside = marks(), {}
    everything = " ".join(values.values())
    kept = main.app.dependency_overrides.pop(current_user, None)
    try:
        with monkeypatch.context() as patch:
            fail_inside(patch, SimpleNamespace(id=owner["id"], email=owner["email"], is_active=True), everything)
            # What a few routes ask for before they use the database.
            sid = str(uuid4())
            proofs = {"X-AMC-Sandbox-Dispatch": DISPATCH, "Origin": str(served.api.base_url).rstrip("/"), "X-AMC-Session": sid, "X-AMC-Csrf": DISPATCH[:32],
                      "Cookie": f"{device_api.CONTEXT}={owner['id']}.now; {device_api.REFRESH}{sid}={owner['id']}.now.{sid}.{DISPATCH[:43]}; "
                                f"{device_api.CSRF}{sid}={DISPATCH[:32]}", webhooks.ENDPOINT_HEADER: uuid4().hex,
                      webhooks.TIMESTAMP_HEADER: "1", webhooks.SIGNATURE_HEADER: "sha256=" + uuid4().hex}
            work = {"kind": "execute", "request_id": uuid4().hex, "plan_id": str(uuid4()), "action_id": "work"}
            for operation in operations():
                answer = served.api.request(operation.method, filled(operation.path, tenant_id=owner["tenant"]), headers=owner["headers"] | proofs,
                                            params={"q": everything}, json=work if operation.path.endswith("/sandbox/dispatch") else {"word": everything})
                absent(values, answer.text + str(answer.headers))
                reference = answer.headers.get(redaction.HEADER)
                if answer.status_code != 500 or not reference:
                    outside[operation.name] = f"{answer.status_code} {answer.text[:120]}"
                    continue
                assert answer.json() == {"detail": "Something went wrong on our side. Give support the reference of this answer."}
                # Support finds the one failure by its reference: the function of this route, the kind of error, and the organisation.
                [line] = [line for line in logged(served, reference).splitlines() if "unexpected_error" in line and reference in line]
                assert line.endswith("endpoint=" + line_of(operation)), (operation.name, line)
    finally:
        main.app.dependency_overrides.pop(current_user, None)
        if kept:
            main.app.dependency_overrides[current_user] = kept
    log = logged(served, "never in the log")
    absent(values, log)
    assert "OperationalError" in log and owner["tenant"] in log
    absent({"secret of a header or a cookie": DISPATCH[:32]}, log)
    assert set(outside) == set(NOT_ENTERED), json.dumps(outside, indent=1, ensure_ascii=False)


def test_looking_for_a_handoff_leaves_no_search_word_anywhere(served, monkeypatch):  # noqa: F811
    """The step the ledger names: a person types the name or the phone number of a customer into the search of the handoffs."""
    owner = account(served.api, "XuongGom")
    values, path = marks(), f"/api/tenants/{owner['tenant']}/handoffs"
    for word in values.values():
        assert served.api.get(path, headers=owner["headers"], params={"q": word}).status_code == 200
        for wrong in ({"q": word, "limit": 0}, {"q": word * 20}, {"q": "x", "state": word}, {"q": "x", "cursor": word[:38]}, {"q": word, "client_id": word * 9}):
            answer = served.api.get(path, headers=owner["headers"], params=wrong)
            assert answer.status_code == 422, answer.text
            absent(values, answer.text)

    def matches(db, scope, columns, q):
        raise OperationalError("SELECT synthetic WHERE title LIKE :q", {"q": q}, Exception("canceling statement near " + q))

    monkeypatch.setattr(handoff_outcome, "matches", matches)
    for word in values.values():
        answer = served.api.get(path, headers=owner["headers"], params={"q": word})
        assert answer.status_code == 500 and answer.headers[redaction.HEADER]
        absent(values, answer.text + str(answer.headers))
    log = logged(served, answer.headers[redaction.HEADER])
    absent(values, logged(served, "never in the log"))
    assert log.count("endpoint=app.handoff_outcome.handoffs") == len(values) and f'"GET {path}?[hidden] HTTP/1.1" 200' in log


def test_the_start_command_keeps_the_log_settings_this_sweep_ran_with():
    """Another log configuration or format on the command line would write lines nobody looked at here."""
    docker = (Path(main.ROOT).parent / "Dockerfile").read_text(encoding="utf-8")
    command = json.loads(re.findall(r"^CMD (\[.*\])$", docker, re.M)[-1])
    assert command[:2] == ["uvicorn", "app.main:app"] and set(command[2:]) == {"--no-proxy-headers", "--host", "0.0.0.0", "--port", "8000"}


def test_no_path_of_the_app_carries_a_secret():
    """An identifier stays readable in the access log, and 32 hexadecimal digits look like one: a secret never belongs in a path."""
    names = {name for operation in operations() for name in operation.in_path}
    assert len(names) > 30 and not [name for name in names if re.search(r"token|secret|password|code|otp|link", name)]

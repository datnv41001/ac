"""Run 133 (main session): adds the test of part three of AD-61 to tests/test_error_response_hygiene.py of the SCRATCH CLONE
(the repo is not touched): the error-response body of the create route of each stage-3 module (T-06). Three exact-match
edits, each found exactly once, the line ending of the file kept: the import line gains the four module files; `failing` takes
the module whose audit helper it replaces (its old calls stay as they were); the new helper and the new test are appended.
Usage: r133m_patch_tests.py <clone>"""
import sys
from pathlib import Path

clone = Path(sys.argv[1])
path = clone / "tests" / "test_error_response_hygiene.py"
raw = path.read_bytes()
crlf = b"\r\n" in raw
text = raw.decode("utf-8").replace("\r\n", "\n")
assert "test_failed_request_on_a_module_route_returns_one_generic_body" not in text, "the test is already there"

OLD1 = "from app import main\n"
NEW1 = "from app import billing, commercial, influence, main, support_desk\n"
OLD2 = '''def failing(marks, kind):
    if kind == "service":
        def audit(*args, **kwargs):
            raise RuntimeError(f"synthetic service failure {marks['secret']} {marks['other']}")
        return (main, "audit", audit)
'''
NEW2 = '''def failing(marks, kind, where=main):
    """The patch target of one forced failure: the audit helper of the app (or of the module named by `where`), or the commit of every session."""
    if kind == "service":
        def audit(*args, **kwargs):
            raise RuntimeError(f"synthetic service failure {marks['secret']} {marks['other']}")
        return (where, "audit", audit)
'''
BLOCK = '''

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
'''
for old in (OLD1, OLD2):
    assert text.count(old) == 1, old[:50]
text = text.replace(OLD1, NEW1).replace(OLD2, NEW2)
assert text.endswith('assert secret not in str(caught.value) and note not in str(caught.value)\n'), text[-90:]
text += BLOCK
compile(text, str(path), "exec")
path.write_bytes(("\r\n" if crlf else "\n").join(text.split("\n")).encode("utf-8"))
print(f"patched {path.name}: import line, failing(where=...), +{BLOCK.count(chr(10)) - 2} lines; line ending {'CRLF' if crlf else 'LF'} kept")

"""Run 66: the create route of the commercial module carries one identifier field in its body (`client_id`), so it goes on the
pinned inventory of matrix row 3, and its sweep gets an explicit test with the positive control: both directions across
tenants are refused and leave nothing behind; staff of the tenant may write for every client of the tenant.
Both files keep their line endings (checked: LF only).
Usage: r66_pin.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
PIN, TEST = repo / "tests" / "test_body_identifier_inventory.py", repo / "tests" / "test_commercial.py"


def patch(path, change):
    raw = path.read_bytes()
    assert b"\r\n" not in raw, path.name
    rows = raw.decode("utf-8").split("\n")
    change(rows)
    return path, "\n".join(rows).encode("utf-8")


ANCHOR = '    "POST /api/tenants/{tenant_id}/deliverables": ('
ENTRY = ['    "POST /api/tenants/{tenant_id}/commercial/sows": (', '        "client_id",', "    ),"]


def pin(rows):
    hits = [n for n, line in enumerate(rows) if line == ANCHOR]
    assert len(hits) == 1 and not any("commercial" in line for line in rows), hits
    rows[hits[0]:hits[0]] = ENTRY


NEW_TEST = '''def test_a_client_of_another_tenant_named_in_the_body_cannot_receive_a_statement_of_work(api, agency):
    """Matrix row 3, the create route and its one identifier field: a `client_id` of another tenant in the body is refused as
    a client of nowhere and nothing is recorded, in both directions. `tests/test_body_identifier_inventory.py` pins this
    route for this sweep. The composite foreign key (tenant, client) repeats the rule in the database."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    foreign = create(api, "/api/tenants/" + stranger["tenant"] + "/clients", stranger, {"name": "Client Elsewhere"})
    path, client_a, client_b = base + PATH, next(iter(a["clients"])), next(iter(b["clients"]))
    # A staff member of this tenant names the client of the other tenant: refused twice, nothing is recorded.
    for _ in range(2):
        assert api.post(path, headers=owner["headers"], json=draft(client_id=foreign["id"])).status_code == 404
        assert api.post(path, headers=editor["headers"], json=draft(client_id=foreign["id"])).status_code == 404
    assert api.get(path, headers=owner["headers"]).json() == []
    # The owner of the other tenant names a client of this tenant in their own tenant: refused twice, nothing is recorded there.
    for client in (client_a, client_b):
        assert api.post(other, headers=stranger["headers"], json=draft(client_id=client)).status_code == 404
    assert api.get(other, headers=stranger["headers"]).json() == []
    # The control: the same request with a client of the caller's tenant is accepted, by the owner and by an editor for
    # either client of the tenant; each client's contact reads the statements of that client only.
    mine = create(api, path, owner, draft(client_id=client_a))
    theirs = create(api, path, editor, draft(client_id=client_b, title="Autumn campaign"))
    assert (mine["client_id"], theirs["client_id"], theirs["author_id"]) == (client_a, client_b, editor["id"])
    assert [item["id"] for item in api.get(path, headers=alice["headers"]).json()] == [mine["id"]]
    assert [item["id"] for item in api.get(path, headers=bob["headers"]).json()] == [theirs["id"]]
    assert sorted(item["id"] for item in api.get(path, headers=editor["headers"]).json()) == sorted([mine["id"], theirs["id"]])


'''.split("\n")
BEFORE = "def raw_signoff(bind, who, tenant, sow, revision, digest, signer):"


def sweep(rows):
    hits = [n for n, line in enumerate(rows) if line == BEFORE]
    assert len(hits) == 1 and not any("named_in_the_body_cannot_receive" in line for line in rows), hits
    assert rows[hits[0] - 1] == "" and rows[hits[0] - 2] == "", "expected two blank lines before the helper"
    rows[hits[0] - 1:hits[0] - 1] = NEW_TEST


plans = [patch(PIN, pin), patch(TEST, sweep)]
for path, data in plans:
    path.write_bytes(data)
    print("written", path.name, len(data.split(b"\n")), "lines")

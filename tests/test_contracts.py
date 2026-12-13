"""AD-58 (part two of AGY-03): contracts generated from signed statements of work, numbered annexes attached to an active
contract, and the deterministic printable document. Tested on SQLite and PostgreSQL lab (`AMC_TEST_PG=1`): acceptance chain,
cross-tenant and cross-client isolation (API twice + raw SQL RLS/triggers), draft-terminated visibility (`sent_at IS NOT NULL`),
audit events, rival-insertion 409 on every `except` branch, blank-value 422, and partial-migration startup gate."""
import os
import re
from contextlib import closing, contextmanager
from uuid import uuid4

import psycopg
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from agency_fixtures import account, create, invite_member
from app import contracts
from app.access import set_context
from app.contracts import contract_digest, printable_text
from app.database import engine, get_db, prepare_database
from app.main import app
from app.security import sign_actor
from migrations.quotes_contract import quotes_installed

PATH = "/commercial"
SOW_PATH = PATH + "/sows"
CONTRACTS = PATH + "/contracts"
SPACES = "0" * 64


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    return engine


def staff(api, base, owner, name, role):
    person = account(api, name)
    invite_member(api, base, owner["headers"], person["headers"], email=person["email"], role=role)
    return person


def refused(response, status, needle):
    assert response.status_code == status, (response.status_code, response.text)
    assert needle.lower() in response.text.lower(), response.text


def signed_sow(api, base, author, signer, client_id, title="Spring SOW", price="15000000", scope="Landing page and copy"):
    sow = create(api, base + SOW_PATH, author, {
        "request_key": uuid4().hex, "client_id": client_id, "title": title,
        "scope": scope, "price_amount": price, "currency": "VND",
    })
    rev = sow["revisions"][0]
    res = api.post(f"{base}{SOW_PATH}/{sow['id']}/signoffs", headers=signer["headers"],
                   json={"revision": rev["revision"], "digest": rev["digest"]})
    assert res.status_code == 201 and res.json()["effective"] is True, res.text
    return res.json()


def contract_body(sow_id, **over):
    return {"request_key": uuid4().hex, "sow_id": sow_id, "title": "Master Service Agreement",
            "terms_body": "Standard sandbox terms, confidentiality and deliverables schedule.",
            "effective_from": "2026-12-15", "effective_until": "2027-06-15"} | over


def annex_body(**over):
    return {"request_key": uuid4().hex, "title": "Add paid social sprint",
            "change_summary": "Add two paid-social ad sets and weekly reporting.",
            "price_delta_minor": 350000000, "currency": "VND"} | over


def scalar(statement, value):
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
            row = conn.execute(statement.replace(":value", "%s"), (value,)).fetchone()
            return row[0] if row else None
    with Session(bind) as db:
        return db.execute(text(statement), {"value": value}).scalar()


def count(column, table, value):
    return scalar(f"SELECT count(*) FROM {table} WHERE {column} = :value", value)


def audit_of(subject_id):
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
            rows = conn.execute("SELECT event, user_id FROM audit_events WHERE subject_id = %s ORDER BY event, id", (subject_id,)).fetchall()
            return [(row[0], row[1]) for row in rows]
    with Session(bind) as db:
        rows = db.execute(text("SELECT event, user_id FROM audit_events WHERE subject_id = :v ORDER BY event, id"), {"v": subject_id}).all()
        return [(row[0], row[1]) for row in rows]


def raw(bind, statement, who, tenant, **values):
    """Run one raw SQL statement as `who` inside `tenant`, returning SQLSTATE on DBAPIError or None if accepted."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(statement), values)
            db.commit()
            return None
        except DBAPIError as err:
            db.rollback()
            return getattr(err.orig, "sqlstate", None) or str(err)


def rival_write(bind, statement, who, tenant, **values):
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        db.execute(text(statement), {"id": str(uuid4()), "tenant": tenant, "actor": who["id"], **values})
        db.commit()


def test_contract_digest_and_printable_text_are_deterministic():
    contract = {"tenant_id": "t1", "client_id": "c1", "sow_id": "s1", "sow_revision": 1, "sow_digest": "a" * 64,
                "title": "MSA", "terms_body": "Terms text", "base_price_minor": 1500000000, "currency": "VND",
                "base_scope": "Landing page", "effective_from": "2026-12-15", "effective_until": "2027-06-15"}
    d1 = contract_digest(contract)
    d2 = contract_digest(dict(contract))
    assert d1 == d2 and re.fullmatch(r"[0-9a-f]{64}", d1)
    text1 = printable_text(contract, [{"annex_number": 1, "title": "Add ads", "change_summary": "Two ad sets",
                                       "price_delta_minor": 350000000, "currency": "VND", "state": "signed", "digest": "b" * 64}])
    assert "MSA" in text1 and "18500000.00 VND" in text1 and "Annex 1: Add ads" in text1


def test_acceptance_chain_contract_from_signed_sow_annexes_printable_and_termination(api, agency):
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + CONTRACTS, next(iter(a["clients"]))
    # An unsigned SOW cannot spawn a contract.
    unsigned = create(api, base + SOW_PATH, editor, {
        "request_key": uuid4().hex, "client_id": client_a, "title": "Unsigned SOW",
        "scope": "Not signed yet", "price_amount": "10000000", "currency": "VND",
    })
    refused(api.post(root, headers=editor["headers"], json=contract_body(unsigned["id"])), 409, "signed")
    # 1. Create draft contract from a signed SOW; replay with same request_key returns the same contract.
    sow = signed_sow(api, base, editor, alice, client_a)
    body = contract_body(sow["id"])
    draft = create(api, root, editor, body)
    url = f"{root}/{draft['id']}"
    assert (draft["state"], draft["client_id"], draft["sow_id"], draft["sow_revision"], draft["base_price_minor"], draft["currency"]) == (
        "draft", client_a, sow["id"], 1, 1500000000, "VND")
    again = api.post(root, headers=editor["headers"], json=body)
    assert again.status_code == 201 and again.json()["id"] == draft["id"]
    refused(api.post(root, headers=editor["headers"], json=body | {"title": "Different"}), 409, "request key")
    # 2. Edit draft by base_digest; stale digest refused.
    edit = {"base_digest": draft["digest"], "title": "Master Service Agreement v2",
            "terms_body": "Updated SLA and confidentiality clauses.", "effective_from": "2026-12-15", "effective_until": "2027-12-15"}
    edited = api.put(url, headers=editor["headers"], json=edit)
    assert edited.status_code == 200 and edited.json()["digest"] != draft["digest"]
    refused(api.put(url, headers=editor["headers"], json=edit), 409, "digest")
    # Draft hidden from client contact; annexes cannot be added before active.
    assert api.get(url, headers=alice["headers"]).status_code == 404
    refused(api.post(url + "/annexes", headers=editor["headers"], json=annex_body()), 409, "active")
    # 3. Send contract; sent contract is immutable.
    sent = api.post(url + "/send", headers=editor["headers"])
    assert sent.status_code == 200 and sent.json()["state"] == "sent" and sent.json()["sent_at"] is not None
    refused(api.put(url, headers=editor["headers"], json=edit | {"base_digest": sent.json()["digest"]}), 409, "draft")
    # 4. Client signs contract by digest -> active; replay by same signer returns 200; wrong digest refused.
    refused(api.post(url + "/sign", headers=alice["headers"], json={"digest": SPACES}), 409, "digest")
    signed = api.post(url + "/sign", headers=alice["headers"], json={"digest": sent.json()["digest"]})
    assert signed.status_code == 200 and signed.json()["state"] == "active" and signed.json()["signed_by"] == alice["id"]
    replay = api.post(url + "/sign", headers=alice["headers"], json={"digest": sent.json()["digest"]})
    assert replay.status_code == 200 and replay.json()["id"] == draft["id"]
    # 5. Add annex 1 (signed by client) and annex 2 (withdrawn by staff).
    a1 = create(api, url + "/annexes", editor, annex_body())
    a2 = create(api, url + "/annexes", editor, annex_body(title="Discount withdrawn", price_delta_minor=-200000000))
    assert (a1["annex_number"], a1["state"]) == (1, "sent") and (a2["annex_number"], a2["state"]) == (2, "sent")
    refused(api.post(f"{url}/annexes/{a1['id']}/sign", headers=alice["headers"], json={"digest": SPACES}), 409, "digest")
    s1 = api.post(f"{url}/annexes/{a1['id']}/sign", headers=alice["headers"], json={"digest": a1["digest"]})
    assert s1.status_code == 200 and s1.json()["state"] == "signed" and s1.json()["signed_by"] == alice["id"]
    s1_again = api.post(f"{url}/annexes/{a1['id']}/sign", headers=alice["headers"], json={"digest": a1["digest"]})
    assert s1_again.status_code == 200 and s1_again.json()["id"] == a1["id"]
    w2 = api.post(f"{url}/annexes/{a2['id']}/withdraw", headers=owner["headers"])
    assert w2.status_code == 200 and w2.json()["state"] == "withdrawn"
    refused(api.post(f"{url}/annexes/{a2['id']}/sign", headers=alice["headers"], json={"digest": a2["digest"]}), 409, "sent")
    # 6. Printable document includes signed SOW + contract terms + signed annex 1, excludes withdrawn annex 2.
    printed = api.get(url + "/printable", headers=alice["headers"])
    assert printed.status_code == 200
    doc = printed.json()
    assert (doc["effective_total_minor"], doc["effective_total_amount"], doc["signed_annex_count"]) == (1850000000, "18500000.00", 1)
    assert "Master Service Agreement v2" in doc["document_text"] and "Annex 1: Add paid social sprint" in doc["document_text"]
    assert "Discount withdrawn" not in doc["document_text"]
    # 7. Terminate contract -> refuses new annexes and further termination.
    term = api.post(url + "/terminate", headers=owner["headers"])
    assert term.status_code == 200 and term.json()["state"] == "terminated"
    refused(api.post(url + "/annexes", headers=editor["headers"], json=annex_body()), 409, "active")
    refused(api.post(url + "/terminate", headers=owner["headers"]), 409, "terminated")


def test_isolation_hidden_draft_termination_and_raw_sql_rls(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    root, other = base + CONTRACTS, f"/api/tenants/{stranger['tenant']}{CONTRACTS}"
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))
    sow_a = signed_sow(api, base, editor, alice, client_a, title="SOW A")
    sow_b = signed_sow(api, base, owner, bob, client_b, title="SOW B")
    ca = create(api, root, editor, contract_body(sow_a["id"], title="Contract A"))
    cb = create(api, root, owner, contract_body(sow_b["id"], title="Contract B"))
    # A draft terminated before sending (sent_at NULL) stays hidden from client contact.
    never_sent = create(api, root, editor, contract_body(sow_a["id"], title="Draft Terminated"))
    assert api.post(f"{root}/{never_sent['id']}/terminate", headers=editor["headers"]).status_code == 200
    for c in (ca, cb):
        assert api.post(f"{root}/{c['id']}/send", headers=editor["headers"]).status_code == 200
    assert api.post(f"{root}/{ca['id']}/sign", headers=alice["headers"], json={"digest": ca["digest"]}).status_code == 200
    annex_a = create(api, f"{root}/{ca['id']}/annexes", editor, annex_body())
    # Cross-tenant refused twice everywhere (including naming foreign sow_id in stranger's own tenant).
    for _ in range(2):
        h = stranger["headers"]
        assert api.get(root, headers=h).status_code == 404
        assert api.get(f"{root}/{ca['id']}", headers=h).status_code == 404
        assert api.get(f"{root}/{ca['id']}/printable", headers=h).status_code == 404
        assert api.post(root, headers=h, json=contract_body(sow_a["id"])).status_code == 404
        assert api.post(other, headers=h, json=contract_body(sow_a["id"])).status_code == 404
        assert api.post(f"{root}/{ca['id']}/sign", headers=h, json={"digest": ca["digest"]}).status_code == 404
        assert api.post(f"{root}/{ca['id']}/annexes", headers=h, json=annex_body()).status_code == 404
        assert api.post(f"{root}/{ca['id']}/annexes/{annex_a['id']}/sign", headers=h, json={"digest": annex_a["digest"]}).status_code == 404
    assert api.get(other, headers=stranger["headers"]).json() == []
    # Cross-client isolation & draft-terminated hidden from Alice.
    assert [x["id"] for x in api.get(root, headers=alice["headers"]).json()] == [ca["id"]]
    assert api.get(f"{root}/{never_sent['id']}", headers=alice["headers"]).status_code == 404
    assert api.get(f"{root}/{cb['id']}", headers=alice["headers"]).status_code == 404
    assert [x["id"] for x in api.get(root, headers=bob["headers"]).json()] == [cb["id"]]
    assert api.get(f"{root}/{ca['id']}", headers=bob["headers"]).status_code == 404
    assert api.get(f"{root}/{ca['id']}/printable", headers=bob["headers"]).status_code == 404
    assert api.post(f"{root}/{ca['id']}/annexes/{annex_a['id']}/sign", headers=bob["headers"], json={"digest": annex_a["digest"]}).status_code == 404
    # Viewer cannot write; staff cannot sign.
    assert api.post(root, headers=viewer["headers"], json=contract_body(sow_a["id"])).status_code == 404
    assert api.post(f"{root}/{ca['id']}/terminate", headers=viewer["headers"]).status_code == 404
    refused(api.post(f"{root}/{cb['id']}/sign", headers=editor["headers"], json={"digest": cb["digest"]}), 403, "contact")
    refused(api.post(f"{root}/{ca['id']}/annexes/{annex_a['id']}/sign", headers=editor["headers"], json={"digest": annex_a["digest"]}), 403, "contact")
    # Raw SQL checks.
    bind = bind_of()
    if bind.dialect.name == "sqlite":
        with Session(bind) as db:
            with pytest.raises(DBAPIError, match="draft"):
                db.execute(text("UPDATE commercial_contracts SET title='Hacked' WHERE id=:id"), {"id": ca["id"]})
            db.rollback()
            with pytest.raises(DBAPIError, match="closed|allowed"):
                db.execute(text("UPDATE commercial_contracts SET state='draft' WHERE id=:id"), {"id": ca["id"]})
            db.rollback()
        return
    # PostgreSQL RLS & triggers: Alice sees only ca (never_sent and cb hidden); staff cannot edit active contract terms;
    # Bob cannot sign ca's annex; stranger sees 0 rows.
    with Session(bind) as db:
        set_context(db, actor=alice["id"], tenant=owner["tenant"])
        sign_actor(db, alice["id"])
        assert list(db.scalars(text("SELECT id FROM commercial_contracts ORDER BY id"))) == [ca["id"]]
    with Session(bind) as db:
        set_context(db, actor=stranger["id"], tenant=owner["tenant"])
        sign_actor(db, stranger["id"])
        assert db.execute(text("SELECT count(*) FROM commercial_contracts")).scalar() == 0
    assert raw(bind, "UPDATE commercial_contracts SET title='Hacked' WHERE id=:id", editor, owner["tenant"], id=ca["id"]) == "55000"
    assert raw(bind, "UPDATE commercial_annexes SET state='signed', signed_by=:actor, signed_at=CURRENT_TIMESTAMP, closed_at=CURRENT_TIMESTAMP WHERE id=:id",
               editor, owner["tenant"], id=annex_a["id"], actor=editor["id"]) == "42501"
    # Positive control: Alice signs annex_a via raw SQL succeeds.
    assert raw(bind, "UPDATE commercial_annexes SET state='signed', signed_by=:actor, signed_at=CURRENT_TIMESTAMP, closed_at=CURRENT_TIMESTAMP WHERE id=:id",
               alice, owner["tenant"], id=annex_a["id"], actor=alice["id"]) is None
    # Once signed, annex cannot change again.
    assert raw(bind, "UPDATE commercial_annexes SET state='withdrawn' WHERE id=:id", editor, owner["tenant"], id=annex_a["id"]) == "42501"


def test_audit_events_for_staff_writes_and_none_for_client_sign(api, agency):
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + CONTRACTS, next(iter(a["clients"]))
    sow = signed_sow(api, base, editor, alice, client_a)
    c = create(api, root, editor, contract_body(sow["id"]))
    url = f"{root}/{c['id']}"
    assert api.put(url, headers=owner["headers"], json={"base_digest": c["digest"], "title": "MSA Updated",
                                                        "terms_body": "Revised terms", "effective_from": "2026-12-15"}).status_code == 200
    sent = api.post(url + "/send", headers=editor["headers"]).json()
    assert api.post(url + "/sign", headers=alice["headers"], json={"digest": sent["digest"]}).status_code == 200
    a1 = create(api, url + "/annexes", editor, annex_body())
    assert api.post(f"{url}/annexes/{a1['id']}/sign", headers=alice["headers"], json={"digest": a1["digest"]}).status_code == 200
    a2 = create(api, url + "/annexes", owner, annex_body(title="Second"))
    assert api.post(f"{url}/annexes/{a2['id']}/withdraw", headers=owner["headers"]).status_code == 200
    assert api.post(url + "/terminate", headers=owner["headers"]).status_code == 200
    assert audit_of(c["id"]) == [("commercial.contract_changed", owner["id"]), ("commercial.contract_created", editor["id"]),
                                 ("commercial.contract_sent", editor["id"]), ("commercial.contract_terminated", owner["id"])]
    assert audit_of(a1["id"]) == [("commercial.annex_created", editor["id"])]
    assert audit_of(a2["id"]) == [("commercial.annex_created", owner["id"]), ("commercial.annex_withdrawn", owner["id"])]


RAW_CONTRACT = """INSERT INTO commercial_contracts (id, tenant_id, client_id, sow_id, sow_revision, sow_digest, title, terms_body,
                  base_price_minor, currency, base_scope, effective_from, effective_until, state, digest, author_id, request_key, request_digest, created_at, updated_at)
                  VALUES (:id, :tenant, :client, :sow, 1, :sow_digest, 'Rival', 'rival', 100, 'VND', 'scope', '2026-12-15', NULL, 'draft', :fp, :actor, :key, :fp, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"""
RAW_SIGN_CONTRACT = "UPDATE commercial_contracts SET state='active', signed_by=:actor, signed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=:cid"
RAW_ANNEX = """INSERT INTO commercial_annexes (id, tenant_id, contract_id, annex_number, title, change_summary, price_delta_minor, currency,
               state, digest, author_id, request_key, request_digest, created_at, updated_at)
               VALUES (:id, :tenant, :cid, :num, 'Rival annex', 'rival', 0, 'VND', 'sent', :fp, :actor, :key, :fp, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"""
RAW_SIGN_ANNEX = "UPDATE commercial_annexes SET state='signed', signed_by=:actor, signed_at=CURRENT_TIMESTAMP, closed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=:aid"


def test_rival_insertion_and_race_branches_answer_409_and_keep_nothing(api, agency, monkeypatch):
    """Every `except` branch on a write path in app/contracts.py is exercised by a rival write through a separate connection
    between the lookup and the write (create_contract, sign_contract, create_annex, sign_annex)."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a, tenant = base + CONTRACTS, next(iter(a["clients"])), owner["tenant"]
    sow = signed_sow(api, base, editor, alice, client_a)
    sow_digest = sow["revisions"][0]["digest"]
    bind = bind_of()
    real_clock, rivals = contracts.clock, []

    def clock_with_rival(db):
        ans = real_clock(db)
        if rivals:
            rivals.pop()()
        return ans

    monkeypatch.setattr(contracts, "clock", clock_with_rival)
    # 1. create_contract request_key race -> 409
    body = contract_body(sow["id"])
    rivals.append(lambda: rival_write(bind, RAW_CONTRACT, editor, tenant, client=client_a, sow=sow["id"], sow_digest=sow_digest, key=body["request_key"], fp=SPACES))
    refused(api.post(root, headers=editor["headers"], json=body), 409, "already recorded")
    assert rivals == [] and count("request_key", "commercial_contracts", body["request_key"]) == 1
    # 2. sign_contract race (already signed by rival before flush) -> 409
    c = create(api, root, editor, contract_body(sow["id"], title="Race contract"))
    sent = api.post(f"{root}/{c['id']}/send", headers=editor["headers"]).json()
    rivals.append(lambda: rival_write(bind, RAW_SIGN_CONTRACT, alice, tenant, cid=c["id"]))
    refused(api.post(f"{root}/{c['id']}/sign", headers=alice["headers"], json={"digest": sent["digest"]}), 409, "changed")
    assert rivals == [] and scalar("SELECT state FROM commercial_contracts WHERE id=:value", c["id"]) == "active"
    # 3. create_annex race (same annex_number/request_key inserted by rival) -> 409
    ab = annex_body(title="Race annex")
    rivals.append(lambda: rival_write(bind, RAW_ANNEX, editor, tenant, cid=c["id"], num=1, key=ab["request_key"], fp=SPACES))
    refused(api.post(f"{root}/{c['id']}/annexes", headers=editor["headers"], json=ab), 409, "already recorded")
    assert rivals == [] and count("request_key", "commercial_annexes", ab["request_key"]) == 1
    # 4. sign_annex race (already signed by rival before flush) -> 409
    a2 = create(api, f"{root}/{c['id']}/annexes", editor, annex_body(title="Race sign annex"))
    rivals.append(lambda: rival_write(bind, RAW_SIGN_ANNEX, alice, tenant, aid=a2["id"]))
    refused(api.post(f"{root}/{c['id']}/annexes/{a2['id']}/sign", headers=alice["headers"], json={"digest": a2["digest"]}), 409, "changed")
    assert rivals == [] and scalar("SELECT state FROM commercial_annexes WHERE id=:value", a2["id"]) == "signed"


def test_blank_and_invalid_dates_refused_422(api, agency):
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + CONTRACTS, next(iter(a["clients"]))
    sow = signed_sow(api, base, editor, alice, client_a)
    assert api.post(root, headers=editor["headers"], json=contract_body(sow["id"], title="   ")).status_code == 422
    assert api.post(root, headers=editor["headers"], json=contract_body(sow["id"], terms_body=" \t ")).status_code == 422
    assert api.post(root, headers=editor["headers"], json=contract_body(sow["id"], effective_from="2026-12-20", effective_until="2026-12-10")).status_code == 422
    assert api.post(root, headers=editor["headers"], json=contract_body(sow["id"], effective_from="bad-date")).status_code == 422


class SameConnection:
    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_quotes_v3_line():
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert quotes_installed(owner)
            for stmt in ("DROP TABLE amc_acl.quote_versions", "DELETE FROM amc_acl.quote_versions WHERE version = 3", "INSERT INTO amc_acl.quote_versions VALUES (4)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(stmt))
                assert not quotes_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the quote module"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert quotes_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()

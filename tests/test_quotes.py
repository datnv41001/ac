"""Commercial quotes (AD-58, part one of AGY-03 beyond its acceptance signal): the service catalog, the quote with its priced
lines, the order of the client contact, and the statement of work a staff member writes from that order. Isolation between
tenants and between clients, the audit trail and the startup check are part of it. On PostgreSQL the tests run against the lab
database of the migration publisher (AMC_TEST_PG=1)."""
from contextlib import closing, contextmanager
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create, invite_member
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app import quotes
from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.quotes import POLICY, digest_of, shown, statement_scope
from app.security import sign_actor
from migrations.quotes_contract import quotes_installed

PATH = "/commercial"
RAW_ORDER = """INSERT INTO orders (id, tenant_id, quote_id, digest, po_reference, total_minor, currency, ordered_by, created_at)
            VALUES (:id, :tenant, :quote, :digest, NULL, 100, 'VND', :actor, CURRENT_TIMESTAMP)"""
RAW_LINE = """INSERT INTO quote_lines (id, tenant_id, quote_id, version, position, service_item_id, name, unit, unit_price_minor, quantity, amount_minor, created_at)
            VALUES (:id, :tenant, :quote, :version, 9, :item, 'Written outside the API', 'page', 100, 1, 100, CURRENT_TIMESTAMP)"""
TITLE, DECLINE, TOUCH_ORDER = ("UPDATE quotes SET title = 'Changed outside the API' WHERE id = :quote",
                               "UPDATE quotes SET state = 'declined', closed_at = CURRENT_TIMESTAMP WHERE id = :quote",
                               "UPDATE orders SET po_reference = 'x' WHERE quote_id = :quote")


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    from app.database import engine
    return engine


def staff(api, base, owner, label, role):
    """An account that accepted an invitation of the owner's tenant with an internal role."""
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def service(**changes):
    return {"name": "Landing page design", "description": "One page, two variants", "unit": "page", "unit_price_minor": 5000000, "currency": "VND",
            "request_key": uuid4().hex} | changes


def entry(**changes):
    """The body that changes a catalog entry: the same fields without the key of a request."""
    return {key: value for key, value in service(**changes).items() if key != "request_key"}


def catalog(api, base, owner):
    root = base + PATH + "/service-items"
    return tuple(create(api, root, owner, body)["id"] for body in (
        service(), service(name="Booking form", unit="form", unit_price_minor=3500000), service(name="Analytics audit", unit="audit", unit_price_minor=12000000)))


def quote_for(client_id, landing, form, **changes):
    """The body that writes a draft quote with two priced lines."""
    return {"client_id": client_id, "title": "Spring launch", "cover_note": "Two pages and a booking form", "currency": "VND",
            "lines": [{"service_item_id": landing, "quantity": 2}, {"service_item_id": form, "quantity": 1}], "request_key": uuid4().hex} | changes


def refused(response, status, word):
    assert response.status_code == status, (response.status_code, response.text)
    assert word in response.json()["detail"].lower(), response.json()["detail"]


def scalar(sql, value):
    """One value read outside the API: on PostgreSQL through the migration owner, whose read is not narrowed by a row policy
    (the API's own login sees no row without an actor); on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return monitor.execute(sql.replace(":value", "%s"), (value,)).fetchone()[0]
    with Session(bind) as db:
        return db.execute(text(sql), {"value": value}).scalar()


def count(column, table, value):
    return scalar(f"SELECT count(*) FROM {table} WHERE {column}=:value", value)


def audit_of(subject_id):
    """Every audit event about one subject as (event, actor), sorted. On PostgreSQL it is read through the migration owner,
    whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (subject_id,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == subject_id)))


def raw(bind, statement, who, tenant, quote, digest, actor):
    """The SQLSTATE of a raw statement outside the API, or None when the database accepted it (an update that reaches no row
    is accepted and changes nothing under row security)."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(statement), {"id": str(uuid4()), "tenant": tenant, "quote": quote, "digest": digest, "actor": actor})
            db.commit()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def state_of(quote_id):
    return scalar("SELECT state FROM quotes WHERE id=:value", quote_id)


def test_money_digest_and_scope_text_are_written_the_same_way_every_time():
    """Pure functions: the digest depends on every term of the quote and on nothing else; the scope text of the statement of work
    names the cover note, every line and the total."""
    assert POLICY == "commercial-quote-order/1" and (shown(13500000), shown(3), shown(0)) == ("135000.00", "0.03", "0.00")
    quote = {"tenant_id": "t", "client_id": "c", "title": "Spring launch", "cover_note": "Two pages", "currency": "VND"}
    lines = [{"position": 1, "name": "Landing page design", "unit": "page", "unit_price_minor": 5000000, "quantity": 2, "amount_minor": 10000000},
             {"position": 2, "name": "Booking form", "unit": "form", "unit_price_minor": 3500000, "quantity": 1, "amount_minor": 3500000}]
    digest = digest_of(quote, lines)
    assert len(digest) == 64 and digest == digest_of(quote, lines)
    moved = [dict(lines[0], quantity=3, amount_minor=15000000), lines[1]]
    variants = [dict(quote, cover_note="Three pages"), dict(quote, currency="USD"), dict(quote, client_id="d"), dict(quote, title="Autumn")]
    assert len({digest, *(digest_of(other, lines) for other in variants), digest_of(quote, moved), digest_of(quote, list(reversed(lines)))}) == 7
    scope = statement_scope(quote, lines, 13500000)
    assert "Two pages" in scope and "Landing page design" in scope and "Booking form" in scope and "135000.00 VND" in scope and "Spring launch" in scope


def test_a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order(api, agency):
    """The acceptance chain of part one: catalog → quote with priced lines → sent → the catalog price changes and the quote does
    not → the client contact orders by naming the digest → a staff member writes the statement of work from the order → the
    client signs it on the path of AD-07."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + PATH, next(iter(a["clients"]))
    landing, form, _ = catalog(api, base, owner)
    # 1. An editor writes a draft quote of two lines for one client; the server computes every amount and the total.
    body = quote_for(client_a, landing, form)
    draft = create(api, root + "/quotes", editor, body)
    url = root + "/quotes/" + draft["id"]
    assert (draft["state"], draft["client_id"], draft["author_id"], draft["line_version"], draft["currency"], draft["total_minor"], draft["total_amount"]) == (
        "draft", client_a, editor["id"], 1, "VND", 13500000, "135000.00")
    assert [(line["position"], line["name"], line["unit"], line["unit_price_minor"], line["quantity"], line["amount_minor"], line["service_item_id"]) for line in draft["lines"]] == [
        (1, "Landing page design", "page", 5000000, 2, 10000000, landing), (2, "Booking form", "form", 3500000, 1, 3500000, form)]
    assert draft["digest"] == digest_of({"tenant_id": owner["tenant"], "client_id": client_a, "title": "Spring launch", "cover_note": "Two pages and a booking form",
                                         "currency": "VND"}, draft["lines"])
    # The same request sent again gives the same quote; the same key with other lines is a conflict.
    again = api.post(root + "/quotes", headers=editor["headers"], json=body)
    assert again.status_code == 201 and again.json()["id"] == draft["id"]
    refused(api.post(root + "/quotes", headers=editor["headers"], json=body | {"title": "Another quote"}), 409, "request key")
    # 2. A draft is edited against the digest that was read: the lines become a new version and the digest changes; a stale digest is refused.
    edit = {"base_digest": draft["digest"], "title": "Spring launch", "cover_note": "Three pages and a booking form", "currency": "VND",
            "lines": [{"service_item_id": landing, "quantity": 3}, {"service_item_id": form, "quantity": 1}]}
    edited = api.put(url, headers=editor["headers"], json=edit)
    assert edited.status_code == 200, edited.text
    assert (edited.json()["line_version"], edited.json()["total_minor"], len(edited.json()["lines"]), edited.json()["lines"][0]["quantity"]) == (2, 18500000, 2, 3)
    assert edited.json()["digest"] != draft["digest"]
    refused(api.put(url, headers=editor["headers"], json=edit), 409, "digest")
    sent = api.post(url + "/send", headers=editor["headers"])
    assert sent.status_code == 200, sent.text
    assert (sent.json()["state"], sent.json()["digest"], sent.json()["sent_at"] is not None) == ("sent", edited.json()["digest"], True)
    # A sent quote is not edited or sent again.
    refused(api.put(url, headers=editor["headers"], json=edit | {"base_digest": sent.json()["digest"]}), 409, "draft")
    refused(api.post(url + "/send", headers=editor["headers"]), 409, "draft")
    # 3. The catalog price changes: the sent quote keeps the price it was sent with.
    repriced = api.put(root + "/service-items/" + landing, headers=owner["headers"], json=entry(unit_price_minor=6000000))
    assert repriced.status_code == 200 and repriced.json()["unit_price_minor"] == 6000000
    kept = api.get(url, headers=alice["headers"]).json()
    assert (kept["digest"], kept["lines"][0]["unit_price_minor"], kept["total_minor"], kept["line_version"]) == (sent.json()["digest"], 5000000, 18500000, 2)
    # 4. The client contact reads the quote, and only the quote: no catalog for a client contact.
    assert api.get(root + "/service-items", headers=alice["headers"]).status_code == 404
    # 5. The contact orders by naming the digest, with the number of their purchase order; the same order again gives the same record.
    order = {"digest": kept["digest"], "po_reference": "PO-2026-042"}
    placed = api.post(url + "/orders", headers=alice["headers"], json=order)
    assert placed.status_code == 201, placed.text
    first = placed.json()
    assert (first["quote_id"], first["digest"], first["po_reference"], first["total_minor"], first["currency"], first["ordered_by"], first["sow_id"]) == (
        draft["id"], kept["digest"], "PO-2026-042", 18500000, "VND", alice["id"], None)
    twice = api.post(url + "/orders", headers=alice["headers"], json=order)
    assert twice.status_code == 200 and twice.json()["id"] == first["id"]
    assert api.get(url, headers=alice["headers"]).json()["state"] == "ordered"
    refused(api.post(url + "/orders", headers=alice["headers"], json=order | {"digest": uuid4().hex + uuid4().hex}), 409, "digest")
    # 6. A staff member writes the statement of work from the order; sending it again gives the same statement of work.
    statement = api.post(root + "/orders/" + first["id"] + "/statement", headers=editor["headers"])
    assert statement.status_code == 201, statement.text
    sow = statement.json()
    assert (sow["client_id"], sow["current_revision"], sow["author_id"], sow["effective"], sow["policy"]) == (client_a, 1, editor["id"], False, "sow-revision-signoff/1")
    assert (sow["revisions"][0]["price_amount"], sow["revisions"][0]["currency"], sow["revisions"][0]["reason"]) == ("185000.00", "VND", None)
    assert sow["revisions"][0]["scope"] == statement_scope({"title": "Spring launch", "cover_note": "Three pages and a booking form", "currency": "VND"}, kept["lines"], 18500000)
    repeated = api.post(root + "/orders/" + first["id"] + "/statement", headers=owner["headers"])
    assert repeated.status_code == 200 and repeated.json()["id"] == sow["id"]
    assert count("request_key", "sow_documents", "order:" + first["id"]) == 1
    # 7. The order names its statement of work, and the client signs it on the path of AD-07.
    seen = api.get(url, headers=alice["headers"]).json()
    assert (seen["order_id"], seen["sow_id"], seen["state"]) == (first["id"], sow["id"], "ordered")
    signed = api.post(root + "/sows/" + sow["id"] + "/signoffs", headers=alice["headers"], json={"revision": 1, "digest": sow["revisions"][0]["digest"]})
    assert signed.status_code == 201 and signed.json()["effective"] is True, signed.text


def test_only_this_tenant_and_this_client_see_change_send_or_order_a_quote(api, agency):
    """Isolation: another tenant and the contact of another client are refused everywhere, twice, as for ids that exist nowhere,
    and nothing is recorded; the client contact reads, declines and orders nothing but the sent quotes of their own client."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    root, client_a, client_b = base + PATH, next(iter(a["clients"])), next(iter(b["clients"]))
    landing, form, _ = catalog(api, base, owner)
    mine = create(api, root + "/quotes", editor, quote_for(client_a, landing, form))
    theirs = create(api, root + "/quotes", owner, quote_for(client_b, landing, form, title="Autumn campaign"))
    for quote in (mine, theirs):
        assert api.post(root + "/quotes/" + quote["id"] + "/send", headers=editor["headers"]).status_code == 200
    url = root + "/quotes/" + mine["id"]
    edit = {"base_digest": mine["digest"], "title": "Spring launch", "cover_note": "", "currency": "VND", "lines": quote_for(client_a, landing, form)["lines"]}
    order = {"digest": mine["digest"], "po_reference": "PO-1"}
    # Another tenant: every read and write is refused twice and nothing is recorded, in the tenant of the quote and in their own.
    for _ in range(2):
        outside = stranger["headers"]
        assert api.get(url, headers=outside).status_code == 404
        assert api.get(root + "/quotes", headers=outside).status_code == 404
        assert api.get(root + "/service-items", headers=outside).status_code == 404
        assert api.put(url, headers=outside, json=edit).status_code == 404
        assert api.post(url + "/send", headers=outside).status_code == 404
        assert api.post(url + "/withdraw", headers=outside).status_code == 404
        assert api.post(url + "/decline", headers=outside).status_code == 404
        assert api.post(url + "/orders", headers=outside, json=order).status_code == 404
        assert api.post(root + "/quotes/" + mine["id"] + "/statement", headers=outside).status_code == 404
        assert api.put(root + "/service-items/" + landing, headers=outside, json=entry()).status_code == 404
        assert api.post(root + "/service-items", headers=outside, json=service()).status_code == 404
        assert api.post(root + "/quotes", headers=outside, json=quote_for(client_a, landing, form)).status_code == 404
        assert api.post(other + "/quotes", headers=outside, json=quote_for(client_a, landing, form)).status_code == 404
        assert api.post(other + "/quotes", headers=outside, json=quote_for(client_b, landing, form)).status_code == 404
    assert api.get(other + "/quotes", headers=stranger["headers"]).json() == []
    assert api.get(other + "/service-items", headers=stranger["headers"]).json() == []
    # The contact of the other client in the same tenant: not in the list, not readable, and ids of the first client are refused.
    assert api.get(url, headers=bob["headers"]).status_code == 404
    assert [item["id"] for item in api.get(root + "/quotes", headers=bob["headers"]).json()] == [theirs["id"]]
    assert api.post(url + "/decline", headers=bob["headers"]).status_code == 404
    assert api.post(url + "/orders", headers=bob["headers"], json=order).status_code == 404
    # A client contact writes no quote and reads no catalog; a viewer writes nothing; staff neither order nor decline.
    for member in (alice, bob, viewer):
        assert api.post(root + "/quotes", headers=member["headers"], json=quote_for(client_a, landing, form)).status_code == 404
        assert api.post(url + "/send", headers=member["headers"]).status_code == 404
        assert api.put(url, headers=member["headers"], json=edit).status_code == 404
    for member in (alice, bob):
        assert api.get(root + "/service-items", headers=member["headers"]).status_code == 404
        assert api.post(root + "/service-items", headers=member["headers"], json=service()).status_code == 404
    for member in (owner, editor):
        refused(api.post(url + "/orders", headers=member["headers"], json=order), 403, "contact")
        refused(api.post(url + "/decline", headers=member["headers"]), 403, "contact")
    # A catalog entry of another tenant named in the body is refused and nothing is recorded.
    foreign = create(api, "/api/tenants/" + stranger["tenant"] + "/commercial/service-items", stranger, service())["id"]
    refused(api.post(root + "/quotes", headers=owner["headers"], json=quote_for(client_a, foreign, form)), 422, "catalog")
    assert len(api.get(root + "/quotes", headers=owner["headers"]).json()) == 2
    # Bodies that cannot be money: a price that is not positive, a currency that is not three capital letters, a quantity below
    # one, and a line of another currency than the quote.
    assert api.post(root + "/service-items", headers=owner["headers"], json=service(unit_price_minor=0)).status_code == 422
    assert api.post(root + "/service-items", headers=owner["headers"], json=service(currency="vnd")).status_code == 422
    assert api.post(root + "/quotes", headers=owner["headers"], json=quote_for(client_a, landing, form) | {"currency": "USD"}).status_code == 422
    assert api.post(root + "/quotes", headers=owner["headers"], json=quote_for(client_a, landing, form) | {"lines": [{"service_item_id": landing, "quantity": 0}]}).status_code == 422
    # A quote of one line cannot be sent; a draft withdrawn before sending stays hidden (404), while a declined quote refuses an order (409).
    single = create(api, root + "/quotes", owner, quote_for(client_a, landing, form) | {"lines": [{"service_item_id": landing, "quantity": 1}]})
    one = root + "/quotes/" + single["id"]
    refused(api.post(one + "/send", headers=owner["headers"]), 422, "two lines")
    assert api.post(one + "/withdraw", headers=owner["headers"]).status_code == 200
    assert api.get(one, headers=alice["headers"]).status_code == 404
    assert api.post(one + "/orders", headers=alice["headers"], json={"digest": single["digest"]}).status_code == 404
    declined = create(api, root + "/quotes", owner, quote_for(client_b, landing, form, title="Winter campaign"))
    two = root + "/quotes/" + declined["id"]
    assert api.post(two + "/send", headers=owner["headers"]).status_code == 200
    assert api.post(two + "/decline", headers=bob["headers"]).status_code == 200
    refused(api.post(two + "/decline", headers=bob["headers"]), 409, "sent")
    refused(api.post(two + "/withdraw", headers=owner["headers"]), 409, "draft")
    refused(api.post(two + "/orders", headers=bob["headers"], json={"digest": declined["digest"]}), 409, "sent")
    # Nothing was recorded against the first quote: it is still sent, with one version of its lines and no order.
    assert (state_of(mine["id"]), count("quote_id", "orders", mine["id"]), count("quote_id", "quote_lines", mine["id"])) == ("sent", 0, 2)
    # The control: the contact of the client orders their own sent quote.
    assert api.post(url + "/orders", headers=alice["headers"], json=order).status_code == 201
    assert count("quote_id", "orders", mine["id"]) == 1
    if bind_of().dialect.name == "sqlite":
        # SQLite has no row policies and no actor: its triggers keep the rules that need neither. A line of a version that is
        # not the current one, a change of a sent quote and any change of an order are refused outside the API.
        with Session(bind_of()) as db:
            for statement, values, message in ((RAW_LINE, {"version": 7, "item": landing}, "version"), (TITLE, {"quote": mine["id"]}, "draft"),
                                               (TOUCH_ORDER, {"quote": mine["id"]}, "append-only")):
                values = {"id": str(uuid4()), "tenant": owner["tenant"], "quote": mine["id"]} | values
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), values)
                db.rollback()
        return
    # Outside the API (row policies exist on PostgreSQL only): an order written raw is refused for another tenant, for the
    # contact of another client, for staff, for another digest and for a quote that already carries its order (unique key of the
    # quote); the same statement inside the signer's own scope is accepted on a second sent quote of their client.
    bind = bind_of()
    open_quote = create(api, root + "/quotes", editor, quote_for(client_a, landing, form, title="Summer campaign"))
    assert api.post(root + "/quotes/" + open_quote["id"] + "/send", headers=editor["headers"]).status_code == 200
    digest = open_quote["digest"]
    assert raw(bind, RAW_ORDER, stranger, owner["tenant"], open_quote["id"], digest, stranger["id"]) == "42501"
    assert raw(bind, RAW_ORDER, bob, owner["tenant"], open_quote["id"], digest, bob["id"]) == "42501"
    assert raw(bind, RAW_ORDER, editor, owner["tenant"], open_quote["id"], digest, editor["id"]) == "42501"
    assert raw(bind, RAW_ORDER, alice, owner["tenant"], open_quote["id"], uuid4().hex + uuid4().hex, alice["id"]) == "42501"
    assert raw(bind, RAW_ORDER, alice, owner["tenant"], single["id"], single["digest"], alice["id"]) == "42501"
    assert raw(bind, RAW_ORDER, alice, owner["tenant"], open_quote["id"], digest, alice["id"]) is None
    assert count("quote_id", "orders", open_quote["id"]) == 1
    # A raw change of a sent quote is refused for staff even where the policy lets staff write; the contact of another client
    # reaches no row and changes nothing; a second decline of the same quote is refused; an illegal state reversal (ordered -> draft)
    # hits wanted='nobody' and is refused (42501); an order takes no change at all.
    assert raw(bind, TITLE, editor, owner["tenant"], mine["id"], mine["digest"], editor["id"]) == "55000"
    assert raw(bind, "UPDATE quotes SET state='draft', updated_at=now() WHERE id=:quote", editor, owner["tenant"], mine["id"], mine["digest"], editor["id"]) == "42501"
    assert state_of(mine["id"]) == "ordered"
    assert raw(bind, DECLINE, bob, owner["tenant"], open_quote["id"], digest, bob["id"]) is None and state_of(open_quote["id"]) == "sent"
    assert raw(bind, DECLINE, bob, owner["tenant"], theirs["id"], theirs["digest"], bob["id"]) is None and state_of(theirs["id"]) == "declined"
    assert raw(bind, DECLINE, bob, owner["tenant"], theirs["id"], theirs["digest"], bob["id"]) == "55000"
    assert raw(bind, TOUCH_ORDER, editor, owner["tenant"], mine["id"], mine["digest"], editor["id"]) == "42501"
    with Session(bind) as db:
        set_context(db, actor=alice["id"], tenant=owner["tenant"])
        sign_actor(db, alice["id"])
        assert db.execute(text("SELECT count(*) FROM service_items")).scalar() == 0
        # The first client's contact sees only the two quotes that were sent (the two ordered ones); the never-sent withdrawn draft stays hidden.
        assert db.execute(text("SELECT count(*) FROM quotes")).scalar() == 2


def test_every_staff_write_leaves_one_audit_event_and_a_client_order_leaves_none(api, agency):
    """Each write by a staff member leaves one audit event that names the subject and the actor. The order and the decline of a
    client contact leave none: the audit trail takes staff roles only, and the order stands in its own table."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + PATH, next(iter(a["clients"]))
    landing, form, _ = catalog(api, base, owner)
    assert audit_of(landing) == [("commercial.service_created", owner["id"])]
    mine = create(api, root + "/quotes", editor, quote_for(client_a, landing, form))
    url = root + "/quotes/" + mine["id"]
    assert audit_of(mine["id"]) == [("commercial.quote_created", editor["id"])]
    changed = api.put(url, headers=owner["headers"], json={"base_digest": mine["digest"], "title": "Spring launch", "cover_note": "Two pages", "currency": "VND",
                                                           "lines": quote_for(client_a, landing, form)["lines"]})
    assert changed.status_code == 200, changed.text
    assert api.post(url + "/send", headers=editor["headers"]).status_code == 200
    assert audit_of(mine["id"]) == [("commercial.quote_changed", owner["id"]), ("commercial.quote_created", editor["id"]), ("commercial.quote_sent", editor["id"])]
    placed = api.post(url + "/orders", headers=alice["headers"], json={"digest": changed.json()["digest"]})
    assert placed.status_code == 201, placed.text
    assert audit_of(mine["id"]) == [("commercial.quote_changed", owner["id"]), ("commercial.quote_created", editor["id"]), ("commercial.quote_sent", editor["id"])]
    assert audit_of(placed.json()["id"]) == []
    statement = api.post(root + "/orders/" + placed.json()["id"] + "/statement", headers=editor["headers"])
    assert statement.status_code == 201, statement.text
    assert audit_of(placed.json()["id"]) == [("commercial.order_statement", editor["id"])] and audit_of(statement.json()["id"]) == [("commercial.sow_created", editor["id"])]
    second = create(api, root + "/quotes", editor, quote_for(client_a, landing, form, title="Autumn campaign"))
    assert api.post(root + "/quotes/" + second["id"] + "/withdraw", headers=owner["headers"]).status_code == 200
    assert audit_of(second["id"]) == [("commercial.quote_created", editor["id"]), ("commercial.quote_withdrawn", owner["id"])]


RAW_SERVICE = """INSERT INTO service_items (id, tenant_id, name, description, unit, unit_price_minor, currency, active, author_id, request_key, request_digest, created_at, updated_at)
                 VALUES (:id, :tenant, 'Written outside the API', 'rival', 'page', 100, 'VND', true, :actor, :key, :fingerprint, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"""
RAW_QUOTE = """INSERT INTO quotes (id, tenant_id, client_id, title, cover_note, currency, state, line_version, total_minor, digest, author_id, request_key, request_digest,
                                 created_at, updated_at)
               VALUES (:id, :tenant, :client, 'Written outside the API', 'rival', 'VND', 'draft', 1, 100, :fingerprint, :actor, :key, :fingerprint, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"""
SPACES = "0" * 64


def rival_write(bind, statement, who, tenant, **values):
    """A write outside the API, in the name of `who`, through another connection, committed before the request goes on."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        db.execute(text(statement), {"id": str(uuid4()), "tenant": tenant, "actor": who["id"], **values})
        db.commit()


def test_a_rival_write_between_the_read_and_the_write_is_answered_409_and_keeps_nothing(api, agency, monkeypatch):
    """Every write path that can lose a race answers 409 and keeps nothing of the losing request. The rival is written by another
    connection between the lookup and the write of the request (the clock is read exactly there): a catalog entry and a quote that
    carry the same request key, an order on the same quote, a decline that comes first. The change of a catalog entry has no rival
    that reaches its branch (the request model already asks for all the table checks), so that one branch is forced by a single
    database failure injected at the flush."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a, tenant = base + PATH, next(iter(a["clients"])), owner["tenant"]
    landing, form, _ = catalog(api, base, owner)
    bind = bind_of()
    real_clock, rivals = quotes.clock, []

    def clock_with_rival(db):
        answer = real_clock(db)
        if rivals:
            rivals.pop()()
        return answer

    monkeypatch.setattr(quotes, "clock", clock_with_rival)
    # the catalog: the same request key arrives twice at once; the first one is the entry
    body = service(name="Copywriting")
    rivals.append(lambda: rival_write(bind, RAW_SERVICE, owner, tenant, key=body["request_key"], fingerprint=SPACES))
    refused(api.post(root + "/service-items", headers=owner["headers"], json=body), 409, "already recorded")
    assert rivals == [] and count("request_key", "service_items", body["request_key"]) == 1
    kept = scalar("SELECT id FROM service_items WHERE request_key=:value", body["request_key"])
    assert scalar("SELECT name FROM service_items WHERE id=:value", kept) == "Written outside the API" and audit_of(kept) == []
    # the quote: the same request key arrives twice at once; the first one is the quote
    body = quote_for(client_a, landing, form)
    rivals.append(lambda: rival_write(bind, RAW_QUOTE, editor, tenant, client=client_a, key=body["request_key"], fingerprint=SPACES))
    refused(api.post(root + "/quotes", headers=editor["headers"], json=body), 409, "already recorded")
    assert rivals == [] and count("request_key", "quotes", body["request_key"]) == 1
    kept = scalar("SELECT id FROM quotes WHERE request_key=:value", body["request_key"])
    assert scalar("SELECT title FROM quotes WHERE id=:value", kept) == "Written outside the API" and audit_of(kept) == [] and count("quote_id", "quote_lines", kept) == 0
    # the order: another order reaches the sent quote first
    mine = create(api, root + "/quotes", editor, quote_for(client_a, landing, form))
    sent = api.post(root + "/quotes/" + mine["id"] + "/send", headers=editor["headers"]).json()
    rivals.append(lambda: rival_write(bind, RAW_ORDER, alice, tenant, quote=mine["id"], digest=sent["digest"]))
    refused(api.post(root + "/quotes/" + mine["id"] + "/orders", headers=alice["headers"], json={"digest": sent["digest"]}), 409, "already carries its order")
    assert rivals == [] and count("quote_id", "orders", mine["id"]) == 1 and state_of(mine["id"]) == "sent"
    assert audit_of(scalar("SELECT id FROM orders WHERE quote_id=:value", mine["id"])) == []
    # the decline: the quote was declined by a request that came first
    second = create(api, root + "/quotes", editor, quote_for(client_a, landing, form))
    api.post(root + "/quotes/" + second["id"] + "/send", headers=editor["headers"])
    rivals.append(lambda: rival_write(bind, DECLINE, alice, tenant, quote=second["id"]))
    refused(api.post(root + "/quotes/" + second["id"] + "/decline", headers=alice["headers"]), 409, "read it again")
    assert rivals == [] and state_of(second["id"]) == "declined"
    # the catalog entry: one database failure injected at the flush
    armed = []

    def fail_once(session, flush_context, instances):
        if armed:
            armed.pop()
            raise DBAPIError("UPDATE service_items", {}, RuntimeError("injected: the database refused the change"))

    event.listen(Session, "before_flush", fail_once)
    try:
        armed.append(True)
        response = api.put(root + "/service-items/" + landing, headers=owner["headers"], json=entry(name="Renamed"))
    finally:
        event.remove(Session, "before_flush", fail_once)
    refused(response, 422, "cannot be changed")
    assert armed == [] and scalar("SELECT name FROM service_items WHERE id=:value", landing) == "Landing page design"


def test_a_value_of_spaces_alone_is_an_invalid_body(api, agency):
    """The request models ask for as much as the database checks: a name, a unit, a title or an order reference made of spaces
    alone is refused as an invalid body (422) before the database sees it, and nothing changes."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + PATH, next(iter(a["clients"]))
    landing, form, _ = catalog(api, base, owner)

    def invalid(response, field):
        assert response.status_code == 422, (response.status_code, response.text)
        assert field in response.text, response.text

    invalid(api.post(root + "/service-items", headers=owner["headers"], json=service(name="   ")), "name")
    invalid(api.post(root + "/service-items", headers=owner["headers"], json=service(unit="\t")), "unit")
    invalid(api.put(root + "/service-items/" + landing, headers=owner["headers"], json=entry(name=" ")), "name")
    invalid(api.post(root + "/quotes", headers=editor["headers"], json=quote_for(client_a, landing, form, title="  ")), "title")
    mine = create(api, root + "/quotes", editor, quote_for(client_a, landing, form))
    invalid(api.put(root + "/quotes/" + mine["id"], headers=owner["headers"],
                    json={"base_digest": mine["digest"], "title": " ", "cover_note": "Two pages", "currency": "VND", "lines": quote_for(client_a, landing, form)["lines"]}), "title")
    sent = api.post(root + "/quotes/" + mine["id"] + "/send", headers=editor["headers"]).json()
    invalid(api.post(root + "/quotes/" + mine["id"] + "/orders", headers=alice["headers"], json={"digest": sent["digest"], "po_reference": "   "}), "po_reference")
    assert count("quote_id", "orders", mine["id"]) == 0 and state_of(mine["id"]) == "sent" and scalar("SELECT title FROM quotes WHERE id=:value", mine["id"]) == "Spring launch"
    assert scalar("SELECT name FROM service_items WHERE id=:value", landing) == "Landing page design" and count("name", "service_items", "   ") == 0


def test_a_draft_withdrawn_before_sending_stays_hidden_from_the_client_while_a_sent_one_stays_visible(api, agency):
    """A draft quote withdrawn before it was ever sent (sent_at IS NULL) is internal work and must not appear to the client
    contact in the API or through raw SQL under RLS; a quote that was sent first and later withdrawn stays visible so the
    client sees it was withdrawn, and still refuses an order (409)."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    root, client_a = base + PATH, next(iter(a["clients"]))
    landing, form, _ = catalog(api, base, owner)
    never_sent = create(api, root + "/quotes", editor, quote_for(client_a, landing, form, title="Internal withdrawn draft"))
    assert api.post(root + "/quotes/" + never_sent["id"] + "/withdraw", headers=editor["headers"]).status_code == 200
    sent_then_withdrawn = create(api, root + "/quotes", editor, quote_for(client_a, landing, form, title="Sent then withdrawn"))
    assert api.post(root + "/quotes/" + sent_then_withdrawn["id"] + "/send", headers=editor["headers"]).status_code == 200
    assert api.post(root + "/quotes/" + sent_then_withdrawn["id"] + "/withdraw", headers=editor["headers"]).status_code == 200
    # Client contact sees only the quote that was actually sent, never the withdrawn draft.
    seen = [item["id"] for item in api.get(root + "/quotes", headers=alice["headers"]).json()]
    assert seen == [sent_then_withdrawn["id"]], seen
    assert api.get(root + "/quotes/" + never_sent["id"], headers=alice["headers"]).status_code == 404
    assert api.post(root + "/quotes/" + never_sent["id"] + "/orders", headers=alice["headers"], json={"digest": never_sent["digest"]}).status_code == 404
    assert api.get(root + "/quotes/" + sent_then_withdrawn["id"], headers=alice["headers"]).status_code == 200
    refused(api.post(root + "/quotes/" + sent_then_withdrawn["id"] + "/orders", headers=alice["headers"], json={"digest": sent_then_withdrawn["digest"]}), 409, "sent")
    # Staff still see both withdrawn quotes.
    assert {item["id"] for item in api.get(root + "/quotes", headers=editor["headers"]).json()} == {never_sent["id"], sent_then_withdrawn["id"]}
    if bind_of().dialect.name == "postgresql":
        with Session(bind_of()) as db:
            set_context(db, actor=alice["id"], tenant=owner["tenant"])
            sign_actor(db, alice["id"])
            assert list(db.scalars(text("SELECT id FROM quotes ORDER BY id"))) == [sent_then_withdrawn["id"]]
            assert db.execute(text("SELECT count(*) FROM quote_lines WHERE quote_id = :q"), {"q": never_sent["id"]}).scalar() == 0


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_quotes_line():
    """With the quote line installed whole the API starts; without its version table, or with another version, the same startup
    check refuses. Each partial state exists only inside one transaction of the migration owner, which is rolled back."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert quotes_installed(owner)
            for statement in ("DROP TABLE amc_acl.quote_versions", "DELETE FROM amc_acl.quote_versions WHERE version = 4", "INSERT INTO amc_acl.quote_versions VALUES (5)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not quotes_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the quote module"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert quotes_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()

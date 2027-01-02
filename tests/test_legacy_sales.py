"""A1b. New commands require a document. Historical receipts still replay and settle."""
from uuid import uuid4

from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from sales_order_fixtures import ApprovedOrders, legacy_order, quote_facts
from test_claim_desk import reader
from test_period_report import approved
from test_sales_journey_reliability import grant, instant, transition

LABEL = "Ghi theo lối cũ, không có văn bản báo giá"


def assert_old_step_denied_by_procedure(owner, plan, rid, step):
    """An authenticated Sales actor cannot submit the old event directly to the PostgreSQL desk."""
    from contextlib import contextmanager

    import pytest
    from fastapi.security import HTTPAuthorizationCredentials
    from sqlalchemy.exc import DBAPIError

    from app.campaign_role_desk import Desk, OP
    from app.database import get_db
    from app.knowledge_store import canonical, digest, stamp
    from app.main import app
    from app.security import current_user

    if get_db in app.dependency_overrides:  # SQLite has no stored procedure.
        return
    token = HTTPAuthorizationCredentials(scheme="Bearer", credentials=owner["headers"]["Authorization"].split(" ", 1)[1])
    with contextmanager(get_db)() as db:
        desk = Desk(db, current_user(token, db), owner["tenant"], plan["campaign_id"], "sales_recipient", write=True)
        state = desk.inspect()
        prior = next(x["value"] for x in state["items"] if x["entity"] == "leads" and x["value"]["id"] == rid)
        now = stamp(desk.store.now())
        milestone = {"quote": "quoted", "order": "ordered"}[step]
        value = prior | {"state": milestone, milestone: True, "revision": prior["revision"] + 1, "last_event_at": now}
        event = dict(id=str(uuid4()), campaign_id=desk.cid, actor=desk.actor, plan_id=plan["id"], entity="leads", entity_id=rid,
                     desk_role=desk.role, kind="sales", step=step, sequence=state["sequence"], recorded_at=now, value=value,
                     origin="manual", intake_writer="business-intake/1")
        with pytest.raises(DBAPIError) as error:
            desk.append(prior["revision"], OP, event, "desk:" + digest(canonical([desk.cid, uuid4().hex])), digest(canonical(event)))
        assert error.value.orig.sqlstate == "42501"
        db.rollback()


def test_historical_orders_and_quotes_survive_the_document_requirement(api, agency):
    owner, _, ((buyer, scope), _) = agency
    root, plan = approved(api, owner, buyer, scope, CASES[0], fact_list=quote_facts(CASES[0]))
    desk = root + "/business-desk"
    admin, manager, operator = (reader(api, owner, role) for role in ("admin", "viewer", "viewer"))
    grant(api, desk, owner, manager, "business_owner")
    grant(api, desk, owner, operator, "marketing_operator")

    def send(body, actor=owner):
        return api.post(root + "/sandbox/commands", headers=actor["headers"], json=body)

    def sales(rid, step, revision, **fields):
        return transition(plan["id"], rid, step, revision, **fields)

    def inbox(actor, role):
        return accepted(api.get(f"{desk}/{role}/inbox", headers=actor["headers"]))

    def next_action(actor, role, rid):
        return next(row["next_step"] for row in inbox(actor, role)["coordination"]["entries"] if row["rfq_id"] == rid)

    def snapshot():
        view = accepted(api.get(root + "/sandbox", headers=owner["headers"]))
        return {r["id"]: r for r in view["leads"]}, view["report"]

    def counters():
        _, report = snapshot()
        return report["quotations_without_document"], report["orders_without_document"], report["confirmed_revenue_vnd"]

    # Prepare three independent historical cases: quoted only, ordered, and an order to cancel.
    quoted, ordered, cancelled = "old-quote", "old-order", "old-cancel"
    for rid in (quoted, ordered, cancelled):
        at = instant()
        accepted(send(dict(kind="rfq", request_id=uuid4().hex, plan_id=plan["id"], rfq_id=rid, product_id=plan["product_id"],
                           unit=plan["selling_unit"], quantity="5", location="Kho thử nghiệm", required_date=at[:10],
                           contact_purpose="quote_request", occurred_at=at)))
        accepted(send(sales(rid, "assign", 1, assignee_id=owner["id"])))
        accepted(send(sales(rid, "accept", 2, reason="Đủ thông tin báo giá.")))
    assert counters() == (0, 0, 0)
    old = legacy_order(owner, plan, ordered, instant())
    legacy_order(owner, plan, cancelled, instant())
    assert send(sales(quoted, "quote", 3)).status_code == 409
    assert next_action(manager, "business_owner", quoted) == "check_access"
    orders = ApprovedOrders(api, root, owner, plan, reviewer=admin)
    decisions = desk + "/sales_recipient/decisions"
    assert_old_step_denied_by_procedure(owner, plan, quoted, "quote")
    assert api.post(decisions, headers=owner["headers"], json=sales(quoted, "quote", 3)).status_code == 409
    legacy_order(owner, plan, quoted, instant(), through="quote")
    assert_old_step_denied_by_procedure(owner, plan, quoted, "order")
    assert send(sales(quoted, "order", 4)).status_code == 409
    assert api.post(decisions, headers=owner["headers"], json=sales(quoted, "order", 4)).status_code == 409
    assert next_action(owner, "sales_recipient", quoted) == "draft_quote"
    assert counters() == (3, 2, 0)
    rows, _ = snapshot()
    assert {r["legacy_label"] for r in rows.values()} == {LABEL}
    for actor, role in ((owner, "sales_recipient"), (manager, "business_owner"), (operator, "marketing_operator")):
        leads = {i["value"]["id"]: i["value"] for i in inbox(actor, role)["items"] if i["entity"] == "leads"}
        assert leads[quoted].get("legacy_label") == (None if actor is operator else LABEL)

    # A campaign grant does not confer the administrator's right to settle undocumented revenue.
    confirm = sales(ordered, "confirm", 5, amount_vnd=500_000)
    assert send(confirm).status_code == 409
    assert send(confirm | {"reason": "Đã đối chiếu."}, manager).status_code == 404
    accepted(send(confirm | {"reason": "Đã đối chiếu."}, admin))
    assert counters() == (3, 2, 500_000)
    cancel = sales(cancelled, "cancel", 5)
    assert send(cancel).status_code == 409
    accepted(send(cancel | {"reason": "Khách hủy đơn cũ."}))
    assert counters() == (3, 2, 500_000)

    # Projection labels are never written back into an old response, even after subsequent changes.
    for body, receipt in old.values():
        assert "legacy_label" not in receipt["value"]
        assert accepted(send(body)) == receipt
        assert send(body | {"request_id": uuid4().hex}).status_code == 409
    assert counters() == (3, 2, 500_000)

    orders.win(quoted, 300_000, instant(), revision=4)
    accepted(send(sales(quoted, "confirm", 7, amount_vnd=300_000)))
    assert "legacy_label" not in snapshot()[0][quoted]
    assert counters() == (2, 2, 800_000)
    accepted(send(sales(ordered, "refund", 6, amount_vnd=50_000, reason="Hoàn một phần.")))
    accepted(send(sales(ordered, "correct", 7, amount_vnd=450_000, reason="Đối chiếu lại đơn cũ.")))
    assert counters() == (2, 2, 700_000)
    accepted(send(sales(ordered, "cancel", 8, reason="Hủy phần còn lại của đơn cũ.")))
    assert counters() == (2, 2, 300_000)

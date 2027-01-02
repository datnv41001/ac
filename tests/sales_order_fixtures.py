"""Exercise new orders through the Sales API. Preserve pre-quotation fixtures for historical corrections."""
from contextlib import contextmanager
from uuid import uuid4

from fastapi.security import HTTPAuthorizationCredentials

from app.campaign_operations import append, entries, state_of
from app.campaign_operations_contracts import Sales
from app.campaign_planner import campaign_store
from app.database import get_db
from app.knowledge_store import canonical, digest, parse_time, stamp
from app.main import app
from app.security import current_user
from campaign_planner_fixtures import facts
from knowledge_fixtures import accepted
from test_claim_desk import reader


def quote_facts(case):
    return [*facts(case), {"category": "availability", "wording": "available", "qualifiers": []}]


class ApprovedOrders:
    """One pair of independent campaign grants. The caller assigns and accepts each RFQ first."""

    def __init__(self, api, root, owner, plan, seller=None, reviewer=None):
        self.api, self.desk, self.plan = api, root + "/business-desk", plan
        self.seller = seller or owner
        self.reviewer = reviewer or (reader(api, owner, "admin") if self.seller["id"] == owner["id"] else owner)
        assert self.seller["id"] != self.reviewer["id"]
        for actor, role in ((self.seller, "sales_recipient"), (self.reviewer, "business_owner")):
            accepted(api.post(self.desk + "/grants", headers=owner["headers"], json={
                "key": uuid4().hex, "subject": actor["id"], "role": role, "expected_revision": 0, "enabled": True}))

    def win(self, rid, amount, at, revision=3):
        def post(actor, role, step, offset, **fields):
            body = dict(request_id=uuid4().hex, plan_id=self.plan["id"], rfq_id=rid, expected_revision=revision + offset,
                        kind="quotation", step=step, occurred_at=at, **fields)
            return accepted(self.api.post(f"{self.desk}/{role}/decisions", headers=actor["headers"], json=body))

        consent = dict(channel="phone", version="v1", given_at=at, evidence="Khách đồng ý nhận giá theo yêu cầu này.")
        draft = post(self.seller, "sales_recipient", "draft", 0, manual_consent=consent, amount_vnd=amount)
        version = draft["value"]["opportunity"]["versions"][-1]
        assert version["terms"]["ready"], version["terms"]["missing"]
        assert version["amount_vnd"] == amount
        post(self.reviewer, "business_owner", "approve", 1, quote_digest=version["digest"])
        won = post(self.seller, "sales_recipient", "win", 2, quote_digest=version["digest"], reason="Khách đặt đúng giá đã duyệt.")
        assert won["value"]["opportunity"]["order_amount_vnd"] == amount
        return won


def legacy_order(owner, plan, rid, at, revision=3, *, actor=None, through="order"):
    """Append synthetic pre-upgrade snapshots to the test journal without modifying prior rows.

    Use only for testing legacy replay or adjustment of amounts that have no signed quotation.
    The current authenticated sandbox still records the assignment, acceptance and settlement.
    """
    assert through in ("quote", "order")
    actor = actor or owner
    token = HTTPAuthorizationCredentials(scheme="Bearer", credentials=actor["headers"]["Authorization"].split(" ", 1)[1])
    cid = plan["campaign_id"]
    result = {}
    with contextmanager(app.dependency_overrides.get(get_db, get_db))() as db:
        bind = db.get_bind()
        if bind.dialect.name == "postgresql":
            assert bind.url.host in {"127.0.0.1", "localhost", "::1"} and bind.url.database.startswith("amc_test")
        else:
            assert bind.dialect.name == "sqlite" and get_db in app.dependency_overrides
        store = campaign_store(db, current_user(token, db), owner["tenant"], cid, write=True)
        assert store.approver
        journal = entries(store, cid)
        accepted_row = state_of(journal)["leads"][rid]
        assert accepted_row["state"] == "accepted" and accepted_row["revision"] == revision
        assert accepted_row["plan_id"] == plan["id"] and accepted_row["assignee_id"] == actor["id"]
        assert not accepted_row.get("landing_source") and not accepted_row.get("manual_consent")
        assert not (accepted_row.get("opportunity") or {}).get("versions")
        moment = parse_time(at)
        assert parse_time(accepted_row["last_event_at"]) <= moment
        value = {k: v for k, v in accepted_row.items() if k not in {"opportunity", "quote_source"}}
        for offset, (step, state) in enumerate((("quote", "quoted"), ("order", "ordered")), 1):
            body = dict(kind="sales", request_id=uuid4().hex, plan_id=plan["id"], rfq_id=rid, occurred_at=at,
                        expected_revision=revision + offset - 1, step=step)
            payload = Sales.model_validate(body).model_dump(mode="json", exclude={"outcome_factor", "advice_digest", "response_due_at"})
            key = "sandbox:" + digest(canonical([cid, body["request_id"]]))
            value = dict(value, revision=revision + offset, state=state, last_event_at=stamp(moment), **{state: True})
            receipt = append(store, cid, plan["id"], "sales", "leads", rid, value, len(journal) + offset, key, digest(canonical(payload)))
            result[step] = (body, receipt)
            if step == through:
                break
        db.commit()
    return result

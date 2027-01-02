"""Signed, campaign-specific handoffs on SQLite and restricted PostgreSQL, using independently invited viewers."""
from datetime import datetime,timedelta,timezone
import os
from uuid import uuid4

import pytest

from knowledge_fixtures import accepted
from test_campaign_appointments import service_campaign
from test_claim_desk import reader
from campaign_capability_fixtures import write_evidence


def change_fixture_membership(api,tenant,user,role):
    """The test membership owner changes synthetic staff authority in a separate transaction."""
    from app.database import get_db
    # The PostgreSQL pool also uses TestClient, but never replaces the database dependency.
    if hasattr(api, "app") and get_db in api.app.dependency_overrides:
        from sqlalchemy import text
        session=api.app.dependency_overrides[get_db]()
        try:
            db=next(session)
            db.execute(text("UPDATE memberships SET role=:role WHERE tenant_id=:tid AND user_id=:uid"),
                       {"role":role,"tid":tenant,"uid":user})
            db.commit()
        finally:
            session.close()
    else:
        import psycopg
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
            assert db.info.host in {"localhost","127.0.0.1","::1"} and db.info.dbname.startswith("amc_test")
            db.execute("UPDATE memberships SET role=%s WHERE tenant_id=%s AND user_id=%s",(role,tenant,user))


def test_scoped_role_cannot_read_another_customers_business_case(api,agency):
    owner,root,plan,other,other_root=service_campaign(api,agency,secondary=True)
    desk=root+"/business-desk"
    operator,service,replacement,sales,reviewer,business=[reader(api,owner,"viewer") for _ in range(6)]
    def get(role,actor,base=desk):
        return api.get(base+"/"+role+"/inbox",headers=actor["headers"])
    def grant(actor,role,enabled=True,rev=0,by=owner):
        return api.post(desk+"/grants",headers=by["headers"],json={"key":uuid4().hex,"subject":actor["id"],"role":role,
                                                                "enabled":enabled,"expected_revision":rev})
    def act(actor,role,kind,**fields):
        key=fields.pop("key",uuid4().hex)
        return api.post(desk+"/"+role+"/decisions",headers=actor["headers"],json={"kind":kind,"request_id":key,"plan_id":plan["id"],**fields})
    for actor,role in [(operator,"marketing_operator"),(service,"service_assignee"),(replacement,"service_assignee"),
                       (sales,"sales_recipient"),(reviewer,"reviewer"),(business,"business_owner")]:
        assert get(role,actor).status_code==404
        accepted(grant(actor,role))
        assert accepted(get(role,actor))["items"]==[]
        assert get(role,actor,other_root+"/business-desk").status_code==404
        assert api.get(root+"/sandbox",headers=actor["headers"]).status_code==404
    assert grant(other,"marketing_operator").status_code==404
    assert grant(reviewer,"business_owner",by=business).status_code==404
    assert get("business_owner",other).status_code==404
    assert get("marketing_operator",operator,desk.replace(owner["tenant"],operator["tenant"])).status_code==404
    then=datetime.now(timezone.utc)-timedelta(days=1)
    def when(hour):
        return (then+timedelta(hours=hour)).isoformat()
    def admin(kind,**payload):
        return api.post(root+"/sandbox/commands",headers=owner["headers"],
            json={"kind":kind,"request_id":uuid4().hex,"plan_id":plan["id"],**payload})
    apt={"contract":"service-appointment/1","appointment_id":"service-01","product_id":plan["product_id"],"unit":"machine",
         "quantity":"1","service_scope":"Inspect a synthetic pump","location":"Synthetic only","requested_for":when(3),
         "contact_purpose":"appointment_request","occurred_at":when(0)}
    accepted(admin("appointment",**apt))
    accepted(admin("rfq",rfq_id="sales-01",product_id=plan["product_id"],unit="machine",quantity="2",location="Synthetic sales site",
                   required_date=then.date().isoformat(),contact_purpose="quote_request",occurred_at=when(0)))
    def apt_command(actor,role,step,rev,t,**values):
        return act(actor,role,"appointment_decision",appointment_id="service-01",step=step,expected_revision=rev,occurred_at=when(t),**values)
    def deal(actor,role,step,rev,**values):
        return act(actor,role,"sales",rfq_id="sales-01",step=step,expected_revision=rev,occurred_at=when(rev),**values)
    assert len(accepted(get("business_owner",business))["items"])==2
    assert set(accepted(get("reviewer",reviewer))["items"][0]["value"])=={"id","plan_id","revision","state"}
    assert accepted(get("sales_recipient",sales))["items"]==[]
    assert apt_command(reviewer,"reviewer","confirm",1,1,confirmed_for=when(3)).status_code==404
    accepted(apt_command(operator,"marketing_operator","confirm",1,1,confirmed_for=when(3)))
    assert apt_command(operator,"marketing_operator","assign",2,2,assignee_id=other["id"]).status_code==409
    accepted(apt_command(operator,"marketing_operator","assign",2,2,assignee_id=service["id"]))
    assert len(accepted(get("service_assignee",service))["items"])==1
    assert apt_command(replacement,"service_assignee","complete",3,4,feedback="wrong person").status_code==404
    accepted(apt_command(business,"business_owner","reschedule",3,2,confirmed_for=when(4),feedback="Customer requested another slot"))
    accepted(apt_command(operator,"marketing_operator","reassign",4,3,assignee_id=replacement["id"],feedback="Shift handover"))
    assert accepted(get("service_assignee",service))["items"]==[]
    assert apt_command(service,"service_assignee","complete",5,5,feedback="No longer assigned").status_code==404
    assert apt_command(replacement,"service_assignee","complete",4,5,feedback="From a stale inbox").status_code==409
    done=accepted(apt_command(replacement,"service_assignee","complete",5,5,feedback="Inspection performed",key="lost-ack"))
    assert done==accepted(apt_command(replacement,"service_assignee","complete",5,5,feedback="Inspection performed",key="lost-ack"))
    assert done["actor"]==replacement["id"] and done["value"]["state"]=="completed"
    accepted(deal(operator,"marketing_operator","assign",1,assignee_id=sales["id"]))
    assert len(accepted(get("sales_recipient",sales))["items"])==1
    assert deal(operator,"marketing_operator","accept",2,reason="Not a Sales recipient").status_code==404
    accepted(deal(sales,"sales_recipient","accept",2,reason="Quantity and buyer response permission are usable"))
    note=accepted(act(reviewer,"reviewer","review_feedback",entity="leads",entity_id="sales-01",expected_revision=3,note="Sales received usable quantities"))
    assert note["reviewed_revision"]==3 and note["actor"]==reviewer["id"]
    assert note in accepted(get("business_owner",business))["feedback"]
    assert note not in accepted(get("service_assignee",replacement))["feedback"]
    accepted(grant(replacement,"service_assignee",False,1))
    assert get("service_assignee",replacement).status_code==404
    assert apt_command(replacement,"service_assignee","complete",5,5,feedback="Inspection performed",key="lost-ack").status_code==404
    report=accepted(api.get(root+"/sandbox",headers=owner["headers"]))["report"]
    assert report["appointments"]["completed"]==1 and report["sales_accepted"]==1 and report["confirmed_revenue_vnd"]==0
    assert report["secondary_rfq_funnel"]["plan_id"]==plan["id"]
    assert report["secondary_rfq_funnel"]["sales_accepted"]==1
    change_fixture_membership(api,owner["tenant"],sales["id"],"editor")
    change_fixture_membership(api,owner["tenant"],sales["id"],"viewer")
    assert get("sales_recipient",sales).status_code==404
    expired=next(g for g in accepted(api.get(desk+"/grants",headers=owner["headers"])) if g["subject"]==sales["id"])
    assert expired["enabled"] is True and expired["effective"] is False
    accepted(grant(sales,"sales_recipient",True,1))
    assert len(accepted(get("sales_recipient",sales))["items"])==1
    if not hasattr(api,"app"):
        write_evidence("business-role-decisions.json",{"synthetic":True,"plan":plan["digest"],"service_receipt":done["id"],
            "service_revision":done["value"]["revision"],"service_role":done["desk_role"],"review_receipt":note["id"],
            "reviewed_lead_revision":note["reviewed_revision"],"distinct_assignee":done["actor"]!=owner["id"],
            "confirmed_revenue_vnd":report["confirmed_revenue_vnd"],"business_acceptance":"unmeasured"})


def rfq_handoff(api, agency):
    """Two requests in the same campaign. One Sales decision must never describe the other."""
    owner, root, plan, other, sibling = service_campaign(api, agency, secondary=True)
    desk = root + "/business-desk"
    operator, sales = (reader(api, owner, "viewer") for _ in range(2))
    for actor, role in [(operator, "marketing_operator"), (sales, "sales_recipient"), (owner, "business_owner")]:
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "subject": actor["id"], "role": role, "enabled": True, "expected_revision": 0, "key": uuid4().hex}))
    at = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    for ref in ("rfq-101", "rfq-102"):
        accepted(api.post(root + "/sandbox/commands", headers=owner["headers"], json={
            "kind": "rfq", "plan_id": plan["id"], "request_id": uuid4().hex, "rfq_id": ref, "product_id": plan["product_id"],
            "unit": "machine", "quantity": "2", "location": "Xưởng thử nghiệm", "required_date": at[:10],
            "contact_purpose": "quote_request", "occurred_at": at}))
        accepted(api.post(desk + "/marketing_operator/decisions", headers=operator["headers"], json={
            "kind": "sales", "plan_id": plan["id"], "request_id": uuid4().hex, "rfq_id": ref, "assignee_id": sales["id"],
            "expected_revision": 1, "step": "assign", "occurred_at": at}))
    return owner, desk, plan, operator, sales, other, sibling


def test_sales_reasons_are_scoped_ordered_and_replay_safe(api, agency):
    owner, desk, plan, operator, sales, other, sibling = rfq_handoff(api, agency)
    path = desk + "/sales_recipient/decisions"
    now = datetime.now(timezone.utc).isoformat()
    base = dict(kind="sales", plan_id=plan["id"], occurred_at=now, rfq_id="rfq-101")
    take = dict(base, step="accept", expected_revision=2, request_id=uuid4().hex, reason="Đủ thông tin báo giá")
    refuse = dict(base, step="reject", expected_revision=3, request_id=uuid4().hex, reason="Không kịp ngày giao")

    def decide(payload):
        return api.post(path, headers=sales["headers"], json=payload)

    assert decide(refuse).status_code == 409
    accepted(decide(take))
    assert decide({**refuse, "reason": None}).status_code == 409
    receipt = accepted(decide(refuse))
    assert accepted(decide(refuse)) == receipt
    assert decide({**refuse, "reason": "Khác"}).status_code == 409
    for actor, role in [(operator, "marketing_operator"), (owner, "business_owner")]:
        inbox = accepted(api.get(desk + "/" + role + "/inbox", headers=actor["headers"]))
        rows = {x["value"]["id"]: x["value"] for x in inbox["items"]}
        assert rows["rfq-101"]["revision"] == 4 and rows["rfq-101"]["state"] == "rejected"
        assert [(x["step"], x["text"]) for x in rows["rfq-101"]["feedback"]] == [("accept", take["reason"]), ("reject", refuse["reason"])]
        assert rows["rfq-102"]["state"] == "assigned" and rows["rfq-102"]["feedback"] == []
    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
        "subject": operator["id"], "role": "reviewer", "enabled": True, "expected_revision": 0, "key": uuid4().hex}))
    limited = accepted(api.get(desk + "/reviewer/inbox", headers=operator["headers"]))
    assert len(limited["items"]) == 2 and all("feedback" not in x["value"] for x in limited["items"])
    read = desk + "/marketing_operator/inbox"
    for url, actor in [(read, other), (sibling + "/business-desk/marketing_operator/inbox", operator),
                       (read.replace(owner["tenant"], operator["tenant"]), operator)]:
        denied = api.get(url, headers=actor["headers"])
        assert denied.status_code == 404 and refuse["reason"] not in denied.text
    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
        "subject": operator["id"], "role": "marketing_operator", "enabled": False, "expected_revision": 1, "key": uuid4().hex}))
    assert api.get(read, headers=operator["headers"]).status_code == 404


def test_same_session_is_not_a_buyer_or_a_contact_permission(api, agency):
    owner, desk, plan, operator, sales, other, sibling = rfq_handoff(api, agency)
    url = desk + "/marketing_operator/inbox"
    def inbox():
        return {i["value"]["id"]: i for i in accepted(api.get(url, headers=operator["headers"]))["items"]}
    root = desk.removesuffix("/business-desk") + "/sandbox"
    at = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    def send(kind, **fields):
        return accepted(api.post(root + "/commands", headers=owner["headers"], json={
            "kind": kind, "plan_id": plan["id"], "request_id": uuid4().hex, "occurred_at": at, **fields}))
    send("session", session_id="shared", actor_key="anonymous")
    for i, purpose in enumerate(["quote_request", "none"]):
        send("rfq", rfq_id=f"other-{i}", session_id="shared", product_id=plan["product_id"], unit="machine",
             quantity="2", required_date=at[:10], location="Kho thử", contact_purpose=purpose)
    rows = inbox()
    assert len(rows) == 4
    assert rows["other-0"]["identity_review"] == {"decision": "keep_separate", "reason": "unverified_identity"}
    assert rows["other-1"]["identity_review"] == {"decision": "keep_separate", "reason": "no_quote_permission"}
    assert [r["value"]["id"] for r in accepted(api.get(desk + "/sales_recipient/inbox", headers=sales["headers"]))["items"]
            if r["value"]["id"].startswith("other-")] == []
    accepted(api.post(desk + "/marketing_operator/decisions", headers=operator["headers"], json={
        "kind": "sales", "plan_id": plan["id"], "request_id": uuid4().hex, "rfq_id": "rfq-101", "step": "cancel",
        "expected_revision": 2, "occurred_at": at, "reason": "Khách rút yêu cầu"}))
    after = inbox()
    assert after["rfq-101"]["identity_review"]["reason"] == "inactive_request"
    assert after["rfq-102"] == rows["rfq-102"]
    links = desk.removesuffix("/business-desk") + "/rfq-links/"
    for rid, reason in (("rfq-101", "inactive_request"), ("rfq-102", "unverified_source"), ("other-0", "unverified_source")):
        status = accepted(api.get(links + rid, headers=owner["headers"]))
        assert status["state"] == "separate" and status["reason"] == reason
    for viewer in (operator, sales, other):
        assert api.get(links + "rfq-102", headers=viewer["headers"]).status_code == 404
    report = accepted(api.get(root, headers=owner["headers"]))["report"]
    assert report["rfqs"] == 4 and report["confirmed_revenue_vnd"] == 0
    assert api.get(sibling + "/business-desk/marketing_operator/inbox", headers=operator["headers"]).status_code == 404
    assert api.get(url, headers=other["headers"]).status_code == 404
    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
        "subject": operator["id"], "role": "marketing_operator", "enabled": False, "expected_revision": 1, "key": uuid4().hex}))
    assert api.get(url, headers=operator["headers"]).status_code == 404


def test_landing_purpose_never_substitutes_for_identity():
    from app.campaign_role_desk import rfq_identity_review

    row = {"state": "received", "contact_purpose": "quote_request"}
    for consent in (None, {"granted": False, "purpose": "quote_request"}, {"granted": True, "purpose": "newsletter"}):
        assert rfq_identity_review(row | {"intake": {"consent": consent}})["reason"] == "no_quote_permission"
    valid = {"granted": True, "purpose": "quote_request"}
    assert rfq_identity_review(row | {"intake": {"consent": valid}})["reason"] == "unverified_identity"


def test_current_sales_queue_survives_reassignment_revocation_and_replay(api, agency):
    owner, desk, plan, operator, sales, other, sibling = rfq_handoff(api, agency)
    new = reader(api, owner, "viewer")
    route, recipient = "marketing_operator", "sales_recipient"

    def grant(actor, role, rev=0, enabled=True):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": actor["id"], "role": role, "enabled": enabled, "expected_revision": rev}))

    def read(actor=operator, role=route):
        return api.get(desk + "/" + role + "/inbox", headers=actor["headers"])

    def queue(actor=operator, role=route):
        body = accepted(read(actor, role))
        clock = body["sales_queue"]
        snapshot = datetime.fromisoformat(clock["observed_at"])
        visible = {i["value"]["id"]: i["value"] for i in body["items"] if i["entity"] == "leads" and i["value"]["state"] == "assigned"}
        assert len(visible) == len(clock["entries"])
        for item in clock["entries"]:
            value = visible[item["rfq_id"]]
            assert item["plan_id"] == value["plan_id"] and item["revision"] == value["revision"]
            assert item["assigned_at"] == value["last_event_at"]
            assert item["elapsed_seconds"] == int((snapshot - datetime.fromisoformat(item["assigned_at"])).total_seconds())
        return clock["entries"]

    def act(who, role, data):
        return api.post(desk + "/" + role + "/decisions", headers=who["headers"], json=data)

    first = queue()
    assert [r["rfq_id"] for r in first] == ["rfq-101", "rfq-102"]
    assert all(r["elapsed_seconds"] >= 3600 and r["recipient_has_access"] for r in first)
    assert read(other).status_code == 404
    assert api.get(sibling + "/business-desk/" + route + "/inbox", headers=operator["headers"]).status_code == 404
    grant(operator, "reviewer")
    assert "sales_queue" not in accepted(read(operator, "reviewer"))
    grant(new, recipient)
    assert queue(new, recipient) == []
    grant(sales, recipient, 1, False)
    assert read(sales, recipient).status_code == 404
    assert all(not item["recipient_has_access"] for item in queue())
    # Regrant doesn't create a new assignment; even an unchanged role name can mask a changed membership epoch.
    grant(sales, recipient, 2)
    assert queue(sales, recipient)[0]["assigned_at"] == first[0]["assigned_at"]
    change_fixture_membership(api, owner["tenant"], sales["id"], "editor")
    change_fixture_membership(api, owner["tenant"], sales["id"], "viewer")
    assert read(sales, recipient).status_code == 404
    assert not queue(owner, "business_owner")[0]["recipient_has_access"]
    grant(sales, recipient, 3)
    instant = datetime.now(timezone(timedelta(hours=7))) - timedelta(minutes=12)
    common = dict(kind="sales", plan_id=plan["id"], rfq_id="rfq-101")
    move = dict(common, step="reassign", assignee_id=new["id"], reason="Đổi ca", request_id=uuid4().hex,
                expected_revision=2, occurred_at=instant.isoformat())
    moved = accepted(act(operator, route, move))
    assert accepted(act(operator, route, move)) == moved
    assert "sales_queue" not in moved and "elapsed_seconds" not in moved["value"]
    pending, recent = queue()
    assert pending["rfq_id"] == "rfq-102" and pending["assigned_at"] == first[1]["assigned_at"]
    assert recent["rfq_id"] == "rfq-101" and recent["assigned_at"] == instant.astimezone(timezone.utc).isoformat()
    assert recent["elapsed_seconds"] < pending["elapsed_seconds"]
    assert [r["rfq_id"] for r in queue(sales, recipient)] == ["rfq-102"]
    assert [r["rfq_id"] for r in queue(new, recipient)] == ["rfq-101"]
    take = dict(common, step="accept", expected_revision=3, reason="Đã kiểm tra", request_id=uuid4().hex,
                occurred_at=datetime.now(timezone.utc).isoformat())
    assert act(sales, recipient, take).status_code == 404
    assert act(new, recipient, take | {"expected_revision": 2}).status_code == 409
    receipt = accepted(act(new, recipient, take))
    assert accepted(act(new, recipient, take)) == receipt
    assert queue(new, recipient) == []
    assert [r["rfq_id"] for r in queue()] == ["rfq-102"]
    grant(new, recipient, 1, False)
    assert act(new, recipient, take).status_code == 404
    accepted(act(operator, route, dict(common, rfq_id="rfq-102", step="cancel", reason="Rút yêu cầu",
                                       request_id=uuid4().hex, expected_revision=2, occurred_at=datetime.now(timezone.utc).isoformat())))
    assert queue() == []


def test_sales_queue_has_one_read_clock_and_never_guesses_missing_times():
    from app.campaign_role_desk import sales_queue

    checks = []
    now = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)

    def eligible(subject, role):
        checks.append((subject, role))
        return subject == "current"

    def item(ident, at, **fields):
        return {"entity": "leads", "value": {"id": ident, "plan_id": "p", "revision": 2, "state": "assigned",
                "assignee_id": "current", "occurred_at": "2026-12-25T12:00:00Z", "last_event_at": at, **fields}}

    known = "2026-12-27T11:15:00+07:00"
    rows = [item("zero", now.isoformat()), item("previous", known), item("older", "2026-12-25T12:00:00Z", assignee_id="gone")]
    invalid = [None, "", "invalid", "2026-12-27T09:30:00", "2026-12-27T12:00:01Z", "2025-12-27T12:00:00Z"]
    rows += [item(f"unknown-{i}", at) for i, at in enumerate(invalid)]
    rows += [item("bad-source", known, occurred_at=None), item("no-owner", known, assignee_id=None)]
    rows += [item("same", known) | {"entity": "appointments"}]
    rows += [item(f"excluded-{s}", known, state=s) for s in (
        "received", "consulting", "awaiting_assignment", "qualified", "accepted", "rejected", "cancelled", "confirmed", "quoted", "ordered")]
    snapshot = sales_queue(rows, now, eligible)
    assert snapshot["observed_at"] == now.isoformat()
    older, previous, just_now, *unknown = snapshot["entries"]
    assert [r["rfq_id"] for r in (older, previous, just_now)] == ["older", "previous", "zero"]
    assert [r["elapsed_seconds"] for r in (older, previous, just_now)] == [172800, 27900, 0]
    assert not older["recipient_has_access"] and previous["recipient_has_access"]
    assert len(unknown) == len(invalid) + 2
    assert all(r["elapsed_seconds"] is None and r["assigned_at"] is None for r in unknown)
    assert sorted(checks) == [("current", "sales_recipient"), ("gone", "sales_recipient")]


# A11 · A request by telephone, message or at the counter is recorded by whoever answered.

SALES, ROUTE, OWNER = "sales_recipient", "marketing_operator", "business_owner"


class Counter:
    """A campaign that takes quote requests, with one seller and one coordinator. Both are viewers of the organisation."""

    def __init__(self, api, agency, monkeypatch):
        from test_period_report import approved
        from test_rfq_consultation import CASE, stocked_facts

        monkeypatch.setattr("campaign_planner_fixtures.facts", lambda _: stocked_facts())
        self.api, (self.owner, self.base, ((buyer, scope), (self.other, self.other_scope))) = api, agency
        self.root, self.plan = approved(api, self.owner, buyer, scope, CASE)
        self.client, self.cid = next(iter(scope["clients"])), self.plan["campaign_id"]
        self.sibling = self.base + "/campaigns/" + next(iter(scope["campaigns"] - {self.cid}))
        self.desk = self.root + "/business-desk/"
        self.seller, self.operator = reader(api, self.owner, "viewer"), reader(api, self.owner, "viewer")
        for who, role in ((self.seller, SALES), (self.operator, ROUTE), (self.owner, OWNER)):
            self.grant(who, role)

    def grant(self, who, role, enabled=True, revision=0):
        accepted(self.api.post(self.desk + "grants", headers=self.owner["headers"], json={
            "key": uuid4().hex, "subject": who["id"], "role": role, "enabled": enabled, "expected_revision": revision}))

    def body(self, consent=True, **fields):
        at = datetime.now(timezone.utc).isoformat()
        said = {"manual_consent": {"channel": "phone", "given_at": at, "version": "v1", "evidence": "Khách bảo cứ gửi giá cho năm hộp."}} if consent else {}
        whole = {"quantity": "5", "required_date": at[:10], **({"location": "Kho thử nghiệm"} if consent else {})}
        sent = {"kind": "rfq", "request_id": uuid4().hex, "plan_id": self.plan["id"], "occurred_at": at, "channel": "phone", **whole, **said, **fields}
        return {k: v for k, v in sent.items() if v is not ...}

    def post(self, body, who=None, role=SALES, desk=None):
        return self.api.post((desk or self.desk) + role + "/decisions", headers=(who or self.seller)["headers"], json=body)

    def form(self, who=None, role=SALES, desk=None):
        return self.api.get((desk or self.desk) + role + "/rfq-intake", headers=(who or self.seller)["headers"])

    def act(self, who, role, rid, step, revision, **fields):
        return self.post({k: v for k, v in {"kind": "sales", "request_id": uuid4().hex, "plan_id": self.plan["id"], "rfq_id": rid, "expected_revision": revision, "step": step,
                          "occurred_at": datetime.now(timezone.utc).isoformat(), **fields}.items() if v is not ...}, who, role)

    def inbox(self, who, role):
        return {x["value"]["id"]: x["value"] for x in accepted(self.api.get(self.desk + role + "/inbox", headers=who["headers"]))["items"]}

    def journal(self):
        """The records of the requests, read by the owner inside the scope of this client as PostgreSQL lets them be read."""
        from app.campaign_operations import entries
        from app.campaign_planner import campaign_store
        from test_store_orders import session

        with session(self.owner) as (db, user):
            rows = [row.result for row in entries(campaign_store(db, user, self.owner["tenant"], self.cid, write=False), self.cid)]
        return sorted((row for row in rows if row["entity"] == "leads"), key=lambda row: row["sequence"])

    def place(self, code, **more):
        from test_intake_places import Places

        return Places(self.api, self.owner, self.client).place(code, **more)

    def signed(self, bend=lambda event, row: None, prior=0, **fields):
        """One signed envelope of the seller's own session with a fact bent after every check of the server: the record, or the SQLSTATE of the refusal."""
        from sqlalchemy.exc import DBAPIError

        from app import rfq_intake
        from app.campaign_role_desk import Desk
        from test_store_orders import session

        with session(self.seller) as (db, user):
            desk, sent, name = Desk(db, user, self.owner["tenant"], self.cid, SALES, write=True), {}, uuid4().hex

            def append(_, op, event, key, fingerprint):
                row = {**desk.store.scope, "id": event["id"], "actor": desk.actor, "operation": op, "request_digest": fingerprint, "key": key, "visibility": "restricted",
                       "result": event, "snapshot_id": None, "queued_at": None, "effective_at": event["recorded_at"]}
                bend(event, row)
                desk.procedure("append", row=row, key=key, prior_revision=prior)
                sent.update(event)
            desk.append = append
            try:
                rfq_intake.record(desk, rfq_intake.NewRequest.model_validate(self.body(**fields)), desk.inspect(name), name, "0" * 64)
            except DBAPIError as refusal:
                db.rollback()
                return refusal.orig.sqlstate
            db.commit()
            return sent


@pytest.fixture
def counter(api, agency, monkeypatch):
    return Counter(api, agency, monkeypatch)


def test_sales_records_a_call_and_it_goes_to_a_signed_order_without_asking_for_the_consent_again(counter):
    c, place = counter, counter.place("SR-01")
    form = accepted(c.form())
    assert form == {"open": True, "plan": {"id": c.plan["id"], "product": c.plan["product"], "unit": c.plan["selling_unit"]},
                    "places": [{"id": place["id"], "code": "SR-01", "name": "Showroom SR-01"}]}
    body = c.body(place_id=place["id"])
    made = accepted(c.post(body))
    value, rid = made["value"], made["entity_id"]
    assert (value["state"], value["revision"], value["missing"], value["assignee_id"]) == ("qualified", 1, [], None)
    assert (value["product_id"], value["unit"], value["channel"], value["place_id"]) == (c.plan["product_id"], c.plan["selling_unit"], "phone", place["id"])
    said = {"channel": "phone", "version": "v1", "evidence": body["manual_consent"]["evidence"], "purpose": "quote_request", "granted": True}
    assert {k: v for k, v in value["manual_consent"].items() if k != "given_at"} == said
    assert [(e["kind"], e["desk_role"], e["actor"], e["origin"], e["value"]) for e in c.journal()] == [("rfq", SALES, c.seller["id"], "manual", value)]
    # It waits for the coordinator. Who wrote it down neither sees it as their own nor takes it.
    assert c.inbox(c.seller, SALES) == {} and c.act(c.seller, SALES, rid, "assign", 1, assignee_id=c.seller["id"]).status_code == 404
    waiting, = accepted(c.api.get(c.desk + ROUTE + "/inbox", headers=c.operator["headers"]))["coordination"]["entries"]
    assert (waiting["rfq_id"], waiting["next_step"]) == (rid, "assign") and "manual_consent" not in c.inbox(c.operator, ROUTE)[rid]
    accepted(c.act(c.operator, ROUTE, rid, "assign", 1, assignee_id=c.seller["id"]))
    accepted(c.act(c.seller, SALES, rid, "accept", 2, reason="Đã kiểm tra nhu cầu năm hộp."))

    def quote(who, role, step, revision, **fields):
        return accepted(c.act(who, role, rid, step, revision, kind="quotation", **fields))["value"]
    draft = quote(c.seller, SALES, "draft", 3)  # no consent is sent with it
    version, = draft["opportunity"]["versions"]
    assert draft["manual_consent"] == value["manual_consent"] and version["terms"]["ready"]
    quote(c.owner, OWNER, "approve", 4, quote_digest=version["digest"])
    assert quote(c.seller, SALES, "win", 5, quote_digest=version["digest"], reason="Khách đặt năm hộp.")["state"] == "ordered"


def test_an_incomplete_request_is_kept_and_without_consent_it_goes_no_further(counter):
    c = counter
    bare = accepted(c.post(c.body(quantity=..., location=..., required_date=..., channel="unknown")))["value"]
    assert (bare["state"], bare["missing"], bare["channel"], bare["contact_purpose"]) == ("received", ["quantity", "location", "required_date"], "unknown", "quote_request")
    few = accepted(c.post(c.body(quantity="4"), c.operator, ROUTE))["value"]
    assert (few["state"], few["missing"], few["minimum_order_quantities"]) == ("received", ["commercial_moq"], ["5"])
    silent = accepted(c.post(c.body(consent=False, channel="showroom")))["value"]
    assert (silent["state"], silent["missing"], silent["contact_purpose"]) == ("received", ["location", "permission_to_respond"], "none") and "manual_consent" not in silent
    for step in ("refer", "assign"):
        assert c.act(c.operator, ROUTE, silent["id"], step, 1, assignee_id=c.seller["id"]).status_code == 409
    entries = accepted(c.api.get(c.desk + ROUTE + "/inbox", headers=c.operator["headers"]))["coordination"]["entries"]
    assert {e["rfq_id"]: e["next_step"] for e in entries} == {bare["id"]: "refer", few["id"]: "refer"}
    report = accepted(c.api.get(c.root + "/sandbox", headers=c.owner["headers"]))["report"]
    assert (report["rfqs"], report["qualified_leads"]) == (3, 0) and len(c.journal()) == 3
    # What was missing is filled in by the person who was asked to advise, and the consent of the first call still stands.
    accepted(c.act(c.operator, ROUTE, bare["id"], "refer", 1, assignee_id=c.seller["id"]))
    full = accepted(c.act(c.seller, SALES, bare["id"], ..., 2, kind="consultation", note="Khách báo đủ.", quantity="6", location="Kho thử", required_date="2027-02-01"))["value"]
    assert (full["state"], full["missing"], full["manual_consent"]) == ("awaiting_assignment", [], bare["manual_consent"])


def test_what_the_machine_decides_or_does_not_keep_is_refused(counter):
    c = counter
    for change in (
            {"state": "received"}, {"state": "qualified"}, {"assignee_id": c.seller["id"]}, {"contact_purpose": "quote_request"}, {"missing": []}, {"revision": 2},
            {"name": "An"}, {"phone": "0900 000 678"}, {"product_id": "other"}, {"unit": "box"}, {"channel": "fax"}, {"channel": ...}, {"quantity": "0"},
            {"location": "Kho, gọi 0900 000 678"}, {"location": "Kho 900000678"}, {"location": "kho@example.com"}, {"location": "  "}):
        assert c.post(c.body(**change)).status_code == 422, change
    assert c.journal() == []
    accepted(c.post(c.body()))  # the same request without any of them


def test_a_consent_a_time_and_a_place_are_checked_before_anything_is_kept(counter):
    c = counter
    said = c.body()["manual_consent"]
    for bad in ({"evidence": "Gọi lại 0900 000 678"}, {"evidence": "Gọi 900000678"}, {"evidence": " "}, {"channel": "zalo"}, {"granted": True}):
        assert c.post(c.body(manual_consent=said | bad)).status_code == 422, bad
    later = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    assert c.post(c.body(manual_consent=said | {"given_at": later})).status_code == 409
    assert c.post(c.body(occurred_at=later)).status_code == 409
    assert c.post(c.body(quantity="5.5")).status_code == 409  # a box is not cut
    from test_intake_places import Places

    far = Places(c.api, c.owner, next(iter(c.other_scope["clients"]))).place("SR-09")
    closed = c.place("SR-02")
    Places(c.api, c.owner, c.client).send(f"/{closed['id']}/end", reason="Trả mặt bằng")
    assert c.post(c.body(place_id=far["id"])).status_code == 404 and c.post(c.body(place_id=closed["id"])).status_code == 409
    assert accepted(c.form())["places"] == [] and c.journal() == []


def test_without_consent_no_words_about_the_customer_are_kept(counter):
    c = counter
    assert c.post(c.body(consent=False, location="Kho thử nghiệm")).status_code == 422 and c.journal() == []
    kept = accepted(c.post(c.body(consent=False)))["value"]
    assert kept["location"] is None and "location" in kept["missing"] and c.journal()[0]["value"] == kept


def test_a_quantity_has_one_spelling(counter):
    c, body = counter, counter.body(quantity="5.0000")
    made = accepted(c.post(body))
    assert made["value"]["quantity"] == "5" and accepted(c.post(body | {"quantity": "5"})) == made
    assert accepted(c.post(c.body(quantity="500")))["value"]["quantity"] == "500"


def test_two_clicks_make_one_request(counter):
    from concurrent.futures import ThreadPoolExecutor

    c, body = counter, counter.body()
    if hasattr(c.api, "app"):  # one connection in memory: the clicks come one after the other
        first, second = c.post(body), c.post(body)
    else:
        with ThreadPoolExecutor(2) as both:
            first, second = both.map(c.post, [body, body])
    assert accepted(first) == accepted(second) and len(c.journal()) == 1
    assert c.post(body | {"quantity": "6"}).status_code == 409 and len(c.journal()) == 1
    # The same key of somebody else is another request, and a right that was taken away also closes the receipt.
    assert accepted(c.post(body, c.operator, ROUTE))["entity_id"] != first.json()["entity_id"]
    c.grant(c.seller, SALES, enabled=False, revision=1)
    assert c.post(body).status_code == 404 and c.form().status_code == 404


def test_only_sales_and_the_coordinator_of_this_campaign_record(counter):
    c = counter
    helper, outsider = reader(c.api, c.owner, "viewer"), c.other
    c.grant(helper, "reviewer")
    c.grant(helper, "service_assignee")
    for who, role in ((helper, "reviewer"), (helper, "service_assignee"), (c.owner, OWNER), (helper, SALES), (c.owner, SALES), (c.seller, ROUTE), (outsider, SALES)):
        assert c.form(who, role).status_code == 404 and c.post(c.body(), who, role).status_code == 404, role
    elsewhere = c.sibling + "/business-desk/"
    assert c.form(desk=elsewhere).status_code == 404 and c.post(c.body(), desk=elsewhere).status_code == 404
    foreign = c.desk.replace(c.owner["tenant"], c.seller["tenant"])
    assert c.form(desk=foreign).status_code == 404 and c.post(c.body(), desk=foreign).status_code == 404
    assert c.journal() == []


def test_a_plan_that_takes_no_quotes_says_why_and_gives_no_form(api, agency):
    from sqlalchemy.exc import DBAPIError

    from app.campaign_operations import append, entries
    from app.campaign_planner import campaign_store
    from test_store_orders import session

    owner, root, plan, _, sibling = service_campaign(api, agency)
    seller = reader(api, owner, "viewer")
    for campaign, reason in ((root, "no_quotes"), (sibling, "no_plan")):
        desk = campaign + "/business-desk/"
        accepted(api.post(desk + "grants", headers=owner["headers"], json={"key": uuid4().hex, "subject": seller["id"], "role": SALES, "enabled": True, "expected_revision": 0}))
        form = accepted(api.get(desk + SALES + "/rfq-intake", headers=seller["headers"]))
        assert set(form) == {"open", "reason", "message"} and (form["open"], form["reason"]) == (False, reason)
        answer = api.post(desk + SALES + "/decisions", headers=seller["headers"], json={
            "kind": "rfq", "request_id": uuid4().hex, "plan_id": plan["id"], "occurred_at": datetime.now(timezone.utc).isoformat(), "channel": "phone"})
        assert answer.status_code == 409 and answer.json()["detail"] == form["message"]
    # The database keeps its own check of the plan: even an approver who writes past the server is refused.
    with session(owner) as (db, user):
        store = campaign_store(db, user, owner["tenant"], plan["campaign_id"], write=True)
        past = len(entries(store, plan["campaign_id"])) + 1
        with pytest.raises(DBAPIError, match="(?i)campaign plan does not authorize quote intake"):
            append(store, plan["campaign_id"], plan["id"], "rfq", "leads", "past", {"id": "past", "revision": 1}, past, "past", "0" * 64)
        db.rollback()


def test_a_plan_whose_sources_lapsed_takes_no_request_until_it_is_renewed(counter):
    from test_rfq_quotes import withdraw_stock

    c = counter
    assert c.post(c.body(plan_id=uuid4().hex)).status_code == 409
    withdraw_stock(c.api, c.owner, c.base, c.client, c.plan["scope"]["brand_id"])
    assert accepted(c.form())["reason"] == "stale" and c.post(c.body()).status_code == 409 and c.journal() == []


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_the_database_computes_the_request_again_whatever_the_server_sends(counter):
    """Signed envelopes of the seller's own session with one fact bent each. The unbent one is then taken, so each refusal is of its own fact."""
    c, place = counter, counter.place("SR-01")
    other = accepted(c.post(c.body(), c.operator, ROUTE))["entity_id"]

    def attempt(bend=lambda event, row: None, **more):
        return c.signed(bend, place_id=place["id"], **more)

    def put(**fields):
        return lambda event, row: event["value"].update(fields)
    bent = [put(state="received"), put(state="assigned"), put(assignee_id=c.seller["id"]), put(missing=["quantity"]), put(revision=2), put(product_id="other"),
            put(unit="tonne"), put(gross_vnd=1), put(ordered=True), put(feedback=[{"step": "accept"}]), put(opportunity={"status": "won"}), put(landing_source={}),
            put(quote_source="landing"), put(minimum_order_quantities=["1"]), put(quantity="4"), put(quantity="nhiều"), put(channel="fax"), put(contact_purpose="none"),
            put(place_id=uuid4().hex), put(place_reason="not_named"), put(last_event_at="2027-01-01T00:00:00+00:00"), put(id="other"),
            put(occurred_at="2099-01-01T00:00:00+00:00", last_event_at="2099-01-01T00:00:00+00:00"),
            lambda event, row: event["value"].pop("manual_consent"), lambda event, row: event["value"]["manual_consent"].update(granted=False),
            lambda event, row: event["value"]["manual_consent"].update(given_at="2099-01-01T00:00:00+00:00"),
            lambda event, row: event["value"]["manual_consent"].update(evidence=" "), lambda event, row: event.update(origin="landing"),
            lambda event, row: event.update(desk_role=ROUTE), lambda event, row: event.update(sequence=event["sequence"] + 1), lambda event, row: event.update(actor=c.owner["id"]),
            lambda event, row: event.update(plan_id=uuid4().hex), lambda event, row: event.update(intake_writer=None), lambda event, row: event.update(kind="session"),
            lambda event, row: row.update(actor=c.owner["id"]), lambda event, row: row.update(visibility="internal"), lambda event, row: row.update(operation="campaign_sandbox_v1"),
            lambda event, row: (event.update(entity_id=other), event["value"].update(id=other))]
    for n, bend in enumerate(bent):
        assert attempt(bend) == "42501", n
    assert attempt(prior=1) == "42501" and len(c.journal()) == 1
    taken = attempt()
    assert [e["entity_id"] for e in c.journal()] == [other, taken["entity_id"]] and c.journal()[1] == taken and taken["value"]["state"] == "qualified"


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_the_database_refuses_every_shape_the_server_refuses(counter):
    """Each refusal is an ordinary one (42501), also for a value that cannot be read at all."""
    c = counter
    now = datetime.now(timezone.utc)

    def put(**fields):
        return lambda event, row: event["value"].update(fields)

    def said(**fields):
        return lambda event, row: event["value"]["manual_consent"].update(fields)

    def times(at):
        return lambda event, row: (event["value"].update(occurred_at=at, last_event_at=at), event["value"]["manual_consent"].update(given_at=at))

    def silent(event, row):  # no consent, and yet the words about the customer
        event["value"].pop("manual_consent")
        event["value"].update(contact_purpose="none", missing=["permission_to_respond"], state="received")

    def without(name):
        return lambda event, row: (event["value"].pop(name), event["value"].update(missing=[name], state="received"))
    few = {"missing": ["commercial_moq"], "state": "received"}
    bent = {
        "nothing": put(quantity="0", **few), "nothing at length": put(quantity="0.000", **few), "less than nothing": put(quantity="-6"), "a part of a box": put(quantity="5.5"),
        "trailing zeros": put(quantity="5.0000"), "twelve digits": put(quantity="999999999999"), "a number": put(quantity=5), "a list": put(quantity=["5"]),
        "location object": put(location={"phone": "0900 000 678"}), "location number": put(location=900000678), "location long": put(location="x" * 201),
        "location blank": put(location=" ", missing=["location"], state="received"), "two lines": put(location="Kho\nhai"),
        "no location": without("location"), "no quantity": without("quantity"), "no day": without("required_date"), "words without consent": silent,
        "day 99": put(required_date="2026-99-99"), "30 February": put(required_date="2026-02-30"), "tomorrow": put(required_date="tomorrow"), "day object": put(required_date={}),
        "evidence object": said(evidence={"phone": "0900 000 678"}), "evidence long": said(evidence="x" * 481), "evidence phone": said(evidence="Gọi lại 0900 000 678"),
        "given yesterday": said(given_at="yesterday"), "given at 99 o'clock": said(given_at="2026-01-01T99:00:00+00:00"), "given list": said(given_at=[]),
        "yesterday": times("yesterday"), "no zone": times("2026-01-01T09:00:00"), "month 99": times("2026-99-01T09:00:00+00:00"),
        "value text": lambda event, row: event.update(value="x"), "value list": lambda event, row: event.update(value=[]), "missing text": put(missing="quantity"),
        "recorded object": lambda event, row: event.update(recorded_at={"phone": "0900 000 678"}), "another number": lambda event, row: (event.update(entity_id="0900000678"), event["value"].update(id="0900000678")),
    }
    for name, bend in bent.items():
        assert c.signed(bend) == "42501", name
    assert c.signed(prior="none") == "42501" and c.journal() == []
    # A place that had not opened, or had closed, on the day of the call. The same envelope with an open place is taken.
    day = [(now + timedelta(days=n)).date().isoformat() for n in (-9, -5, 9)]
    early, over, fine = c.place("SR-01", starts_on=day[2]), c.place("SR-02", starts_on=day[0], ends_on=day[1]), c.place("SR-03", starts_on=day[0])
    for place, taken in ((early, False), (over, False), (fine, True)):
        answer = c.signed(put(place_id=place["id"], source_id=None, place_reason=None))
        assert (answer != "42501") is taken, place["code"]
    assert len(c.journal()) == 1


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_the_database_and_the_server_agree_on_what_is_a_telephone_number(counter):
    from pydantic import ValidationError

    from app.rfq_intake import NewRequest

    c = counter
    for words, number in (("Kho 0900 000 678", True), ("Kho 900000678", True), ("Kho (0900) 000-678", True), ("Kho 0900.000.678", True), ("Kho 0900/000/678", True),
                          ("Kho 0900,000,678", True), ("Kho 0900:000:678", True), ("Giao 08:30 - 09:00 05/01/2027", False),
                          ("Kho +84 900 000 678", True), ("Kho 84900000678", True), ("Kho \uff10\uff19\uff10\uff10 000 678", True), ("Kho 0900\u200b000678", True),
                          ("Kho số 2, khu 15, lô 1234", False), ("Giao 01/02/2027 14:30, cổng 3", False), ("Giao 01-02-2027", False), ("Giao 1.2.2027 8h30", False),
                          ("Đợt 900.000.000 đồng", False), ("Đợt 1.200.000.000 VNĐ", False), ("Đợt 900,000,000đ, kho 7", False)):
        try:
            NewRequest.model_validate(c.body(location=words))
            refused = False
        except ValidationError:
            refused = True
        assert refused is number, words
        for field in ("location", "evidence"):
            def bend(event, row, field=field, words=words):
                (event["value"] if field == "location" else event["value"]["manual_consent"])[field] = words
            assert (c.signed(bend) == "42501") is number, (field, words)


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_the_database_reads_the_sources_of_the_plan_again_when_it_records(counter, monkeypatch):
    from app import rfq_intake
    from app.campaign_role_desk import Desk
    from test_rfq_quotes import withdraw_stock
    from test_store_orders import session

    c = counter
    with session(c.seller) as (db, user):
        ready = rfq_intake._plan(Desk(db, user, c.owner["tenant"], c.cid, SALES, write=True))
        db.rollback()
    assert ready["state"] == "ready"
    monkeypatch.setattr(rfq_intake, "_plan", lambda desk, rfq_id="": ready)  # a server that read the plan before and never looks again
    assert c.signed()["value"]["state"] == "qualified"
    withdraw_stock(c.api, c.owner, c.base, c.client, c.plan["scope"]["brand_id"])
    assert c.signed() == "42501" and len(c.journal()) == 1


def test_a_request_of_the_administrator_keeps_the_same_facts_and_old_requests_keep_their_receipt(counter):
    c = counter
    at = datetime.now(timezone.utc).isoformat()
    plain = {"kind": "rfq", "request_id": uuid4().hex, "plan_id": c.plan["id"], "rfq_id": "office-1", "product_id": c.plan["product_id"], "unit": c.plan["selling_unit"],
             "contact_purpose": "quote_request", "occurred_at": at}

    def send(body):
        return c.api.post(c.root + "/sandbox/commands", headers=c.owner["headers"], json=body)
    old = accepted(send(plain))
    assert not {"channel", "manual_consent"} & old["value"].keys()
    assert accepted(send(plain | {"channel": None, "manual_consent": None})) == old  # the same request as before the two fields existed
    said = c.body()["manual_consent"] | {"given_at": at}
    full = plain | {"request_id": uuid4().hex, "rfq_id": "office-2", "channel": "zalo", "manual_consent": said}
    assert send(full | {"contact_purpose": "none"}).status_code == 409
    saved = accepted(send(full))["value"]
    assert saved["channel"] == "zalo" and saved["manual_consent"]["granted"] is True


def test_the_ways_to_get_in_touch_mean_the_same_as_the_channels_of_a_source():
    from typing import get_args

    from app.intake_place_desk import Channel
    from app.intake_places import Contact

    assert set(get_args(Contact)) - set(get_args(Channel)) == {"showroom", "unknown"}

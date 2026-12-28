"""Signed, campaign-specific handoffs on SQLite and restricted PostgreSQL, using independently invited viewers."""
from datetime import datetime,timedelta,timezone
import os
from uuid import uuid4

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

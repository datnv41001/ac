"""AD-39, AD-42, AD-40: the customer's decision on a shared document comes back to the run and to the handoff screen of the agency."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from app import c3_assets, handoff_outcome, registry
from app.delivery import PLAN_FIELDS
from app.delivery_models import ClientReview
from app.knowledge_models import KnowledgeSnapshot
from app.models import Deliverable, utcnow
from app.workforce_gateway import CORE
from app.workforce_models import WorkforceRun
from app.workforce_worker import process_one
from c3_fixtures import capture, prepared
from c3_task_fixtures import internal_workspace
from campaign_planner_fixtures import CASES
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, revision
from scripts.provenance_chain import evaluate
from strategy_runtime_fixtures import INTENT, OBSERVATION, PRODUCT, SECOND_OBSERVATION, prepare_review
from test_channel_editions import lifecycle, sqlite_channel
from test_claim_desk import reader
from test_provenance_chain import chain
from test_review_changes import desk as review_desk  # noqa: F401
from test_strategy_runtime_handoff import terms
from test_workforce import LOCAL, call_model, submit_and_start, workforce  # noqa: F401

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)


class Journey:
    """One document of a real linear run (a notebook shop) and the people around it."""

    def __init__(self, api, fixture):
        self.api = api
        self.owner, self.alice, self.bob, self.base, self.root, self.scope, self.bind, _ = fixture
        self.editor = account(api, "HandoffEditor")
        invite_member(api, self.base, self.owner["headers"], self.editor["headers"], email=self.editor["email"], role="editor")
        self.run = submit_and_start(api, fixture)
        self.run_url = self.root + "/runs/" + self.run + "/handoff"

    def work(self):
        for _ in CORE:
            assert process_one(self.bind, self.scope, LOCAL, call_model)
        self.doc = self.base + "/deliverables/" + self.at_run()["document"]["id"]

    def at_run(self, who=None):
        return accepted(self.api.get(self.run_url, headers=(who or self.owner)["headers"]))

    def desk(self, who=None):
        return accepted(self.api.get(self.base + "/handoffs", headers=(who or self.owner)["headers"]))["items"]

    def qa(self, decision="approved"):
        report = accepted(self.api.get(self.doc, headers=self.owner["headers"]))["qa_evidence"]
        accepted(self.api.post(self.doc + "/review", headers=self.owner["headers"], json={
            "decision": decision, "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]}))

    def share(self):
        return create(self.api, self.doc + "/share", self.owner, {"expires_at": (utcnow() + timedelta(hours=4)).isoformat()})

    def edit(self, text):
        accepted(self.api.patch(self.doc + "/draft", headers=self.editor["headers"], json={"title": "Sổ tay A5", "client_preview": text}))

    def rights(self, who, **changes):
        accepted(self.api.put(self.base + f"/members/{who['id']}/review-rights", headers=self.owner["headers"],
                              json={"can_comment": True, "can_decide": True, **changes}))

    def decide(self, who, review, kind, note="", key=None, digest=None):
        return self.api.post(self.base + f"/reviews/{review['id']}/events", headers=who["headers"],
                             json={"kind": kind, "note": note, "digest": digest or review["digest"], "request_key": key or uuid4().hex})


@pytest.fixture
def journey(api, workforce):  # noqa: F811
    return Journey(api, workforce)


def test_the_customers_decision_reaches_the_run_and_the_editor(journey):
    j = journey
    assert (j.at_run()["state"], j.at_run()["document"]) == ("queued", None)
    j.work()
    assert j.at_run()["state"] == "awaiting_qa" and j.desk() == []  # nothing was handed over yet
    j.qa()
    assert j.at_run()["state"] == "qa_approved"
    v1 = j.share()
    sent = j.at_run()
    assert (sent["state"], sent["decision"], sent["returned"]) == ("with_customer", None, None)
    assert (sent["sent"]["review_id"], sent["sent"]["version"], sent["sent"]["revision"], sent["sent"]["digest"]) == (v1["id"], 1, 1, v1["digest"])

    # A customer without the right decides nothing, and nothing changes.
    for kind in ("approved", "rejected"):
        assert j.decide(j.alice, v1, kind, "Không đúng quy cách").status_code == 404
    j.rights(j.alice, can_decide=False)
    assert j.decide(j.alice, v1, "approved").status_code == 404
    assert j.decide(j.bob, v1, "approved").status_code == 404
    assert j.at_run() == sent
    j.rights(j.alice)
    assert j.decide(j.alice, v1, "rejected", "Sai số trang", digest="0" * 64).status_code == 409
    assert j.at_run() == sent

    began, reason, key = datetime.now(timezone.utc) - timedelta(seconds=5), "Sổ có 80 trang, bản này chưa ghi giá.", uuid4().hex
    for words in ("Đang xem", "Cho hỏi giá"):  # comments decide nothing and count nothing twice
        accepted(j.decide(j.alice, v1, "comment", words))
    assert j.at_run() == sent and j.desk() == [{key: value for key, value in sent.items() if key != "provenance"}]
    first = accepted(j.decide(j.alice, v1, "rejected", reason, key=key))
    back = j.at_run()
    assert back["state"] == "returned_by_customer" and back["run"] == {"id": j.run, "state": "awaiting_qa"}
    seen = back["decision"]
    assert (seen["kind"], seen["note"], seen["version"], seen["revision"], seen["digest"], seen["current"]) == ("rejected", reason, 1, 1, v1["digest"], True)
    assert (seen["by"]["id"], seen["by"]["email"], seen["by"]["client"]) == (j.alice["id"], j.alice["email"].lower(), "Client A")
    assert began <= datetime.fromisoformat(seen["at"]) <= datetime.now(timezone.utc) + timedelta(seconds=5)
    created_by = accepted(j.api.get(j.doc, headers=j.owner["headers"]))["created_by"]
    assert back["returned"] == {"reason": reason, "last_editor_id": created_by}  # nobody edited the document yet
    # The editor finds the same on the handoff screen and in the document. The address of the customer stays with approvers.
    row, = j.desk(j.editor)
    assert row["state"] == "returned_by_customer" and row["returned"]["reason"] == reason and row["run"]["id"] == j.run
    assert row["decision"] == seen | {"by": seen["by"] | {"email": None}}
    assert accepted(j.api.get(j.doc + "/handoff", headers=j.editor["headers"]))["decision"] == row["decision"]
    # The same answer sent twice is one decision.
    assert accepted(j.decide(j.alice, v1, "rejected", reason, key=key))["history"] == first["history"]
    assert j.at_run() == back

    j.edit("Sổ tay A5, 80 trang kẻ ngang, giá 20.000 đồng.")
    fixing = j.at_run()
    assert (fixing["state"], fixing["returned"], fixing["document"]["revision"]) == ("editing", None, 2)
    # The old decision keeps its version and its revision and is no longer the state of the document.
    assert fixing["decision"] == seen | {"current": False}
    # The audit log that names the revision of an earlier version is for approvers. An editor has the version, its digest and the reason.
    row, = j.desk(j.editor)
    assert row["decision"] == seen | {"current": False, "revision": None, "by": seen["by"] | {"email": None}}
    accepted(j.api.post(j.doc + "/submit", headers=j.editor["headers"]))
    assert j.at_run()["state"] == "awaiting_qa"
    j.qa()
    v2 = j.share()
    waiting = j.at_run()
    assert (waiting["state"], waiting["sent"]["version"], waiting["sent"]["revision"], waiting["decision"]["version"]) == ("with_customer", 2, 2, 1)
    accepted(j.decide(j.alice, v2, "approved"))
    done = j.at_run()
    assert (done["state"], done["returned"], done["decision"]["kind"], done["decision"]["version"], done["decision"]["revision"]) == (
        "customer_approved", None, "approved", 2, 2)


def test_the_list_of_runs_says_what_became_of_each_document(journey):
    j = journey

    def listed(who=None):
        row, = accepted(j.api.get(j.base + "/workforce/runs", headers=(who or j.owner)["headers"]))
        assert row["id"] == j.run
        assert row["outcome"] is None or not row["outcome"]["internal"] and set(row["outcome"]) == {"state", "version", "expires_at", "internal"}
        return row["state"], row["outcome"] and row["outcome"]["state"]

    assert listed() == ("queued", None)  # no document yet: the run is where its worker left it
    j.work()
    assert listed() == ("awaiting_qa", "awaiting_qa")
    j.qa()
    assert listed() == ("awaiting_qa", "qa_approved")
    v1 = j.share()
    viewer = reader(j.api, j.owner, "viewer")
    for person in (j.owner, j.editor, viewer):
        assert listed(person) == ("awaiting_qa", "with_customer")
    row, = accepted(j.api.get(j.base + "/workforce/runs", headers=viewer["headers"]))
    assert (row["outcome"]["version"], row["outcome"]["expires_at"]) == (1, j.at_run()["sent"]["expires_at"])
    j.rights(j.alice)
    accepted(j.decide(j.alice, v1, "changes_requested", "Thiếu giá bán"))
    assert listed(viewer) == ("awaiting_qa", "returned_by_customer") == ("awaiting_qa", j.at_run()["state"])
    j.edit("Sổ tay A5, 80 trang, giá 20.000 đồng.")
    assert listed() == ("awaiting_qa", "editing")
    accepted(j.api.post(j.doc + "/submit", headers=j.editor["headers"]))
    j.qa()
    v2 = j.share()
    assert listed() == ("awaiting_qa", "with_customer")  # the answer to the first version no longer counts
    accepted(j.decide(j.alice, v2, "approved"))
    assert listed(viewer) == ("awaiting_qa", "customer_approved") == ("awaiting_qa", j.at_run()["state"])
    j.edit("Sổ tay A5, 80 trang, giá 25.000 đồng.")
    assert listed(viewer) == ("awaiting_qa", "editing")  # the customer approved another text
    assert j.api.get(j.base + "/workforce/runs", headers=j.alice["headers"]).status_code == 404


def test_every_other_end_of_a_shared_version_has_its_own_state(journey):
    j = journey
    j.work()
    j.qa("rejected")
    assert j.at_run()["state"] == "returned_by_qa"
    j.edit("Sổ tay A5 cho sinh viên.")
    accepted(j.api.post(j.doc + "/submit", headers=j.editor["headers"]))
    from scripts.provenance_chain import handoff_link

    j.qa()
    document = accepted(j.api.get(j.doc, headers=j.owner["headers"]))
    v1 = j.share()
    assert (v1["version"], document["qa_approved_revision"]) == (1, 2)
    assert handoff_link(j.at_run(), {"id": j.run}, document, v1, None)["status"] == "verified"
    accepted(j.decide(j.editor, v1, "cancelled"))
    cancelled = j.at_run()
    assert handoff_link(cancelled, {"id": j.run}, document, v1, "cancelled")["status"] == "verified"
    assert (cancelled["state"], cancelled["decision"]) == ("share_cancelled", None)  # staff withdrew it; the customer decided nothing
    j.edit("Sổ tay A5 cho sinh viên, có tại quầy.")
    accepted(j.api.post(j.doc + "/submit", headers=j.editor["headers"]))
    j.qa()
    latest = accepted(j.api.get(j.doc, headers=j.owner["headers"]))
    v2 = j.share()
    assert (v2["version"], latest["qa_approved_revision"]) == (2, 3)
    current = j.at_run()
    assert handoff_link(current, {"id": j.run}, latest, v2, None)["status"] == "verified"
    stale = handoff_link(current, {"id": j.run}, document, v1, None)
    assert stale["status"] == stale["checks"]["sent.version"] == stale["checks"]["sent.revision"] == "mismatch"
    j.rights(j.alice)
    accepted(j.decide(j.alice, v2, "changes_requested", "Thêm địa chỉ quầy"))
    assert j.at_run()["returned"] == {"reason": "Thêm địa chỉ quầy", "last_editor_id": j.editor["id"]}
    # The document that waits for the editor comes before a newer one that waits for the customer.
    other = create(j.api, j.base + "/deliverables", j.editor, {"campaign_id": j.scope.campaign, "title": "Tờ rơi phòng khám",
                                                              "content": {"client_preview": "Đặt lịch trước 24 giờ."}})
    returned_doc, j.doc = j.doc, j.base + "/deliverables/" + other["id"]
    accepted(j.api.post(j.doc + "/submit", headers=j.editor["headers"]))
    j.qa()
    j.share()
    rows = j.desk()
    assert [(row["document"]["id"], row["state"]) for row in rows] == [(returned_doc.rsplit("/", 1)[1], "returned_by_customer"),
                                                                      (other["id"], "with_customer")]
    cut = accepted(j.api.get(j.base + "/handoffs?limit=1", headers=j.owner["headers"]))
    assert cut == {"items": rows[:1], "more": True, "next": "0:" + rows[0]["sent"]["review_id"]}
    assert accepted(j.api.get(j.base + "/handoffs?limit=2", headers=j.owner["headers"])) == {"items": rows, "more": False, "next": None}
    assert rows[1]["run"] is None and accepted(j.api.get(j.doc + "/handoff", headers=j.owner["headers"]))["provenance"]["dispatch"] is None


def test_a_decision_outlives_the_access_of_the_person_who_made_it(journey):
    j = journey
    j.work()
    j.qa()
    review = j.share()
    j.rights(j.alice)
    j.rights(j.alice, can_decide=False)  # granted and withdrawn again
    assert j.decide(j.alice, review, "approved").status_code == 404 and j.at_run()["state"] == "with_customer"
    j.rights(j.alice)
    accepted(j.decide(j.alice, review, "approved", "Đúng mẫu đã chọn"))
    before = j.at_run()
    assert before["decision"]["by"]["email"] == j.alice["email"].lower()
    removed = j.api.delete(j.base + f"/members/{j.alice['id']}/client-scope", headers=j.owner["headers"])
    assert removed.status_code == 204, removed.text
    after = j.at_run()
    # The address goes with the access; the id, the customer, the time and the version stay.
    assert after["state"] == "customer_approved" and after["decision"] == before["decision"] | {"by": before["decision"]["by"] | {"email": None}}
    for path in (j.run_url, j.doc + "/handoff", j.base + "/handoffs"):
        assert j.api.get(path, headers=j.alice["headers"]).status_code == 404


@SQLITE
def test_an_unanswered_version_past_its_deadline_is_not_shown_as_waiting(journey):
    j = journey
    j.work()
    j.qa()
    review = j.share()
    with Session(j.bind) as db:  # only the clock is moved: the same row, one day older
        row = db.get(ClientReview, review["id"])
        values = {"created_at": row.created_at - timedelta(days=1), "expires_at": row.expires_at - timedelta(days=1)}
        connection = db.connection()
        triggers = connection.exec_driver_sql("SELECT name, sql FROM sqlite_master WHERE type='trigger' AND tbl_name='client_reviews'").all()
        for name, _ in triggers:
            connection.exec_driver_sql(f"DROP TRIGGER {name}")
        connection.execute(ClientReview.__table__.update().where(ClientReview.id == review["id"]).values(**values))
        for _, sql in triggers:
            connection.exec_driver_sql(sql)
        db.commit()
    assert j.at_run()["state"] == "customer_deadline_passed" and j.desk()[0]["state"] == "customer_deadline_passed"


def test_only_the_staff_of_this_agency_read_the_handoff(journey):
    j = journey
    j.work()
    j.qa()
    j.share()
    stranger = account(j.api, "HandoffStranger")
    viewer = reader(j.api, j.owner, "viewer")
    routes = (j.run_url, j.doc + "/handoff", j.base + "/handoffs")
    foreign = "/api/tenants/" + stranger["tenant"]
    for route in routes:
        for person in (j.alice, j.bob, stranger):  # the customer of the document, another customer, another agency
            assert j.api.get(route, headers=person["headers"]).status_code == 404, route
        assert j.api.get(route).status_code == 401
        assert j.api.get(route, headers=viewer["headers"]).status_code == 200
    # The ids of this agency open nothing under another one, and unknown ids look the same.
    for path in ("/workforce/runs/" + j.run + "/handoff", "/deliverables/" + j.doc.rsplit("/", 1)[1] + "/handoff"):
        assert j.api.get(foreign + path, headers=stranger["headers"]).status_code == 404
    assert accepted(j.api.get(foreign + "/handoffs", headers=stranger["headers"])) == {"items": [], "more": False, "next": None}
    assert j.api.get(j.root + "/runs/" + str(uuid4()) + "/handoff", headers=j.owner["headers"]).status_code == 404


@SQLITE
@pytest.mark.parametrize("case", CASES[:2], ids=lambda c: c["id"])
def test_the_handoff_names_plan_dispatch_and_sent_version(api, workforce, monkeypatch, case):  # noqa: F811
    doc, snap, plan, editor, other, next_snap = sqlite_channel(api, workforce, monkeypatch, case)
    owner, buyer, _, base, *_, engine, _ = workforce
    did, viewer = doc.rsplit("/", 1)[1], reader(api, owner, "viewer")
    with Session(engine) as db:
        # The queue path writes this commission on the run (campaign_planner.execution_terms); SQLite has no registry to queue with.
        run = db.scalar(select(WorkforceRun).filter_by(deliverable_id=did))
        run.knowledge = {**run.knowledge, "campaign_commission": {"plan_id": plan["id"], "revision": plan["revision"], "plan_digest": plan["digest"]}}
        rid = run.id
        db.commit()
    seen = []

    def look(owner, buyer, _, shared, plan):
        found = accepted(api.get(base + "/workforce/runs/" + rid + "/handoff", headers=owner["headers"]))
        assert found == accepted(api.get(doc + "/handoff", headers=owner["headers"]))
        trace = found["provenance"]
        assert found["state"] == "customer_approved" and found["decision"]["by"]["id"] == buyer["id"]
        assert {field: trace["plan"][field] for field in PLAN_FIELDS} == {field: plan[field] for field in PLAN_FIELDS}
        assert trace["plan"]["approval"]["actor"] == owner["id"] and set(trace["plan"]) == {*PLAN_FIELDS, "approval"}
        assert trace["dispatch"]["receipt_id"] and trace["dispatch"]["manifest_digest"] == snap["digest"] and trace["dispatch"]["actor"] == owner["id"]
        assert trace["recipient_version"] == {"kind": "customer", **found["sent"]}
        assert (trace["recipient_version"]["review_id"], trace["recipient_version"]["digest"]) == (shared["id"], shared["digest"])
        # An editor may not read the restricted plan and receipt: the pointer of the plan is there, its text and its approval are not.
        reduced = accepted(api.get(doc + "/handoff", headers=editor["headers"]))["provenance"]
        assert reduced["plan"] == {"id": plan["id"], "revision": plan["revision"], "digest": plan["digest"], "approval": None} and reduced["dispatch"] is None
        assert reduced["recipient_version"] == trace["recipient_version"]
        watcher = accepted(api.get(doc + "/handoff", headers=viewer["headers"]))
        assert watcher["provenance"] == reduced and (watcher["state"], watcher["decision"]["by"]["email"]) == ("customer_approved", None)
        # The customer reads the six public fields of the plan with the document, and no plan, run or handoff of the agency.
        customer = accepted(api.get(base + "/reviews/" + shared["id"], headers=buyer["headers"]))
        assert customer["plan"] == {field: plan[field] for field in PLAN_FIELDS} and "budget_vnd" in plan
        for path in ("/campaigns/" + plan["campaign_id"] + "/engine/planner", "/workforce/runs/" + rid, "/workforce/runs/" + rid + "/handoff"):
            assert api.get(base + path, headers=buyer["headers"]).status_code == 404, path
        seen.append(True)

    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, look, next_snap)
    assert seen
    # The document was saved again and the campaign got a newer approved plan. The run still names the plan it was made from.
    later = accepted(api.get(doc + "/handoff", headers=owner["headers"]))
    assert (later["provenance"]["plan"]["id"], later["provenance"]["plan"]["revision"]) == (plan["id"], 1)
    assert later["state"] == "awaiting_qa" and (later["decision"]["kind"], later["decision"]["current"]) == ("approved", False)


@SQLITE
def test_the_internal_content_handoff_names_the_same_three_links(api, monkeypatch):
    owner, base, client, brand, campaign = internal_workspace(api)
    reviewer, recipient = reader(api, owner, "admin"), reader(api, owner, "admin")
    task = accepted(api.post(base + "/workforce/internal-tasks", headers=owner["headers"], json={"key": uuid4().hex, "campaign_id": campaign, "intent": INTENT}))
    facts = [{"wording": text, "qualifiers": [], "excerpt": text} for text in (OBSERVATION, PRODUCT, SECOND_OBSERVATION)]
    state = prepared(api, owner, base, client, brand, campaign, task["id"], c3_assets.RESEARCH, case=dict(
        product=INTENT["product"], audience=INTENT["audience"], locale=INTENT["locale"], region=INTENT["region"], channel=INTENT["channel"],
        objective=INTENT["purpose"], sku="TRAY-2", facts=facts))
    guide = revision(api, owner, state["path"], "handoff-guidance", "guidelines", {"guidance": "Use the approved product description."})
    state["params"]["guidelines"] = guide["id"]
    snap = capture(api, owner, state)
    engine_url = base + "/campaigns/" + campaign + "/engine"
    for number, days in enumerate((7, 14)):  # two approved revisions; the run is made from the second
        plan = accepted(api.post(engine_url + "/plans", headers=owner["headers"], json={
            "manifest_ids": [snap["id"]], "budget_vnd": 500000, "duration_days": days, "expected_revision": number, "key": uuid4().hex}))
        accepted(api.post(engine_url + "/plans/" + plan["id"] + "/approve", headers=owner["headers"], json={"expected_digest": plan["digest"], "key": uuid4().hex}))
    ctx = seeded(api, monkeypatch, owner, base, client, brand, campaign, task, snap, plan)
    ctx.update(author=owner, reviewer=reviewer, recipient=recipient, mandate=revision(api, owner, state["path"], "handoff-mandate", "qualification", {
        "approver_id": reviewer["id"], "category": "unclassified", "basis": "Synthetic independent research review.",
        "valid_until": "2099-01-01T00:00:00Z"}, visibility="restricted"))
    prepare_review(api, ctx)
    endpoint, qa = ctx["studio"] + "/content-handoff", reviewer["headers"]
    ready = accepted(api.get(endpoint, headers=qa))
    assert ready["status"] == "needs_decision"
    assert ready["provenance"]["recipient_version"] is None  # nobody received it yet
    assert (ready["provenance"]["plan"]["id"], ready["provenance"]["plan"]["digest"], ready["provenance"]["plan"]["duration_days"]) == (plan["id"], plan["digest"], 14)
    assert ready["provenance"]["dispatch"]["manifest_digest"] == snap["digest"] and ready["provenance"]["qa_receipt"]
    decided = accepted(api.post(endpoint, headers=qa, json=terms(ready, ctx)))
    after = accepted(api.get(endpoint, headers=qa))
    version = after["provenance"]["recipient_version"]
    assert version == {"kind": "content_commission", "receipt_id": decided["decision"]["receipt_id"], "at": decided["decision"]["at"],
                       "recipient_id": recipient["id"], "revision": ready["revision"], "digest": ready["content_digest"]}
    # The recipient of the commission still reads none of it, and neither does the author.
    for person in (recipient, owner):
        assert accepted(api.get(endpoint, headers=person["headers"]))["provenance"] == {}


def seeded(api, monkeypatch, owner, base, client, brand, campaign, task, snap, plan):
    """The finished run of an internal task with the queue receipt. PostgreSQL drives the real queue and worker (commission_lab)."""
    from app import c3_boundaries
    from app.database import get_db
    from app.knowledge_store import Store
    from app.main import app
    from app.models import User
    binding = {"workflow": c3_assets.RESEARCH, "manifest_digest": "e" * 64}
    monkeypatch.setattr(registry, "pin", lambda *args: binding)
    sessions = app.dependency_overrides[get_db]()
    db = next(sessions)
    try:
        doc = Deliverable(tenant_id=owner["tenant"], campaign_id=campaign, title=INTENT["product"], content={"client_preview": INTENT["product"]},
                          created_by=owner["id"])
        db.add(doc)
        db.flush()
        run = WorkforceRun(tenant_id=owner["tenant"], client_id=client, brand_id=brand, campaign_id=campaign, brief_id=task["id"], deliverable_id=doc.id,
                           plan=[], budget_microusd=0, state="awaiting_qa",
                           knowledge={"title": INTENT["product"], "internal_task": True, "registry": binding, "c3_projection": snap["projection"], "sources": {},
                                      "c3_manifest": {"id": snap["id"], "digest": snap["digest"]},
                                      "campaign_commission": {"plan_id": plan["id"], "revision": plan["revision"], "plan_digest": plan["digest"]}})
        db.add(run)
        db.flush()
        store = Store(db, db.get(User, owner["id"]), owner["tenant"], client, brand, write=True)
        c3_boundaries.record(store, db.get(KnowledgeSnapshot, snap["id"]), "queue", "queue:" + run.id, {"run_id": run.id, "manifest_digest": snap["digest"]})
        path = base + "/deliverables/" + doc.id
        db.commit()
    finally:
        sessions.close()
    return {"doc": path, "studio": path + "/studio"}


def test_a_document_counts_as_shared_or_approved_only_with_the_text_it_had_then():
    doc = SimpleNamespace(status="shared", qa_revision=3, qa_approved_revision=3, qa_approved_digest="a")
    assert handoff_outcome.state(doc, "a", "a", "approved") == "customer_approved"
    assert handoff_outcome.state(doc, "b", "a", "approved") == "awaiting_qa"
    doc.status = "approved"
    assert handoff_outcome.state(doc, "a", None, None) == "qa_approved" and handoff_outcome.state(doc, "b", None, None) == "awaiting_qa"
    doc.qa_revision = 4
    assert handoff_outcome.state(doc, "a", None, None) == "awaiting_qa"


@pytest.mark.parametrize("kind,state", [("approved", "customer_approved"), ("changes_requested", "returned_by_customer"), (None, "with_customer")])
def test_the_chain_checker_compares_the_answer_with_the_stored_decision(kind, state):
    def link(facts):
        return next(row for row in evaluate(facts) if row["id"] == "run_state_reflects_result")["status"]

    facts = chain()
    facts["database"]["entry"] = kind
    assert link(facts) == "missing"  # no answer of the product in the evidence: still a gap
    answer = {"state": state, "document": {"id": "doc"}, "run": {"id": "run"},
              "sent": {"review_id": "review", "version": 2, "revision": 3, "digest": facts["database"]["review"]["digest"]}}
    facts["evidence"]["handoff"] = answer
    assert link(facts) == "verified"
    for wrong in ({"state": "awaiting_qa"}, {"document": {"id": "other"}}, {"sent": {"review_id": "review", "digest": "0" * 64}}):
        facts["evidence"]["handoff"] = answer | wrong
        assert link(facts) == "mismatch"


def _feedback_page(api, desk, **params):
    return accepted(api.get(desk.base + "/handoffs", headers=desk.editor["headers"], params=params))


def _other_feedback_document(api, agency, desk, title):
    campaign = sorted(agency[2][1][1]["campaigns"])[0]
    doc = create(api, desk.base + "/deliverables", desk.editor, {
        "campaign_id": campaign, "title": title, "content": {"client_preview": "Chọn gỗ cho phòng ngủ."}})
    return desk.share(desk.base + "/deliverables/" + doc["id"])


def test_handoffs_searches_literal_titles_and_the_last_customer_decision_even_after_resending(api, agency, review_desk):  # noqa: F811
    desk = review_desk
    title = "Bảng mẫu A_1"
    path = desk.draft((title, "Chọn gạch cho phòng khách."))
    first = desk.share(path)
    accepted(desk.decide(desk.alice, first, "changes_requested", note="Sửa chiết khấu 25% cho đại lý."))
    desk.edit(path, title, "Chọn gạch chống trơn cho phòng khách.")
    latest = desk.share(path)
    accepted(desk.decide(desk.alice, latest, "comment", note="Trao đổi nội bộ"))
    other = _other_feedback_document(api, agency, desk, "Bảng mẫu AX1")
    accepted(desk.decide(desk.bob, other, "approved", note="Đã xem 250 sản phẩm."))

    def matches(**params):
        page = _feedback_page(api, desk, **params)
        assert page["more"] is False and page["next"] is None
        return {row["document"]["id"] for row in page["items"]}

    did = first["deliverable_id"]
    assert matches(q="A_1") == matches(q="25%") == {did}
    assert matches(q="Bảng mẫu") == {did, other["deliverable_id"]}
    assert matches(client_id=other["client_id"], q="Bảng mẫu") == {other["deliverable_id"]}
    assert matches(client_id=other["client_id"], q="25%") == matches(q="Trao đổi nội bộ") == set()
    [found] = _feedback_page(api, desk, q="25%")["items"]
    assert found["sent"]["review_id"] == latest["id"] and found["decision"]["review_id"] == first["id"]
    assert not found["decision"]["current"] and found["state"] == "with_customer"
    accepted(desk.decide(desk.alice, latest, "approved", note="Đúng màu đã chọn."))
    assert matches(q="25%") == set()
    assert matches(q="Đúng màu") == matches(q="dung MAU") == {did}
    for params in ({"limit": 101}, {"limit": 0}, {"q": "x" * 161}, {"q": "a\x00b"}):
        assert api.get(desk.base + "/handoffs", headers=desk.editor["headers"], params=params).status_code == 422


def test_handoffs_page_across_equal_timestamps_and_recheck_the_cursor_scope(api, agency, review_desk):  # noqa: F811
    from sqlalchemy import event

    desk = review_desk
    old = desk.share(desk.draft(("Tờ gấp", "Mẫu cần sửa.")))
    accepted(desk.decide(desk.alice, old, "rejected", note="Thiếu mã sản phẩm."))
    instant = utcnow()

    def tie(mapper, connection, review):
        review.created_at = instant

    event.listen(ClientReview, "before_insert", tie)
    try:
        a = desk.share(desk.draft(("Bảng mẫu", "Mẫu thứ nhất.")))
        b = _other_feedback_document(api, agency, desk, "Bảng mẫu")
    finally:
        event.remove(ClientReview, "before_insert", tie)
    all_rows = _feedback_page(api, desk)["items"]
    assert len(all_rows) == 3 and all_rows[0]["document"]["id"] == old["deliverable_id"]
    assert all_rows[0]["state"] == "returned_by_customer"
    assert all_rows[1]["sent"]["at"] == all_rows[2]["sent"]["at"]
    assert {r["document"]["id"] for r in all_rows[1:]} == {a["deliverable_id"], b["deliverable_id"]}
    page = _feedback_page(api, desk, limit=1)
    for row in all_rows[:-1]:
        assert page["items"] == [row] and page["more"] and page["next"]
        page = _feedback_page(api, desk, limit=1, cursor=page["next"])
    assert page == {"items": all_rows[-1:], "more": False, "next": None}
    assert _feedback_page(api, desk, limit=1, q="Bảng mẫu")["items"] == all_rows[1:2]

    endpoint = desk.base + "/handoffs"
    cursor = "0:" + old["id"]
    for params in ({"cursor": cursor, "client_id": b["client_id"]}, {"cursor": cursor, "q": "Bảng mẫu"}, {"cursor": str(uuid4())}):
        assert api.get(endpoint, headers=desk.editor["headers"], params=params).status_code == 422
    pending = next(review for review in (a, b) if review["id"] == all_rows[1]["sent"]["review_id"])
    reader = desk.alice if pending is a else desk.bob
    accepted(desk.decide(reader, pending, "changes_requested", note="Bổ sung kích thước."))
    assert api.get(endpoint, headers=desk.editor["headers"], params={"cursor": "1:" + pending["id"]}).status_code == 422
    outsider = account(api, "OtherAgency")
    for actor in (desk.alice, desk.bob, outsider):
        assert api.get(endpoint, headers=actor["headers"], params={"cursor": cursor}).status_code == 404
    foreign = "/api/tenants/" + outsider["tenant"]
    assert api.get(foreign + "/handoffs", headers=outsider["headers"], params={"cursor": cursor}).status_code == 422
    away = create(api, foreign + "/clients", outsider, {"name": "Another client"})
    for client_id in (away["id"], str(uuid4())):
        assert _feedback_page(api, desk, client_id=client_id) == {"items": [], "more": False, "next": None}

    revised = accepted(api.post(desk.base + "/reviews/" + old["id"] + "/resend", headers=desk.owner["headers"], json={
        "expected_revision": 1, "digest": old["digest"], "expires_at": (utcnow() + timedelta(days=1)).isoformat(),
        "message": "Đề nghị xem lại.", "request_key": uuid4().hex}))
    assert api.get(endpoint, headers=desk.editor["headers"], params={"cursor": cursor}).status_code == 422
    [again] = _feedback_page(api, desk, q="thieu ma")["items"]
    assert again["sent"]["review_id"] == revised["id"] and again["decision"]["review_id"] == old["id"]


@SQLITE
def test_an_internal_guide_producer_is_excluded_before_handoff_search(journey):
    from app.product_guide_runtime import RELEASE

    j = journey
    j.work()
    j.qa()
    shared = j.share()
    assert j.desk(j.editor)
    # Simulate a historical inconsistency on the disposable database only.
    with Session(j.bind) as db:
        run = db.get(WorkforceRun, j.run)
        run.knowledge = {**run.knowledge, "registry": {"workflow": RELEASE}}
        db.commit()
    assert not j.desk(j.editor)
    for params in ({"q": shared["title"]}, {"client_id": shared["client_id"]}):
        assert accepted(j.api.get(j.base + "/handoffs", params=params, headers=j.editor["headers"])) == {"items": [], "more": False, "next": None}
    assert j.api.get(j.base + "/handoffs", params={"cursor": "1:" + shared["id"]}, headers=j.editor["headers"]).status_code == 422


def test_handoffs_classify_an_unanswered_share_at_the_exact_deadline(api, review_desk, monkeypatch):  # noqa: F811
    desk = review_desk
    closed = desk.share(desk.draft(("Tài liệu đã duyệt", "Màu gỗ tự nhiên.")))
    accepted(desk.decide(desk.alice, closed, "approved", note="Đồng ý mẫu này."))
    pending = desk.share(desk.draft(("Tài liệu chờ duyệt", "Màu gạch nhạt.")))
    accepted(desk.decide(desk.alice, pending, "comment", note="Đang đọc bản gửi."))
    deadline = handoff_outcome.as_utc(datetime.fromisoformat(pending["expires_at"]))
    now = deadline - timedelta(microseconds=1)
    monkeypatch.setattr(handoff_outcome, "utcnow", lambda: now)

    def check(wanted, excluded):
        [item] = _feedback_page(api, desk, state=wanted)["items"]
        assert item["sent"]["review_id"] == pending["id"] and item["state"] == wanted
        assert item["decision"] is None
        assert _feedback_page(api, desk, state=excluded) == {"items": [], "more": False, "next": None}
        assert {r["sent"]["review_id"]: r["state"] for r in _feedback_page(api, desk)["items"]} == {
            pending["id"]: wanted, closed["id"]: "customer_approved"}

    check("with_customer", "customer_deadline_passed")
    now = deadline
    check("customer_deadline_passed", "with_customer")
    url = desk.base + "/handoffs"
    params = {"state": "with_customer", "cursor": "2:" + pending["id"]}
    assert api.get(url, headers=desk.editor["headers"], params=params).status_code == 422
    assert api.get(url, headers=desk.editor["headers"], params={"state": "not_a_state"}).status_code == 422

    # Simulate an approval arriving between selecting keys and reading the current decision.
    load_views = handoff_outcome.views

    def just_approved(*args, **kwargs):
        items = load_views(*args, **kwargs)
        [item] = items
        item.update(state="customer_approved", decision={"kind": "approved", "review_id": pending["id"]})
        return items

    now = deadline - timedelta(microseconds=1)
    monkeypatch.setattr(handoff_outcome, "views", just_approved)
    result = api.get(url, headers=desk.editor["headers"], params={"q": "Tài liệu chờ duyệt"})
    assert result.status_code == 409


def test_handoffs_filter_returns_before_paging_and_stop_counting_the_old_decision_after_resend(api, agency, review_desk):  # noqa: F811
    desk = review_desk
    first = desk.share(desk.draft(("Bảng mẫu", "Màu gạch.")))
    second = _other_feedback_document(api, agency, desk, "Bảng mẫu")
    accepted(desk.decide(desk.alice, first, "rejected", note="Thiếu mã gạch."))
    accepted(desk.decide(desk.bob, second, "changes_requested", note="Thiếu mã gỗ."))
    state = "returned_by_customer"
    page = _feedback_page(api, desk, state=state, limit=1)
    assert page["more"] and page["next"] and len(page["items"]) == 1
    last = _feedback_page(api, desk, state=state, limit=1, cursor=page["next"])
    assert not last["more"] and last["next"] is None and len(last["items"]) == 1
    rows = page["items"] + last["items"]
    assert {row["sent"]["review_id"] for row in rows} == {first["id"], second["id"]}
    assert all(row["state"] == state and row["decision"]["by"]["email"] is None for row in rows)
    endpoint = desk.base + "/handoffs"
    assert api.get(endpoint, headers=desk.editor["headers"], params={"state": "with_customer", "cursor": page["next"]}).status_code == 422
    for actor in (desk.alice, desk.bob, account(api, "OtherAgency")):
        assert api.get(endpoint, headers=actor["headers"], params={"state": state}).status_code == 404
    filters = {"client_id": first["client_id"], "q": "thieu ma", "limit": 1}
    [mine] = _feedback_page(api, desk, state=state, **filters)["items"]
    assert mine["sent"]["review_id"] == first["id"]
    resent = accepted(api.post(desk.base + "/reviews/" + first["id"] + "/resend", headers=desk.owner["headers"], json={
        "expected_revision": 1, "digest": first["digest"], "expires_at": (utcnow() + timedelta(days=1)).isoformat(),
        "message": "Đề nghị xem lại.", "request_key": uuid4().hex}))
    assert _feedback_page(api, desk, state=state, **filters) == {"items": [], "more": False, "next": None}
    [waiting] = _feedback_page(api, desk, state="with_customer", **filters)["items"]
    assert waiting["sent"]["review_id"] == resent["id"] and waiting["decision"]["review_id"] == first["id"]
    assert not waiting["decision"]["current"] and waiting["returned"] is None
    assert _feedback_page(api, desk, state="with_customer", limit=1) == {"items": [waiting], "more": False, "next": None}
    [remaining] = _feedback_page(api, desk, state=state)["items"]
    assert remaining["sent"]["review_id"] == second["id"]


def test_handoffs_waiting_page_by_deadline_then_receipt_and_recheck_resends(api, agency, review_desk, monkeypatch):  # noqa: F811
    desk = review_desk
    title = "Bảng mẫu"
    # Only the fixture's requested deadlines are controlled. The API writes all three receipts.
    start = utcnow()
    with monkeypatch.context() as deadlines:
        deadlines.setattr("test_review_changes.utcnow", lambda: start)
        early = desk.share(desk.draft((title, "Màu gạch nhạt.")))
        deadlines.setattr("test_review_changes.utcnow", lambda: start + timedelta(hours=1))
        left = desk.share(desk.draft((title, "Màu gạch đậm.")))
        right = _other_feedback_document(api, agency, desk, title)
    assert early["expires_at"] < left["expires_at"] == right["expires_at"]
    tied = sorted([left["id"], right["id"]])
    filters = {"state": "with_customer", "q": "bang mau"}

    def ids(**params):
        return [row["sent"]["review_id"] for row in _feedback_page(api, desk, **params)["items"]]

    assert ids(**filters) == [early["id"], *tied]
    assert ids(**filters, client_id=early["client_id"]) == [early["id"], left["id"]]
    first = _feedback_page(api, desk, **filters, limit=1)
    assert first["more"] and first["next"] == "2:" + early["id"]
    assert [r["sent"]["review_id"] for r in first["items"]] == [early["id"]]
    second = _feedback_page(api, desk, **filters, limit=1, cursor=first["next"])
    assert second["more"] and second["next"] and [r["sent"]["review_id"] for r in second["items"]] == tied[:1]
    last = _feedback_page(api, desk, **filters, limit=1, cursor=second["next"])
    assert not last["more"] and last["next"] is None and [r["sent"]["review_id"] for r in last["items"]] == tied[1:]

    endpoint = desk.base + "/handoffs"
    params = {**filters, "cursor": first["next"]}
    ordinary = _feedback_page(api, desk, q=filters["q"], limit=1)
    assert ordinary["next"] == "1:" + ordinary["items"][0]["sent"]["review_id"]
    for invalid in ({"q": filters["q"], "cursor": first["next"]}, {**filters, "cursor": ordinary["next"]}):
        assert api.get(endpoint, headers=desk.editor["headers"], params=invalid).status_code == 422
    for actor in (desk.alice, desk.bob, account(api, "OtherAgency")):
        assert api.get(endpoint, headers=actor["headers"], params=params).status_code == 404
    assert api.get(endpoint, headers=desk.editor["headers"], params={**params, "client_id": right["client_id"]}).status_code == 422
    with monkeypatch.context() as deadline:
        expires = handoff_outcome.as_utc(datetime.fromisoformat(early["expires_at"]))
        deadline.setattr(handoff_outcome, "utcnow", lambda: expires)
        assert api.get(endpoint, headers=desk.editor["headers"], params=params).status_code == 422
        assert ids(**filters) == tied

    accepted(desk.decide(desk.alice, early, "changes_requested", note="Cần bổ sung mã gạch."))
    assert ids(**filters) == tied
    resent = accepted(api.post(desk.base + "/reviews/" + early["id"] + "/resend", headers=desk.owner["headers"], json={
        "expected_revision": 1, "digest": early["digest"], "expires_at": (start + timedelta(days=1)).isoformat(),
        "message": "Mời xem lại mẫu.", "request_key": uuid4().hex}))
    assert api.get(endpoint, headers=desk.editor["headers"], params=params).status_code == 422
    assert ids(**filters) == [*tied, resent["id"]]
    assert ids(**filters, cursor=second["next"]) == [tied[1], resent["id"]]
    assert ids()[0] == resent["id"]  # Unfiltered history still lists the latest share first.

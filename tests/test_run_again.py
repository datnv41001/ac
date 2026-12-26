"""An action that used up its attempts runs again only after a person with the right decided it: a new target or a repeated authorization
opens a fresh, recorded budget, and the old attempts stay readable. A sent document whose deadline passed or that was refused is sent again
as the same revision with the same digest and the same QA."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from agency_fixtures import account, make_client_data
from app import c3_assets, delivery, run_again
from app.database import Base, get_db
from app.main import app
from app.models import utcnow
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_action_outlook import Dispatcher, refusals
from test_channel_editions import commission, sqlite_channel
from test_claim_desk import reader
from test_effect_preview import Gateway
from test_handoff_outcome import SQLITE, Journey
from test_registry import PG, pool as registry_pool
from test_studio_postgres import agency_draft
from test_workforce import workforce as workforce_fixture

pool = registry_pool
workforce = workforce_fixture


@pytest.fixture
def client(tmp_path):
    """The SQLite arm on a file: two people at the same moment need two connections, the shared one of the common fixture mixes them."""
    db = create_engine("sqlite:///" + (tmp_path / "again.sqlite").as_posix(), connect_args={"check_same_thread": False, "timeout": 20})

    @event.listens_for(db, "connect")
    def configure(conn, _):
        conn.execute("pragma foreign_keys=on")
        conn.execute("pragma journal_mode=wal")

    def session():
        with Session(db) as opened:
            yield opened

    Base.metadata.create_all(db)
    app.dependency_overrides[get_db] = session
    try:
        with TestClient(app) as opened:
            yield opened
    finally:
        app.dependency_overrides.pop(get_db)
        db.dispose()


# ---- actions ----

def row_of(desk, action):
    return next(a for a in desk.view()["actions"] if a["id"] == action)


def budget_of(desk, action, by=None):
    return accepted(desk.api.get(desk.root + "/sandbox", headers=(by or desk.owner)["headers"]))["attempt_budgets"].get(action)


def read(desk, action):
    """What a decision on this action names: the target and the revision that are on the screen now."""
    row = row_of(desk, action)
    return {"expected_revision": row["revision"], **({"target_digest": row["target"]["capability_digest"]} if row["target"] else {})}


def use_up(desk, action, **fields):
    for _ in range(3):
        desk.send("execute", action, outcome="temporary_failure", **fields)
    refused(desk, "execute", action, "no longer retryable", **fields)


def refused(desk, kind, action, reason, code=409, **fields):
    before = desk.view()
    detail = desk.send(kind, action, code=code, **fields)["detail"]
    assert reason in detail, detail
    after = desk.view()
    assert (after["receipts"], after["actions"]) == (before["receipts"], before["actions"])


def a_new_target_opens_a_fresh_budget(desk, monkeypatch):
    desk.authorized("post")
    use_up(desk, "post")
    first = row_of(desk, "post")
    assert (first["state"], first["attempts"]) == ("failed", 3)
    moved = desk.send("retarget_action", "post", target=desk.target("social", "scheduled"), **read(desk, "post"))["value"]
    assert moved["state"] == "scheduled"
    # the move alone runs nothing: neither the mover nor the scheduler can authorize it, and the dispatcher has nothing to do
    timer = Dispatcher(desk, monkeypatch)
    assert timer.ready() == [] and timer.run("post", 409)
    refused(desk, "authorize", "post", "different campaign approver", **read(desk, "post"))
    desk.send("authorize", "post", by=desk.authorizer, **read(desk, "post"))
    desk.preview("post")
    assert timer.ready() == ["post"]
    done = timer.run("post", 200)["value"]
    assert (done["state"], done["attempts"], done["sandbox_output"]["destination"]) == ("executed", 1, "sandbox_social")
    # the old attempts keep their number, their target and the people who decided
    old, = done["earlier_attempts"]
    assert (old["number"], old["used"], old["limit"], old["destination"], old["authorized_by"]) == (1, 3, 3, "sandbox_page", desk.authorizer["id"])
    assert (old["closed_by"], old["closed_with"]) == (desk.owner["id"], "retarget_action") and old["closed_at"] <= done["executed_at"]
    assert (done["attempt_budget"]["number"], done["attempt_budget"]["limit"], done["attempt_budget"]["opened_by"]) == (2, 3, desk.authorizer["id"])
    kinds = [r["kind"] for r in desk.view()["receipts"] if r["entity_id"] == "post"]
    assert kinds == ["schedule", "authorize", *["execute"] * 3, "retarget_action", "authorize", "preview_action", "execute"]


def a_repeated_authorization_opens_a_fresh_budget(desk, monkeypatch):
    desk.authorized("page")
    desk.send("execute", "page", outcome="temporary_failure")
    # attempts are left: nothing to open, and a second authorization is no way to collect more of them
    refused(desk, "authorize", "page", "", by=desk.authorizer, **read(desk, "page"))
    assert budget_of(desk, "page") is None
    for _ in range(2):
        desk.send("execute", "page", outcome="temporary_failure")
    refused(desk, "execute", "page", "no longer retryable")
    # the screen says who may open it, in the words of the refusal
    assert budget_of(desk, "page", desk.authorizer)["refusal"] is None
    seen = budget_of(desk, "page")
    assert (seen["number"], seen["used"], seen["limit"]) == (1, 3, 3) and "different campaign approver" in seen["refusal"]
    refused(desk, "authorize", "page", seen["refusal"], **read(desk, "page"))
    # the decision names the state that was read
    stale = read(desk, "page")
    refused(desk, "authorize", "page", "revision", by=desk.authorizer, target_digest=stale["target_digest"])
    refused(desk, "authorize", "page", "changed after you read it", by=desk.authorizer, **stale | {"expected_revision": stale["expected_revision"] - 1})
    key = uuid4().hex
    again = desk.send("authorize", "page", by=desk.authorizer, key=key, **stale)
    assert desk.send("authorize", "page", by=desk.authorizer, key=key, **stale) == again  # a lost answer opens one budget, not two
    assert (again["value"]["state"], again["value"]["attempts"], again["value"]["attempt_budget"]["number"]) == ("authorized", 0, 2)
    assert again["value"]["authorization"] != row_of(desk, "page").get("earlier_attempts")[0]["authorization"]
    # the second budget ends like the first; the old click does not open a third
    use_up(desk, "page")
    refused(desk, "authorize", "page", "changed after you read it", by=desk.authorizer, **stale)
    desk.role(desk.authorizer, "viewer")
    desk.send("authorize", "page", by=desk.authorizer, code=404, **read(desk, "page"))
    desk.role(desk.authorizer, "admin")
    desk.send("authorize", "page", by=desk.reviewer, **read(desk, "page"))
    done = desk.send("execute", "page")["value"]
    assert (done["state"], done["attempts"], done["attempt_budget"]["number"]) == ("executed", 1, 3)
    assert [(old["number"], old["used"], old["closed_by"]) for old in done["earlier_attempts"]] == [
        (1, 3, desk.authorizer["id"]), (2, 3, desk.reviewer["id"])]
    refused(desk, "authorize", "page", "", by=desk.authorizer, **read(desk, "page"))  # what ran stays done
    assert budget_of(desk, "page") is None


def two_people_at_once(desk, send):
    """The two requests start together; the answers are sorted by their code."""
    gate = Barrier(2)

    def go(who):
        gate.wait()
        return send(who)

    with ThreadPoolExecutor(2) as workers:
        answers = [job.result() for job in [workers.submit(go, who) for who in (desk.owner, desk.authorizer)]]
    return sorted(answers, key=lambda answer: answer.status_code)


def two_people_move_it_at_once(desk, monkeypatch):
    asset = desk.assets["landing"]
    desk.authorized("aimed")
    use_up(desk, "aimed")
    # booked before targets existed: there is no target digest that could tell the two moves apart
    desk.send("schedule", "plain", deliverable_id=asset["deliverable_id"], expected_revision=asset["revision"], cost_vnd=0,
              expected_digest=asset["document_digest"], due_at=(datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat())
    desk.send("authorize", "plain", by=desk.authorizer)
    for action, place in (("aimed", "landing"), ("plain", "social")):  # the same target again, and a first target
        seen, before = read(desk, action), len(desk.view()["receipts"])

        def move(who):
            return desk.api.post(desk.root + "/sandbox/commands", headers=who["headers"], json={
                "kind": "retarget_action", "request_id": uuid4().hex, "plan_id": desk.plan["id"], "action_id": action, "target": desk.target(place), **seen})

        won, lost = two_people_at_once(desk, move)
        assert (won.status_code, lost.status_code) == (200, 409), (won.text, lost.text)
        assert "changed after you read it" in lost.json()["detail"]
        assert row_of(desk, action) == won.json()["value"] and len(desk.view()["receipts"]) == before + 1
        # a caller that names nothing does not undo the move of a colleague
        other = desk.authorizer if won.json()["actor"] == desk.owner["id"] else desk.owner
        refused(desk, "retarget_action", action, "revision", by=other, target=desk.target("seo"))
    assert len(row_of(desk, "aimed")["earlier_attempts"]) == 1


def the_budget_keeps_its_scope(desk, monkeypatch):
    desk.authorized("scoped")
    use_up(desk, "scoped")
    seen = read(desk, "scoped")
    elsewhere = desk.base + "/campaigns/" + sorted(make_client_data(desk.api, desk.base, desk.owner, "RunAgain")["campaigns"])[0]
    for kind, fields in (("authorize", {}), ("retarget_action", {"target": desk.target("social")})):
        for person in (reader(desk.api, desk.owner, "editor"), account(desk.api, "RunAgainB")):
            desk.send(kind, "scoped", by=person, code=404, **seen, **fields)
        answer = desk.send(kind, "scoped", by=desk.authorizer, root=elsewhere, code=404 if kind != "authorize" else 409, **seen, **fields)
        assert "scoped" not in str(answer)
    for wrong in (-1, "1", True):
        desk.send("authorize", "scoped", by=desk.authorizer, code=422, **seen | {"expected_revision": wrong})
    # the independent approval of the content still counts, on the screen and at the click
    desk.role(desk.reviewer, "viewer")
    why = budget_of(desk, "scoped", desk.authorizer)["refusal"]
    assert why and why == desk.send("authorize", "scoped", by=desk.authorizer, code=409, **seen)["detail"]
    desk.role(desk.reviewer, "admin")
    # an old preview shows the old right: the fresh budget does not revive it
    desk.send("authorize", "scoped", by=desk.authorizer, **seen)
    shown = desk.preview("scoped")
    use_up(desk, "scoped", preview_id=shown["id"])
    desk.send("authorize", "scoped", by=desk.authorizer, **read(desk, "scoped"))
    refused(desk, "execute", "scoped", "right changed after the preview", preview_id=shown["id"])
    assert "right changed" in refusals(desk, "scoped")["execute"]
    desk.send("execute", "scoped", preview_id=desk.preview("scoped")["id"])


def an_action_of_the_earlier_release_opens_too(desk, monkeypatch):
    """Before budgets existed a move and a new authorization kept the used attempts, so the action was stuck for good."""
    with monkeypatch.context() as earlier:
        earlier.setattr(run_again, "settle", lambda cmd, old, value, store: value)
        for action in ("allowed", "moved"):
            desk.authorized(action)
            use_up(desk, action)
            desk.send("retarget_action", action, target=desk.target("social"), expected_revision=0)
        desk.allow("allowed")
    assert [(row_of(desk, action)["state"], row_of(desk, action)["attempts"]) for action in ("allowed", "moved")] == [("authorized", 3), ("scheduled", 3)]
    refused(desk, "execute", "allowed", "outgoing effect again")
    shown = desk.preview("allowed")
    refused(desk, "execute", "allowed", "no longer retryable", preview_id=shown["id"])
    seen = budget_of(desk, "allowed", desk.authorizer)
    assert (seen["number"], seen["used"], seen["refusal"]) == (1, 3, None)
    digest = row_of(desk, "allowed")["target"]["capability_digest"]
    for action in ("allowed", "moved"):
        row = desk.send("authorize", action, by=desk.authorizer, target_digest=digest, expected_revision=row_of(desk, action).get("revision", 0))["value"]
        assert (row["attempts"], row["attempt_budget"]["number"]) == (0, 2)
        # those attempts went to the first target under its own authorization, and the row no longer knows which: nothing is claimed
        old, = row["earlier_attempts"]
        assert (old["used"], old["destination"], old["authorized_by"], old["authorization"]) == (3, None, None, None)
        done = desk.send("execute", action, preview_id=desk.preview(action)["id"])["value"]
        assert (done["state"], done["attempts"]) == ("executed", 1)


WALKS = {"target": a_new_target_opens_a_fresh_budget, "again": a_repeated_authorization_opens_a_fresh_budget,
         "race": two_people_move_it_at_once, "scope": the_budget_keeps_its_scope,
         "earlier": an_action_of_the_earlier_release_opens_too}


@SQLITE
@pytest.mark.parametrize("walk", WALKS)
def test_a_person_opens_a_fresh_budget_of_attempts(api, workforce, monkeypatch, walk):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[list(WALKS).index(walk) % len(CASES)])
    WALKS[walk](Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor), monkeypatch)


@PG
@pytest.mark.parametrize("walk", WALKS)
def test_the_same_on_restricted_postgres(pool, monkeypatch, walk):
    base, owner, _, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))

    def member(_api, tenant, user, role):
        pool.owner.execute("update memberships set role=%s where tenant_id=%s and user_id=%s", (role, tenant, user))

    WALKS[walk](Gateway(pool.api, base, owner, doc, snap, plan, reader(pool.api, owner, "editor"), member), monkeypatch)


# ---- documents ----

WHY = "Chị Lan đã xem lại bảng giá và đồng ý đọc lại bản này."


@pytest.fixture
def journey(api, workforce):
    j = Journey(api, workforce)
    j.work()
    j.qa()
    j.rights(j.alice)
    return j


def terms(sent, *, hours=5, **changes):
    return {"expected_revision": sent["revision"], "digest": sent["digest"], "expires_at": (utcnow() + timedelta(hours=hours)).isoformat(),
            "message": WHY, "request_key": uuid4().hex} | changes


def resend(j, review, body, who=None, base=None):
    return j.api.post((base or j.base) + f"/reviews/{review['id']}/resend", headers=(who or j.owner)["headers"], json=body)


def expired(j):
    """A real deadline that passes."""
    review = accepted(j.api.post(j.doc + "/share", headers=j.owner["headers"], json={"expires_at": (utcnow() + timedelta(seconds=1.5)).isoformat()}))
    time.sleep(1.8)
    assert j.at_run()["state"] == "customer_deadline_passed"
    return review


def test_a_document_past_its_deadline_is_sent_again_as_it_is(journey):
    j = journey
    v1 = expired(j)
    before, text = j.at_run(), accepted(j.api.get(j.doc, headers=j.owner["headers"]))
    body = terms(before["sent"])
    second = accepted(resend(j, v1, body))
    assert accepted(resend(j, v1, body)) == second  # a lost answer
    for other in ({"message": "Lời nhắn khác hẳn."}, {"expires_at": (utcnow() + timedelta(hours=9)).isoformat()}):
        assert resend(j, v1, body | other).status_code == 409
    assert (second["status"], second["digest"], second["title"], second["preview"]) == ("pending", v1["digest"], v1["title"], v1["preview"])
    now, same = j.at_run(), accepted(j.api.get(j.doc, headers=j.owner["headers"]))
    assert now["state"] == "with_customer" and now["document"] == before["document"]
    assert (now["sent"]["review_id"], now["sent"]["revision"], now["sent"]["same_as"]) == (second["id"], before["sent"]["revision"], v1["version"])
    for kept in ("qa_revision", "qa_approved_revision", "qa_approved_digest", "reviewed_by", "content", "title", "status"):
        assert same[kept] == text[kept], kept
    # the customer reads that it is the same content, and answers it
    seen = accepted(j.api.get(j.base + "/reviews/" + second["id"], headers=j.alice["headers"]))
    note, = seen["history"]
    assert note["kind"] == "comment" and "phiên bản 1" in note["note"] and WHY in note["note"]
    accepted(j.decide(j.alice, second, "approved"))
    assert j.at_run()["state"] == "customer_approved"
    assert resend(j, second, terms(now["sent"])).status_code == 409  # what is approved needs no second answer
    # the first sending stays as it was, closed
    old = accepted(j.api.get(j.base + "/reviews/" + v1["id"], headers=j.owner["headers"]))
    assert (old["version"], old["status"], old["preview"]) == (1, "superseded", v1["preview"])


@pytest.mark.parametrize("answer", ["rejected", "changes_requested", "cancelled"])
def test_a_refused_document_is_sent_again_with_a_reason(journey, answer):
    j = journey
    v1 = j.share()
    sent = j.at_run()["sent"]
    assert resend(j, v1, terms(sent)).status_code == 409  # still open: the customer has not answered
    who = j.editor if answer == "cancelled" else j.alice
    accepted(j.decide(who, v1, answer, "Chưa thấy giá bán"))
    # the ordinary share still asks for a new revision and a new QA
    assert j.api.post(j.doc + "/share", headers=j.owner["headers"], json={"expires_at": (utcnow() + timedelta(hours=2)).isoformat()}).status_code == 409
    for wrong, code in (({"digest": "0" * 64}, 412), ({"expected_revision": sent["revision"] + 1}, 412), ({"message": "   a   "}, 422), ({"message": "\u200b" * 9}, 422),
                        ({"expires_at": (utcnow() - timedelta(minutes=1)).isoformat()}, 422), ({"extra": 1}, 422)):
        assert resend(j, v1, terms(sent, **wrong)).status_code == code, wrong
    assert accepted(j.api.get(j.doc, headers=j.owner["headers"]))["status"] == "shared"  # a refusal leaves the document as it was
    v2 = accepted(resend(j, v1, terms(sent)))
    assert (v2["digest"], v2["status"], j.at_run()["sent"]["revision"]) == (v1["digest"], "pending", sent["revision"])
    old = accepted(j.api.get(j.base + "/reviews/" + v1["id"], headers=j.owner["headers"]))
    assert old["status"] == answer and [e["kind"] for e in old["history"]] == [answer]  # the answer of the customer is not rewritten
    # refused twice and sent a third time: the text is still the first one
    accepted(j.decide(j.alice, v2, "rejected", "Vẫn chưa thấy giá"))
    assert resend(j, v1, terms(sent)).status_code == 409  # not the last sending any more
    accepted(resend(j, v2, terms(j.at_run()["sent"])))
    assert j.at_run()["sent"]["same_as"] == 1
    # an edited document goes the ordinary way: draft, QA, share
    last = j.at_run()["sent"]
    accepted(j.decide(j.alice, {"id": last["review_id"], "digest": last["digest"]}, "changes_requested", "Thêm giá bán"))
    j.edit("Sổ tay A5, 80 trang, giá 20.000 đồng.")
    assert resend(j, {"id": last["review_id"]}, terms(last)).status_code == 409


def test_every_condition_of_an_ordinary_share_holds_and_a_refusal_changes_nothing(journey, monkeypatch):
    j = journey
    v1 = j.share()
    accepted(j.decide(j.alice, v1, "rejected", "Chưa thấy giá bán"))
    before = j.at_run()
    with monkeypatch.context() as newer:
        newer.setattr(delivery, "RULESET", "a newer QA rule set")  # the QA of this revision no longer counts
        answer = resend(j, v1, terms(before["sent"]))
        assert answer.status_code == 409 and "Independent QA" in answer.json()["detail"]
    assert j.at_run() == before and before["document"]["status"] == "shared"
    assert len(accepted(j.api.get(j.base + "/reviews", headers=j.owner["headers"]))) == 1
    accepted(resend(j, v1, terms(before["sent"])))


@SQLITE
def test_the_last_deadline_there_is_can_be_used_twice(journey):
    j = journey
    last = "9999-12-31T23:59:59.999999Z"
    v1 = accepted(j.api.post(j.doc + "/share", headers=j.owner["headers"], json={"expires_at": last}))
    accepted(j.decide(j.alice, v1, "rejected", "Chưa thấy giá bán"))
    accepted(resend(j, v1, terms(j.at_run()["sent"], expires_at=last)))


def test_only_an_approver_of_this_agency_sends_again(journey):
    j = journey
    v1 = j.share()
    accepted(j.decide(j.alice, v1, "rejected", "Chưa thấy giá bán"))
    body, stranger = terms(j.at_run()["sent"]), account(j.api, "ResendStranger")
    foreign = "/api/tenants/" + stranger["tenant"]
    for person, base in ((stranger, foreign), (stranger, j.base), (j.owner, foreign)):
        assert resend(j, v1, body, person, base).status_code == 404
    assert resend(j, {"id": str(uuid4())}, body).status_code == 404
    for person in (j.editor, reader(j.api, j.owner, "viewer"), j.alice, j.bob):  # j.bob is another customer of the same agency
        assert resend(j, v1, body, person).status_code in (403, 404)
    assert j.at_run()["state"] == "returned_by_customer"
    second = accepted(resend(j, v1, body))
    assert j.api.get(j.base + "/reviews/" + second["id"], headers=j.bob["headers"]).status_code == 404


def test_two_approvers_send_again_at_the_same_moment(journey):
    j = journey
    v1 = expired(j)
    j.authorizer = reader(j.api, j.owner, "admin")
    sent = j.at_run()["sent"]
    won, lost = two_people_at_once(j, lambda who: resend(j, v1, terms(sent), who))
    assert (won.status_code, lost.status_code) == (201, 409), (won.text, lost.text)
    assert "again" in lost.json()["detail"]
    reviews = accepted(j.api.get(j.base + "/reviews", headers=j.owner["headers"]))
    assert [row["status"] for row in reviews] == ["pending", "superseded"]


def sold_content(api, base, owner, buyer, desk):
    """A signed campaign edition that the customer refuses, reads again and accepts: the work order is closed with the second answer."""
    asset = desk.assets["social"]
    accepted(api.put(base + "/members/" + buyer["id"] + "/review-rights", headers=owner["headers"], json={"can_comment": True, "can_decide": True}))
    friday = (utcnow() + timedelta(days=2)).replace(microsecond=0).isoformat()
    path = base + "/deliverables/" + asset["deliverable_id"]
    v1 = accepted(api.post(path + "/share", headers=owner["headers"], json={
        "expected_qa_revision": asset["revision"], "expected_content_digest": asset["document_digest"], "expires_at": friday}))

    def decide(review, kind, note=""):
        accepted(api.post(base + f"/reviews/{review['id']}/events", headers=buyer["headers"],
                          json={"kind": kind, "note": note, "digest": review["digest"], "request_key": uuid4().hex}))

    def receive(review):
        return accepted(api.post(desk.root + "/sandbox/commands", headers=owner["headers"], json={
            "kind": "unit_receipt", "request_id": uuid4().hex, "plan_id": desk.plan["id"], "package_id": "social", "review_id": review["id"]}))["value"]["status"]

    decide(v1, "rejected", "Chưa đọc phần điều kiện")
    assert receive(v1) == "rejected"
    # the same deadline as before: a sending of its own all the same
    v2 = accepted(api.post(base + f"/reviews/{v1['id']}/resend", headers=owner["headers"], json={
        "expected_revision": asset["revision"], "digest": v1["digest"], "expires_at": friday, "message": WHY, "request_key": uuid4().hex}))
    assert v2["id"] != v1["id"] and v2["digest"] == v1["digest"] and v2["plan"] == v1["plan"]
    decide(v2, "approved")
    assert receive(v2) == "fixture_accepted"


@SQLITE
def test_a_campaign_edition_sent_again_closes_its_work_order(api, workforce, monkeypatch):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[1])
    sold_content(api, workforce[3], workforce[0], workforce[1], Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor))


@PG
def test_a_campaign_edition_sent_again_on_restricted_postgres(pool):
    base, owner, buyer, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))
    sold_content(pool.api, base, owner, buyer, Gateway(pool.api, base, owner, doc, snap, plan, reader(pool.api, owner, "editor")))

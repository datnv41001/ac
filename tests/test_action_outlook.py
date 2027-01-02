"""Open points of the campaign screen: work the server would refuse now is not offered as ready, neither to a person nor to the local
dispatcher, the reason is the one the execution gives, and people have names. A workspace without a plan is not an error, and every
landing layout leads to its form from the top."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
import pytest

from agency_fixtures import account, create, invite_member
from app import c3_assets, landing_mobile
from app.campaign_operations import append, entries
from app.campaign_planner import campaign_store
from app.database import get_db
from app.main import app
from app.security import current_user
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted, call
from test_channel_editions import commission, sqlite_channel
from test_claim_desk import reader
from test_effect_preview import Gateway
from test_landing_mobile import CTA, page
from test_registry import PG, pool as registry_pool
from test_spend_lock import lock_spend
from test_studio_postgres import agency_draft
from test_workforce import workforce as workforce_fixture

pool = registry_pool
workforce = workforce_fixture


class Dispatcher:
    """The local dispatcher as the script runs it: it reads the list of ready work and executes what is on it."""

    def __init__(self, desk, monkeypatch):
        self.desk, self.secret = desk, uuid4().hex + uuid4().hex
        monkeypatch.setenv("AMC_SANDBOX_DISPATCH_KEY", self.secret)
        self.api = TestClient(app, client=("127.0.0.1", 50000)) if isinstance(desk.api, TestClient) else desk.api

    def call(self, method, path, by=None, code=200, **options):
        answer = self.api.request(method, self.desk.root + "/sandbox" + path, headers=(by or self.desk.owner)["headers"]
                                  | {"X-AMC-Sandbox-Dispatch": self.secret}, **options)
        assert answer.status_code == code, answer.text[:400]
        return answer.json()

    def ready(self, **params):
        return [row["action_id"] for row in self.call("GET", "/dispatch-ready", params=params)]

    def run(self, action, code):
        return self.call("POST", "/dispatch", code=code, json={"kind": "execute", "request_id": uuid4().hex, "plan_id": self.desk.plan["id"], "action_id": action})


def refusals(desk, action, by=None):
    seen = accepted(desk.api.get(desk.root + "/sandbox", headers=(by or desk.owner)["headers"]))
    return seen["action_refusals"].get(action, {})


def schedule(desk, action, cost=0, kind="landing", mode="scheduled", due=-5):
    from test_ad_accounts import named_account  # that module imports this one
    asset = desk.assets[kind]
    desk.send("schedule", action, **(named_account(desk.api, desk.root, desk.owner, desk.authorizer) if cost else {}), deliverable_id=asset["deliverable_id"], expected_revision=asset["revision"], expected_digest=asset["document_digest"],
              cost_vnd=cost, target=desk.target(kind, mode), due_at=(datetime.now(timezone.utc) + timedelta(seconds=due)).isoformat())


def refused_work_is_not_offered(desk, monkeypatch):
    timer = Dispatcher(desk, monkeypatch)
    desk.authorized("b-plain", mode="scheduled")
    desk.authorized("a-moved", "seo", mode="scheduled")
    assert timer.ready() == ["a-moved", "b-plain"]
    # nobody saw where a moved action goes: the dispatcher would be refused, so the action is not on its list and takes no place in it
    desk.send("retarget_action", "a-moved", target=desk.target("social", "scheduled"))
    desk.allow("a-moved")
    before = desk.view()["receipts"]
    assert timer.ready() == timer.ready(limit=1) == ["b-plain"]
    assert refusals(desk, "a-moved") == {"execute": timer.run("a-moved", 409)["detail"]} and refusals(desk, "b-plain") == {}
    assert desk.view()["receipts"] == before  # asking writes nothing
    desk.preview("a-moved")
    assert timer.ready() == ["a-moved", "b-plain"] and refusals(desk, "a-moved") == {}
    # the right of the authorizer is withdrawn: neither a run nor a new preview is offered, and it comes back with the right
    desk.role(desk.authorizer, "viewer")
    assert timer.ready() == []
    said = refusals(desk, "b-plain")
    assert said == {"execute": timer.run("b-plain", 409)["detail"], "preview_action": desk.send("preview_action", "b-plain", code=409)["detail"]}
    assert "withdrawn" in said["execute"]
    # the same before the hour: the screen must not say that the action will run by itself then
    schedule(desk, "c-tomorrow", due=86400)
    asked = {"target_digest": next(a for a in desk.view()["actions"] if a["id"] == "c-tomorrow")["target"]["capability_digest"]}
    desk.role(desk.authorizer, "admin")
    desk.send("authorize", "c-tomorrow", by=desk.authorizer, **asked)
    assert "not due" in refusals(desk, "c-tomorrow")["execute"]
    desk.role(desk.authorizer, "viewer")
    assert "withdrawn" in refusals(desk, "c-tomorrow")["execute"]
    assert refusals(desk, "c-tomorrow")["execute"] == timer.run("c-tomorrow", 409)["detail"]
    desk.role(desk.authorizer, "admin")
    assert timer.ready() == ["b-plain"]  # the preview of the other action belonged to the earlier right
    # so does the independent approval of the content
    desk.role(desk.reviewer, "viewer")
    assert timer.ready() == [] and refusals(desk, "b-plain")["execute"] == timer.run("b-plain", 409)["detail"]
    # no other target helps then, so the form that changes it is refused too
    moved = desk.send("retarget_action", "b-plain", target=desk.target("social", "scheduled"), code=409)["detail"]
    assert refusals(desk, "b-plain")["retarget_action"] == moved
    desk.role(desk.reviewer, "admin")
    assert timer.run("b-plain", 200)["value"]["state"] == "executed"
    assert timer.ready() == [] and "b-plain" not in desk.view()["action_refusals"]


def the_reason_is_the_one_of_the_click(desk, monkeypatch):
    timer = Dispatcher(desk, monkeypatch)
    schedule(desk, "paid", cost=10)
    schedule(desk, "later", mode="manual", due=3600)
    unread = {"target_digest": desk.view()["actions"][0]["target"]["capability_digest"]}
    # each approver reads their own answer: the scheduler may not authorize at all, a different one misses the spend lock
    for person in (desk.owner, desk.authorizer):
        assert refusals(desk, "paid", person) == {"authorize": desk.send("authorize", "paid", by=person, code=409, **unread)["detail"]}
    assert "spend lock" in refusals(desk, "paid", desk.authorizer)["authorize"]
    lock_spend(desk.api, desk.root, desk.plan, desk.owner, desk.authorizer, cap=10)
    assert refusals(desk, "paid", desk.authorizer) == {}
    desk.allow("paid")
    assert timer.ready() == ["paid"] and refusals(desk, "paid") == {}
    # new terms of the lock stop what was authorized under the earlier ones
    lock_spend(desk.api, desk.root, desk.plan, desk.owner, desk.authorizer, cap=9, revision=1)
    assert timer.ready() == [] and refusals(desk, "paid") == {"execute": timer.run("paid", 409)["detail"]}
    # an action that is not due yet is not ready to run by hand either
    desk.allow("later")
    assert refusals(desk, "later") == {"execute": desk.send("execute", "later", code=409)["detail"]}
    desk.send("cancel", "later")
    assert refusals(desk, "later") == {}
    # a run by hand names the preview that was read, so a previewed action is ready
    desk.authorized("by-hand", "seo")
    desk.preview("by-hand")
    assert refusals(desk, "by-hand") == {}


def withdraw_product(api, desk):
    """The product the plan sells loses its approval."""
    campaign = next(c for c in accepted(api.get(desk.base + "/campaigns", headers=desk.owner["headers"])) if c["id"] == desk.plan["campaign_id"])
    brand = next(b for b in accepted(api.get(desk.base + "/brands", headers=desk.owner["headers"])) if b["id"] == campaign["brand_id"])
    path = f"{desk.base}/clients/{brand['client_id']}/brands/{brand['id']}/knowledge"
    item = next(row for row in accepted(api.get(path.removesuffix("/knowledge") + "/catalog/items?kind=product", headers=desk.owner["headers"]))["items"]
                if row["state"] == "approved")
    call(api, desk.owner, path, f"/revisions/{item['id']}/events", state="withdrawn", expected_sequence=item["sequence"],
         expected_digest=item["digest"], reason="Synthetic product withdrawn").raise_for_status()


def a_lost_source_stops_every_step(desk, monkeypatch):
    timer = Dispatcher(desk, monkeypatch)
    desk.authorized("due-now", mode="scheduled")
    schedule(desk, "waiting")
    assert timer.ready() == ["due-now"] and desk.view()["action_refusals"] == {
        "waiting": {"authorize": desk.send("authorize", "waiting", code=409)["detail"]}}  # the owner scheduled it
    withdraw_product(desk.api, desk)
    assert timer.ready() == []
    seen = desk.view()["action_refusals"]
    assert seen["due-now"] == dict.fromkeys(("execute", "preview_action", "retarget_action"), timer.run("due-now", 409)["detail"])
    unread = {"target_digest": desk.view()["actions"][1]["target"]["capability_digest"]}
    assert seen["waiting"] == {"authorize": desk.send("authorize", "waiting", by=desk.authorizer, code=409, **unread)["detail"],
                               "retarget_action": desk.send("retarget_action", "waiting", target=desk.target("seo"), code=409)["detail"]}
    desk.send("cancel", "waiting")


def people_have_names(desk, monkeypatch):
    lock_spend(desk.api, desk.root, desk.plan, desk.authorizer, desk.owner, cap=10)
    desk.authorized("named")
    names = desk.view()["people"]
    assert names[desk.owner["id"]] == {"email": desk.owner["email"].lower(), "role": "owner"}
    assert names[desk.authorizer["id"]] == {"email": desk.authorizer["email"].lower(), "role": "admin"}
    # what the founder is in another workspace stays there
    outside = account(desk.api, "OutlookC")
    invite_member(desk.api, "/api/tenants/" + outside["tenant"], outside["headers"], desk.owner["headers"], email=desk.owner["email"], role="viewer")
    seen = accepted(desk.api.get(desk.root + "/sandbox", headers=desk.authorizer["headers"]))
    # row security keeps the account of the founder private; the workspace has one owner, so the role names them
    assert seen["people"][desk.owner["id"]] == {"email": None, "role": "owner"}
    assert desk.reviewer["id"] not in names  # only people this campaign names
    grant = {"key": uuid4().hex, "subject": desk.authorizer["id"], "role": "sales_recipient", "enabled": True, "expected_revision": 0}
    accepted(desk.api.post(desk.root + "/business-desk/grants", headers=desk.owner["headers"], json=grant))
    granted = accepted(desk.api.get(desk.root + "/business-desk/grants", headers=desk.owner["headers"]))
    assert [(row["subject"], row["member"]["email"]) for row in granted] == [(desk.authorizer["id"], desk.authorizer["email"].lower())]
    timer = Dispatcher(desk, monkeypatch)
    for person in (reader(desk.api, desk.owner, "editor"), account(desk.api, "OutlookB")):
        assert desk.api.get(desk.root + "/sandbox", headers=person["headers"]).status_code == 404
        timer.call("GET", "/dispatch-ready", by=person, code=404)


WALKS = {"ready": refused_work_is_not_offered, "reason": the_reason_is_the_one_of_the_click, "names": people_have_names, "source": a_lost_source_stops_every_step}


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("walk", WALKS)
def test_refused_work_is_never_offered_and_people_have_names(api, workforce, monkeypatch, walk):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[list(WALKS).index(walk) % len(CASES)])
    WALKS[walk](Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor), monkeypatch)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_an_old_record_without_a_target_digest_keeps_the_screen_open(api, workforce, monkeypatch):
    """The journal keeps what earlier releases wrote. One incomplete record gets a reason; the rest of the screen still answers."""
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    desk = Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor)
    desk.authorized("whole", mode="scheduled")
    token = HTTPAuthorizationCredentials(scheme="Bearer", credentials=desk.owner["headers"]["Authorization"].split(" ", 1)[1])
    old = {"id": "old", "state": "authorized", "execution_mode": "scheduled", "plan_id": plan["id"], "attempts": 0, "cost_vnd": 0,
           "deliverable_id": "gone", "asset_revision": 1, "asset_digest": "f" * 64, "authorized_by": desk.owner["id"],
           "due_at": "2025-01-01T00:00:00+00:00", "target": {"contract": "sandbox-capability/1", "mode": "scheduled"}}
    with contextmanager(app.dependency_overrides[get_db])() as db:
        store = campaign_store(db, current_user(token, db), desk.owner["tenant"], plan["campaign_id"], write=True)
        append(store, plan["campaign_id"], plan["id"], "authorize", "actions", "old", old, len(entries(store, plan["campaign_id"])) + 1,
               "old-record", "d" * 64)
        db.commit()
    assert refusals(desk, "whole") == {}
    assert refusals(desk, "old") == dict.fromkeys(("execute", "preview_action", "retarget_action"), "Knowledge resource not found")
    assert Dispatcher(desk, monkeypatch).ready() == ["whole"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_work_of_an_earlier_plan_is_not_ready(api, workforce, monkeypatch):
    doc, snap, plan, editor, _, next_snap = sqlite_channel(api, workforce, monkeypatch, CASES[1])
    desk = Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor)
    timer = Dispatcher(desk, monkeypatch)
    desk.authorized("left-behind", mode="scheduled")
    assert timer.ready() == ["left-behind"]
    commission(api, desk.base, desk.owner, plan["campaign_id"], next_snap, revision=1)
    assert timer.ready() == []
    old = timer.run("left-behind", 409)["detail"]
    assert "no longer active" in old
    assert refusals(desk, "left-behind") == dict.fromkeys(("execute", "preview_action", "retarget_action"), old)
    desk.send("cancel", "left-behind")


@PG
@pytest.mark.parametrize("walk", WALKS)
def test_the_same_on_restricted_postgres(pool, monkeypatch, walk):
    base, owner, _, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))

    def member(_api, tenant, user, role):
        pool.owner.execute("update memberships set role=%s where tenant_id=%s and user_id=%s", (role, tenant, user))

    WALKS[walk](Gateway(pool.api, base, owner, doc, snap, plan, reader(pool.api, owner, "editor"), member), monkeypatch)


def test_a_workspace_without_a_plan_is_not_an_error(api):
    owner, stranger = account(api, "Unbilled"), account(api, "UnbilledB")
    url = "/api/tenants/" + owner["tenant"] + "/billing/subscription"
    viewer = reader(api, owner, "viewer")

    def read(person, **params):
        return api.get(url, headers=person["headers"], params=params)

    for person in (owner, viewer):
        assert accepted(read(person, optional=True)) is None
        assert read(person).status_code == read(person, optional=False).status_code == 404
    assert read(stranger, optional=True).status_code == 404
    create(api, url, owner, {"plan_code": "sandbox-starter"})
    held = accepted(read(viewer, optional=True))
    assert (held["plan"], held["id"]) == ("sandbox-starter", accepted(read(viewer))["id"])


@pytest.mark.parametrize("layout", ["project", "specification"])
def test_a_long_landing_layout_leads_to_its_form_from_the_top(layout):
    report = landing_mobile.inspect(page(layout).encode(), CTA)
    assert (report["result"], report["action"]["element"], report["action"]["target"]) == ("pass", "a", "#request"), report
    assert report["before_action"] == {"sections": 0, "fields": 0} and report["action"]["height_px"] >= 44

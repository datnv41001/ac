"""AIO-05 · Tools/Connectors Gateway — «Đổi đích hoặc thu hồi quyền sau preview. Dừng trước tác động ngoài.» (AD-11).

A preview shows what an authorized sandbox action would do: its target, the exact content with its digest and the right it uses. When
the target or the right changes after the preview, execution stops before the effect, records nothing and asks for a new preview.
The SQLite arm seeds only the completed worker run (the shared `sqlite_channel` helper); the PostgreSQL arm drives the real worker.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from agency_fixtures import account, make_client_data
from app import c3_assets, c3_studio, campaign_channels
from app.knowledge_models import KnowledgeCommand
from app.knowledge_store import canonical, digest
from app.main import app
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_c3_content_gate import approve
from test_campaign_role_desk import change_fixture_membership
from test_channel_editions import commission, sqlite_channel
from test_claim_desk import reader
from test_registry import PG, pool as registry_pool
from test_studio_postgres import agency_draft
from test_workforce import workforce as workforce_fixture

pool = registry_pool
workforce = workforce_fixture
PLACES = {"landing": ("website", "sandbox_page", "copy"), "seo": ("organic_search", "sandbox_search", "seo"),
          "social": ("organic_social", "sandbox_social", "social")}


class Gateway:
    """One approved edition of a campaign: `owner` schedules, `authorizer` authorizes, `reviewer` signed the content."""

    def __init__(self, api, base, owner, doc, snap, plan, editor, member=change_fixture_membership):
        self.api, self.base, self.owner, self.plan, self.member = api, base, owner, plan, member
        self.root = base + "/campaigns/" + plan["campaign_id"]
        self.reviewer, self.authorizer = reader(api, owner, "admin"), reader(api, owner, "admin")
        url = doc + "/studio"
        view = accepted(api.get(url, headers=owner["headers"]))
        groups = c3_studio.compose(snap["workflow"], snap["projection"]) | view["channel_edition"]["groups"]
        saved = accepted(api.patch(url, headers=owner["headers"], json={"expected_revision": view["revision"], "groups": groups,
                         "delivery_version": campaign_channels.VERSION, "expected_plan_digest": plan["digest"]}))
        submitted = accepted(api.post(doc + "/submit", headers=editor["headers"]))
        for group in groups:
            accepted(api.post(url + "/approvals", headers=self.reviewer["headers"], json={
                "group": group, "expected_revision": saved["revision"], "expected_asset_digest": saved["asset_digests"][group],
                "note": "Checked the exact synthetic edition"}))
        accepted(approve(api, doc, self.reviewer, {"expected_qa_revision": saved["revision"],
                                                   "expected_content_digest": submitted["qa_evidence"]["content_digest"]}))
        made = accepted(api.get(self.root + "/engine/plans/" + plan["id"] + "/production", headers=owner["headers"]))["assets"]
        self.assets = {a["kind"]: a for a in made if a["kind"] in PLACES}

    def target(self, kind, mode="manual"):
        channel, destination, group = PLACES[kind]
        return {"contract": "sandbox-capability/1", "action_type": "render_preview", "channel": channel, "destination": destination,
                "group": group, "group_digest": self.assets[kind]["digest"], "mode": mode}

    def send(self, kind, action, *, by=None, code=200, key=None, root=None, **fields):
        answer = self.api.post((root or self.root) + "/sandbox/commands", headers=(by or self.owner)["headers"], json={
            "kind": kind, "request_id": key or uuid4().hex, "plan_id": self.plan["id"], "action_id": action, **fields})
        assert answer.status_code == code, (kind, answer.status_code, answer.text[:400])
        return answer.json()

    def authorized(self, action, kind="landing", mode="manual", key=None):
        asset = self.assets[kind]
        self.send("schedule", action, deliverable_id=asset["deliverable_id"], expected_revision=asset["revision"],
                  expected_digest=asset["document_digest"], cost_vnd=0, target=self.target(kind, mode),
                  due_at=(datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat())
        return self.send("authorize", action, by=self.authorizer, key=key)

    def allow(self, action):
        """The authorizer allows the target that is on the screen now."""
        row = next(a for a in self.view()["actions"] if a["id"] == action)
        self.send("authorize", action, by=self.authorizer, target_digest=row["target"]["capability_digest"])

    def role(self, person, role):
        self.member(self.api, self.owner["tenant"], person["id"], role)

    def preview(self, action, **options):
        return self.send("preview_action", action, **options)["value"]["preview"]

    def view(self):
        return accepted(self.api.get(self.root + "/sandbox", headers=self.owner["headers"]))

    def stopped(self, action, reason, **fields):
        """The execution is refused for the named reason and leaves no attempt, no output and no receipt."""
        before = self.view()
        assert reason in self.send("execute", action, code=409, **fields)["detail"]
        after = self.view()
        row = next(a for a in after["actions"] if a["id"] == action)
        assert after["receipts"] == before["receipts"] and row in before["actions"]
        assert (row["attempts"], row["execution_receipt"], "sandbox_output" in row) == (0, None, False)


def a_changed_target_stops(desk):
    desk.authorized("page")
    first = desk.preview("page")
    assert (first["effect"]["destination"], first["effect"]["fields"]) == ("sandbox_page", desk.assets["landing"]["fields"])
    assert (first["effect"]["group_digest"], first["effect"]["external_writes"]) == (desk.assets["landing"]["digest"], 0)
    assert first["right"]["authorized_by"] == desk.authorizer["id"]
    assert first["right"]["approval_receipt"] == desk.assets["landing"]["approval_receipt"]
    # the target moves after the preview: the old preview opens nothing, before and after the new authorization
    seen = desk.view()["actions"][0]["target"]["capability_digest"]
    moved = desk.send("retarget_action", "page", target=desk.target("social"))["value"]
    assert (moved["state"], moved["authorized_by"], moved["target"]["destination"]) == ("scheduled", None, "sandbox_social")
    desk.stopped("page", "target changed after the preview", preview_id=first["id"])
    # whoever moved the target is not the one who authorizes it, and nobody authorizes a target they did not read
    now = moved["target"]["capability_digest"]
    assert "different campaign approver" in desk.send("authorize", "page", target_digest=now, code=409)["detail"]
    for unread in ({}, {"target_digest": seen}):
        assert "not the one you read" in desk.send("authorize", "page", by=desk.authorizer, code=409, **unread)["detail"]
    desk.send("authorize", "page", by=desk.authorizer, target_digest=now)
    desk.stopped("page", "target changed after the preview", preview_id=first["id"])
    desk.stopped("page", "target changed after the preview", preview_id=first["id"], outcome="temporary_failure")
    desk.stopped("page", "target changed after the preview")
    # back to the first target under a new authorization: the preview still belongs to the withdrawn one
    desk.send("retarget_action", "page", target=desk.target("landing"))
    desk.allow("page")
    desk.stopped("page", "right changed after the preview", preview_id=first["id"])
    # a new preview shows the target in force, and the effect is exactly the previewed one
    desk.send("retarget_action", "page", target=desk.target("social"))
    desk.allow("page")
    second = desk.preview("page")
    assert (second["effect"]["destination"], second["effect"]["fields"]) == ("sandbox_social", desk.assets["social"]["fields"])
    assert second["effect"]["content_sha256"] != first["effect"]["content_sha256"]
    desk.stopped("page", "current preview", preview_id=first["id"])
    desk.stopped("page", "current preview")
    key = uuid4().hex
    done = desk.send("execute", "page", key=key, preview_id=second["id"])
    assert (done["value"]["state"], done["value"]["sandbox_output"]) == ("executed", second["effect"])
    assert desk.send("execute", "page", key=key, preview_id=second["id"]) == done
    desk.send("execute", "page", key=key, preview_id=first["id"], code=409)
    desk.send("retarget_action", "page", target=desk.target("landing"), code=409)
    desk.send("preview_action", "page", code=409)


def nobody_authorizes_their_own_part(desk):
    """The scheduler set the cost and the time, the mover set the target: a third approver authorizes both."""
    desk.authorized("hands")
    moved = desk.send("retarget_action", "hands", by=desk.authorizer, target=desk.target("social"))["value"]
    read = {"target_digest": moved["target"]["capability_digest"]}
    for own in (desk.owner, desk.authorizer):
        assert "different campaign approver" in desk.send("authorize", "hands", by=own, code=409, **read)["detail"]
    done = desk.send("authorize", "hands", by=desk.reviewer, **read)["value"]
    assert (done["scheduled_by"], done["retargeted_by"], done["authorized_by"]) == (
        desk.owner["id"], desk.authorizer["id"], desk.reviewer["id"])


def a_withdrawn_right_stops(desk):
    desk.authorized("search", "seo")
    first = desk.preview("search")
    desk.role(desk.authorizer, "viewer")
    desk.stopped("search", "withdrawn", preview_id=first["id"])
    assert "withdrawn" in desk.send("preview_action", "search", code=409)["detail"]
    # the right comes back, the preview does not
    desk.role(desk.authorizer, "admin")
    desk.stopped("search", "right changed after the preview", preview_id=first["id"])
    second = desk.preview("search")
    assert second["id"] != first["id"] and second["effect"] == first["effect"]
    # the independent approval of the content is part of the right
    desk.role(desk.reviewer, "viewer")
    desk.stopped("search", "signoff is required", preview_id=second["id"])
    desk.role(desk.reviewer, "admin")
    # a failed attempt changes neither the target nor the right: the retry runs on the same preview
    desk.send("execute", "search", preview_id=second["id"], outcome="temporary_failure")
    done = desk.send("execute", "search", preview_id=second["id"])["value"]
    assert (done["state"], done["attempts"], done["sandbox_output"]) == ("executed", 2, second["effect"])


def the_preview_keeps_its_scope(desk):
    api, owner = desk.api, desk.owner
    asset = desk.assets["landing"]
    desk.send("schedule", "scoped", deliverable_id=asset["deliverable_id"], expected_revision=asset["revision"], cost_vnd=0,
              expected_digest=asset["document_digest"], due_at=datetime.now(timezone.utc).isoformat())
    assert "authorized" in desk.send("preview_action", "scoped", code=409)["detail"]
    desk.send("authorize", "scoped", by=desk.authorizer)
    assert "target" in desk.send("preview_action", "scoped", code=409)["detail"]
    # a target is a fixed local destination that carries this group with its current approval
    desk.send("retarget_action", "scoped", code=422, target=desk.target("landing") | {"destination": "https://invalid.example"})
    desk.send("retarget_action", "scoped", code=409, target=desk.target("landing") | {"destination": "sandbox_social"})
    desk.send("retarget_action", "scoped", code=409, target=desk.target("landing") | {"group_digest": "a" * 64})
    desk.send("retarget_action", "scoped", target=desk.target("landing"))
    desk.allow("scoped")
    # nobody saw where a moved action goes: it needs a preview even when it never had one
    desk.stopped("scoped", "target changed")
    desk.send("execute", "scoped", preview_id="", code=422)
    key = uuid4().hex
    shown = desk.preview("scoped", key=key)
    assert desk.preview("scoped", key=key) == shown
    elsewhere = desk.base + "/campaigns/" + sorted(make_client_data(api, desk.base, owner, "Gateway")["campaigns"])[0]
    for kind, fields in (("preview_action", {}), ("retarget_action", {"target": desk.target("social")}), ("execute", {"preview_id": shown["id"]})):
        desk.send(kind, "scoped", by=reader(api, owner, "editor"), code=404, **fields)
        desk.send(kind, "scoped", by=account(api, "GatewayB"), code=404, **fields)
        # a campaign without an approved plan refuses every execution before it looks for the action
        desk.send(kind, "scoped", root=elsewhere, code=409 if kind == "execute" else 404, **fields)
        desk.send(kind, "unknown", code=404, **fields)
    desk.send("execute", "scoped", preview_id=shown["id"])
    # an action that was never previewed nor moved executes as before, and a preview id that does not exist is refused
    desk.authorized("plain")
    desk.stopped("plain", "current preview", preview_id=shown["id"])
    assert desk.send("execute", "plain")["value"]["state"] == "executed"


def the_dispatcher_stops_too(desk, monkeypatch):
    secret = uuid4().hex + uuid4().hex
    monkeypatch.setenv("AMC_SANDBOX_DISPATCH_KEY", secret)
    # the dispatch route answers a loopback caller only; the in-process client names its own address
    service = TestClient(app, client=("127.0.0.1", 50000)) if isinstance(desk.api, TestClient) else desk.api

    def dispatch(code):
        answer = service.post(desk.root + "/sandbox/dispatch", headers=desk.owner["headers"] | {"X-AMC-Sandbox-Dispatch": secret}, json={
            "kind": "execute", "request_id": "dispatch-timed", "plan_id": desk.plan["id"], "action_id": "timed"})
        assert answer.status_code == code, answer.text[:400]
        return answer.json()

    desk.authorized("timed", mode="scheduled")
    desk.preview("timed")
    desk.send("retarget_action", "timed", target=desk.target("social", "scheduled"))
    desk.allow("timed")
    receipts = desk.view()["receipts"]
    assert "target changed after the preview" in dispatch(409)["detail"]
    assert desk.view()["receipts"] == receipts
    fresh = desk.preview("timed")
    assert dispatch(200)["value"]["sandbox_output"] == fresh["effect"]


WALKS = {"target": a_changed_target_stops, "right": a_withdrawn_right_stops, "hands": nobody_authorizes_their_own_part, "scope": the_preview_keeps_its_scope}


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("walk", WALKS)
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_a_changed_target_or_a_withdrawn_right_stops_execution_until_a_new_preview(api, workforce, monkeypatch, case, walk):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, case)
    WALKS[walk](Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor))


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_local_dispatcher_needs_a_new_preview_after_the_target_moved(api, workforce, monkeypatch):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[1])
    the_dispatcher_stops_too(Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor), monkeypatch)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_commands_sent_before_previews_existed_keep_their_request_digest(api, workforce, monkeypatch):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    desk = Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor)
    receipts = {"authorize": desk.authorized("earlier", key="earlier-authorize"), "execute": desk.send("execute", "earlier", key="earlier-execute")}
    with Session(workforce[6]) as db:
        for kind, extra in (("authorize", {}), ("execute", {"outcome": "success"})):
            sent = {"kind": kind, "request_id": "earlier-" + kind, "plan_id": plan["id"], "action_id": "earlier", **extra}
            assert db.get(KnowledgeCommand, receipts[kind]["id"]).request_digest == digest(canonical(sent))


@PG
def test_preview_target_right_and_scope_on_restricted_postgres(pool, monkeypatch):
    base, owner, _, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))

    def member(_api, tenant, user, role):  # the in-process client of the pool has no fixture session to borrow
        pool.owner.execute("update memberships set role=%s where tenant_id=%s and user_id=%s", (role, tenant, user))

    desk = Gateway(pool.api, base, owner, doc, snap, plan, reader(pool.api, owner, "editor"), member)
    for walk in WALKS.values():
        walk(desk)
    the_dispatcher_stops_too(desk, monkeypatch)

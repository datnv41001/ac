"""Image withdrawal while a Marketing Studio draft is open."""

from base64 import b64decode
from copy import deepcopy
from hashlib import sha256
from uuid import uuid4

import pytest

from app import c3_assets, c3_studio, campaign_channels
from campaign_planner_fixtures import CASES, facts
from knowledge_fixtures import accepted
from test_channel_editions import commission, pool as registry_pool, sqlite_channel, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG
from test_studio_postgres import agency_draft

pool = registry_pool
workforce = workforce_fixture


def change_kit(api, doc, actor, action, current, **extra):
    body = {"key": uuid4().hex, "action": action, "expected_revision": current["revision"]}
    if action != "propose":
        body["expected_digest"] = current["digest"]
    return api.post(doc + "/studio/brand-kit", headers=actor["headers"], json=body | extra)


def read_kit(api, doc, actor):
    return accepted(api.get(doc + "/studio/brand-kit", headers=actor["headers"]))


def check_image(view):
    raw = b64decode(view["preview"], validate=True)
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    assert sha256(raw).hexdigest() == view["kit"]["image_sha256"]


def save_edition(api, doc, actor, view, groups, **extra):
    return api.patch(doc + "/studio", headers=actor["headers"], json={
        "expected_revision": view["revision"], "delivery_version": campaign_channels.VERSION,
        "expected_plan_digest": view["channel_edition"]["plan"]["plan_digest"], "groups": groups, **extra,
    })


def exercise_kit(api, doc, owner, editor, reviewer, snap, plan):
    empty = read_kit(api, doc, owner)
    assert (empty["revision"], empty["state"], empty["kit"], empty["preview"], empty["digest"]) == (0, "empty", None, None, None)
    assert change_kit(api, doc, editor, "propose", empty, design="lagoon").status_code in (403, 404)
    key = uuid4().hex
    proposed = accepted(change_kit(api, doc, owner, "propose", empty, design="lagoon", key=key))
    assert proposed["state"] == "proposed" and proposed["revision"] == 1
    assert accepted(change_kit(api, doc, owner, "propose", empty, design="lagoon", key=key)) == proposed
    assert change_kit(api, doc, owner, "propose", empty, design="orchid", key=key).status_code == 409
    assert read_kit(api, doc, editor)["preview"] is None
    assert change_kit(api, doc, owner, "approve", proposed).status_code == 403
    assert change_kit(api, doc, editor, "approve", proposed).status_code in (403, 404)
    assert change_kit(api, doc, reviewer, "approve", proposed, expected_digest="0" * 64).status_code in (409, 412)
    assert change_kit(api, doc, reviewer, "approve", proposed, expected_revision=0).status_code in (409, 412)

    view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
    assert view["channel_edition"]["plan"]["plan_digest"] == plan["digest"]
    groups = c3_studio.compose(snap["workflow"], snap["projection"]) | view["channel_edition"]["groups"]
    assert save_edition(api, doc, owner, view, groups, brand_image=proposed["digest"]).status_code == 409
    chosen = read_kit(api, doc, reviewer)
    assert chosen["can_approve"] and not read_kit(api, doc, owner)["can_approve"]
    check_image(chosen)
    approved = accepted(change_kit(api, doc, reviewer, "approve", proposed))
    assert approved["state"] == "approved" and approved["revision"] == 2 and approved["digest"] != proposed["digest"]
    visible = read_kit(api, doc, editor)
    assert visible["digest"] == approved["digest"] and visible["state"] == "approved"
    check_image(visible)
    kit = visible["kit"]
    assert kit["design"] == "lagoon"
    assert kit["manifest"] == {k: snap[k] for k in ("id", "digest")}
    assert kit["guidelines"] == {k: snap["projection"]["brand_guidelines"][k] for k in ("digest", "revision")}
    saved = accepted(save_edition(api, doc, owner, view, groups, brand_image=approved["digest"]))
    assert saved["brand_image"] == approved["digest"]
    return doc, owner, editor, reviewer


def setup_brand_kit(api, workforce, monkeypatch):
    """Return a saved edition with a live approved image for API and browser tests."""
    owner, buyer = workforce[:2]
    doc, snap, plan, editor, _, _ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    return exercise_kit(api, doc, owner, editor, reader(api, owner, "admin"), snap, plan)


def check_withdrawal(api, doc, owner, editor, reviewer, buyer, observer=None):
    assert api.get(doc + "/studio/brand-kit", headers=buyer["headers"]).status_code == 404
    current = read_kit(api, doc, editor)
    assert change_kit(api, doc, editor, "withdraw", current).status_code in (403, 404)
    url = doc + "/studio"
    before = accepted(api.get(url, headers=editor["headers"]))
    retained = accepted(save_edition(api, doc, editor, before, before["groups"]))
    assert retained["brand_image"] == current["digest"]
    opened = accepted(api.get(url, headers=editor["headers"]))
    assert opened["brand_image"] == current["digest"]
    changed = deepcopy(opened["groups"])
    changed["ad"]["description"] += " Xem thêm."

    key = uuid4().hex

    def withdraw():
        return change_kit(api, doc, owner, "withdraw", current, key=key)

    if observer is not None:
        withdrawn = accepted(withdraw_first(observer, withdraw, lambda: save_edition(api, doc, editor, opened, changed)))
    else:
        withdrawn = accepted(withdraw())
    assert withdrawn["state"] == "withdrawn" and withdrawn["revision"] == 3 and withdrawn["digest"] != current["digest"]
    assert accepted(change_kit(api, doc, owner, "withdraw", current, key=key)) == withdrawn
    revoked = read_kit(api, doc, editor)
    assert revoked["state"] == "withdrawn" and revoked["digest"] == withdrawn["digest"] and revoked["preview"] is None
    for extra in ({}, {"brand_image": current["digest"]}):
        assert save_edition(api, doc, editor, opened, changed, **extra).status_code == 409
    assert api.post(doc + "/submit", headers=editor["headers"]).status_code == 409
    after = accepted(api.get(url, headers=editor["headers"]))
    for field in ("revision", "history", "status", "groups", "asset_digests", "brand_image", "preview"):
        assert after[field] == opened[field], field

    clean = accepted(save_edition(api, doc, editor, opened, changed, brand_image=None))
    assert clean["brand_image"] is None and clean["groups"] == changed and clean["revision"] == opened["revision"] + 1
    assert save_edition(api, doc, editor, opened, changed, brand_image=None).status_code == 412
    proposal = accepted(change_kit(api, doc, owner, "propose", withdrawn, design="orchid"))
    assert proposal["revision"] == 4
    replacement = accepted(change_kit(api, doc, reviewer, "approve", proposal))
    assert replacement["revision"] == 5 and replacement["state"] == "approved"
    fresh = read_kit(api, doc, editor)
    check_image(fresh)
    assert fresh["kit"]["design"] == "orchid" and fresh["kit"]["image_sha256"] != current["kit"]["image_sha256"]
    assert fresh["digest"] == replacement["digest"] != current["digest"]
    assert save_edition(api, doc, editor, clean, changed, brand_image=current["digest"]).status_code == 409
    rebound = accepted(save_edition(api, doc, editor, clean, changed, brand_image=fresh["digest"]))
    assert rebound["brand_image"] == fresh["digest"]
    assert "base64" not in str(rebound["preview"])
    accepted(api.post(doc + "/submit", headers=editor["headers"]))


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_open_editor_withdrawal_sqlite(api, workforce, monkeypatch):
    check_withdrawal(api, *setup_brand_kit(api, workforce, monkeypatch), workforce[1])


@PG
def test_open_editor_withdrawal_restricted_postgres(pool):
    api = pool.api
    base, owner, buyer, _, cid = pool.cases[0]
    plan = {}

    def before(snap, *_):
        plan.update(commission(api, base, owner, cid, snap))

    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=before, approved_facts=facts(CASES[0]))
    editor, reviewer = reader(api, owner, "editor"), reader(api, owner, "admin")
    exercise_kit(api, doc, owner, editor, reviewer, snap, plan)
    kit_url = doc + "/studio/brand-kit"
    assert api.get(kit_url, headers=pool.cases[1][2]["headers"]).status_code == 404
    other = pool.cases[2][1]
    foreign = kit_url.replace(owner["tenant"], other["tenant"])
    assert api.get(foreign, headers=other["headers"]).status_code == 404
    assert api.get(kit_url, headers=other["headers"]).status_code == 404
    check_withdrawal(api, doc, owner, editor, reviewer, buyer, pool.owner)


def exercise_export(api, doc, owner, editor, reviewer, snap, plan, approved, buyer):
    """The same draft, review and creative package stop being usable when the image grant ends."""
    from base64 import b64decode
    from datetime import timedelta
    from hashlib import sha256

    from app.models import utcnow
    from test_c3_content_gate import approve

    studio = doc + "/studio"
    production = studio + "/production"
    kit = approved["kit"]
    view = accepted(api.get(studio, headers=editor["headers"]))
    assert view["mode"] == "saved" and view["status"] == "draft"
    assert plan["manifests"]["landing"]["id"] == snap["id"]
    submitted = accepted(api.post(doc + "/submit", headers=editor["headers"]))
    terms = {"expected_qa_revision": view["revision"], "expected_content_digest": submitted["qa_evidence"]["content_digest"]}

    def sign(group):
        return api.post(studio + "/approvals", headers=reviewer["headers"], json={
            "group": group, "expected_revision": view["revision"], "expected_asset_digest": view["asset_digests"][group],
            "note": "Đã đối chiếu nội dung và quyền dùng hình minh họa trong bản nháp."})

    for group in view["groups"]:
        accepted(sign(group))
    accepted(approve(api, doc, reviewer, terms))
    request = {
        "kind": "creative", "expected_version": 0, "expected_revision": view["revision"], "expected_plan_digest": plan["digest"],
        "expected_groups": {k: view["asset_digests"][k] for k in ("copy", "creative_brief")},
    }
    assert api.post(production, headers=owner["headers"], json=request | {"palette": "forest"}).status_code == 409
    package = accepted(api.post(production, headers=owner["headers"], json=request))
    path = production + "/" + package["id"]
    files = path + "/files/"
    original = accepted(api.get(files + "source.png", headers=owner["headers"]))
    image = b64decode(original["base64"], validate=True)
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert sha256(image).hexdigest() == original["sha256"] == kit["image_sha256"] == package["master"]["source"]["sha256"]
    verdict = {"expected_digest": package["digest"], "note": "Đã kiểm tra ảnh nguồn và các bản dựng đúng với quyền thử nghiệm."}
    signed = accepted(api.post(path + "/approve", headers=reviewer["headers"], json=verdict))
    assert signed["digest"] == package["digest"]

    # First prove that replaying these exact requests works with the grant still active.
    accepted(sign("creative_brief"))
    accepted(approve(api, doc, reviewer, terms))
    assert accepted(api.post(production, headers=owner["headers"], json=request))["id"] == package["id"]
    assert accepted(api.post(path + "/approve", headers=reviewer["headers"], json=verdict)) == signed

    share = {**terms, "expires_at": (utcnow() + timedelta(days=1)).isoformat()}
    shared = accepted(api.post(doc + "/share", headers=owner["headers"], json=share))
    assert accepted(api.post(doc + "/share", headers=owner["headers"], json=share))["id"] == shared["id"]
    portal = doc.split("/deliverables/")[0] + "/reviews/" + shared["id"]
    buyer_view = accepted(api.get(portal, headers=buyer["headers"]))
    assert all(secret not in str(buyer_view) for secret in (kit["image_sha256"], approved["digest"], "base64", "brand_image"))
    accepted(change_kit(api, doc, owner, "withdraw", approved))
    assert accepted(api.get(portal, headers=buyer["headers"]))["preview"] == buyer_view["preview"]
    assert sign("creative_brief").status_code == 409
    assert approve(api, doc, reviewer, terms).status_code == 409
    assert api.post(production, headers=owner["headers"], json=request).status_code == 409
    assert api.post(path + "/approve", headers=reviewer["headers"], json=verdict).status_code == 409
    for filename in ("source.png", "landscape.png", "preview.webm", "master.json"):
        assert filename in package["files"]
        blocked = api.get(files + filename, headers=owner["headers"])
        assert blocked.status_code == 409 and "base64" not in blocked.json()
    assert api.post(doc + "/share", headers=owner["headers"], json=share).status_code == 409
    detached = accepted(save_edition(api, doc, editor, view, view["groups"], brand_image=None))
    assert detached["brand_image"] is None
    assert api.get(files + "source.png", headers=owner["headers"]).status_code == 409
    assert accepted(api.get(production, headers=owner["headers"]))[0]["image_withdrawn"]
    # Reapproving identical bytes is a new right. Neither the previous grant nor its files revive.
    revoked = read_kit(api, doc, owner)
    proposed = accepted(change_kit(api, doc, owner, "propose", revoked, design=kit["design"]))
    new = accepted(change_kit(api, doc, reviewer, "approve", proposed))
    assert new["kit"]["image_sha256"] == kit["image_sha256"] and new["digest"] != approved["digest"]
    assert api.get(files + "source.png", headers=owner["headers"]).status_code == 409
    assert save_edition(api, doc, editor, detached, view["groups"], brand_image=approved["digest"]).status_code == 409


def withdraw_first(observer, withdraw, save):
    # Race two signed HTTP requests and observe the real PostgreSQL waiter before releasing the winner.
    from concurrent.futures import ThreadPoolExecutor
    from queue import Queue
    from threading import Event

    from sqlalchemy import event, text
    from sqlalchemy.orm import Session
    from test_verified_identity import wait_for_lock

    entered, release = Queue(), Event()

    def hold(session):
        if not release.is_set():
            session.flush()
            entered.put(session.connection().scalar(text("select pg_backend_pid()")))
            assert release.wait(timeout=20)

    event.listen(Session, "before_commit", hold)
    try:
        with ThreadPoolExecutor(2) as workers:
            try:
                a = workers.submit(withdraw)
                pid = entered.get(timeout=10)
                b = workers.submit(save)
                wait_for_lock(observer, pid)
            finally:
                release.set()
            response = a.result(timeout=15)
            assert b.result(timeout=15).status_code == 409
            return response
    finally:
        event.remove(Session, "before_commit", hold)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_creative_files_require_the_original_grant_sqlite(api, workforce, monkeypatch):
    owner, buyer = workforce[:2]
    doc, snap, plan, editor, _, _ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    reviewer = reader(api, owner, "admin")
    exercise_kit(api, doc, owner, editor, reviewer, snap, plan)
    exercise_export(api, doc, owner, editor, reviewer, snap, plan, read_kit(api, doc, owner), buyer)


@PG
def test_creative_files_require_the_original_grant_postgres(pool):
    api = pool.api
    base, owner, buyer, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=facts(CASES[0]),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, cid, snap)))
    editor, reviewer = reader(api, owner, "editor"), reader(api, owner, "admin")
    exercise_kit(api, doc, owner, editor, reviewer, snap, plan)
    exercise_export(api, doc, owner, editor, reviewer, snap, plan, read_kit(api, doc, owner), buyer)

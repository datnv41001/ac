"""A correct landing benefit cannot cover a missing qualifier in the channel's SEO description."""
from copy import deepcopy
from datetime import timedelta
import json
import os
from pathlib import Path

import pytest

from app import c3_assets, c3_customer_assets, c3_studio, campaign_channels
from app.models import utcnow
from agency_fixtures import account
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_c3_content_gate import approve
from test_channel_editions import commission, sqlite_channel, workforce  # noqa: F401
from test_claim_desk import reader
from test_registry import PG, pool  # noqa: F401
from test_studio_postgres import agency_draft

FIELD = "studio.seo.meta_description"


def save_description(api, doc, actor, current, groups, plan, text):
    draft = deepcopy(groups)
    draft["seo"]["meta_description"] = text
    return accepted(api.patch(doc + "/studio", headers=actor["headers"], json={
        "delivery_version": campaign_channels.VERSION, "expected_plan_digest": plan["digest"],
        "expected_revision": current["revision"], "groups": draft}))


def submit(api, doc, actor):
    submitted = accepted(api.post(doc + "/submit", headers=actor["headers"]))
    return {"expected_qa_revision": submitted["qa_revision"], "expected_content_digest": submitted["qa_evidence"]["content_digest"]}


def omit_condition(api, doc, owner, snap, plan):
    view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
    groups = c3_studio.compose(snap["workflow"], snap["projection"]) | view["channel_edition"]["groups"]
    fact = next(f for f in snap["projection"]["facts"] if f.get("qualifiers") and not f.get("price"))
    source, = [s["text"] for s in view["references"] if s["handle"] == fact["id"]]
    assert groups["copy"]["benefit"] == source and all(q in source for q in fact["qualifiers"])
    bad = save_description(api, doc, owner, view, groups, plan, fact["wording"])
    assert bad["groups"]["copy"] == groups["copy"] and not bad["quality_issues"]
    offer, = [item for item in bad["segment_suggestions"] if item["field"] == FIELD]
    assert offer["original"] == fact["wording"] and offer["evidence"] == source
    assert offer["handles"] == [fact["id"]] and offer["reason"] == "missing_qualifier"
    return bad, fact, offer


def check_seo(api, base, owner, buyer, other, outsider, doc, snap, plan, editor, platform):
    bad, fact, offer = omit_condition(api, doc, owner, snap, plan)
    reviewer = reader(api, owner, "admin")
    terms = submit(api, doc, editor)
    for actor in (other, outsider, buyer):
        for endpoint in ("/studio", "/content-evidence"):
            assert api.get(doc + endpoint, headers=actor["headers"]).status_code == 404

    def sign(view, group, actor=reviewer):
        return api.post(doc + "/studio/approvals", headers=actor["headers"], json={
            "group": group, "expected_revision": view["revision"], "expected_asset_digest": view["asset_digests"][group],
            "note": "Đối chiếu điều kiện với dữ kiện và phạm vi áp dụng."})

    def share(current):
        return api.post(doc + "/share", headers=owner["headers"], json={
            **current, "expires_at": (utcnow() + timedelta(days=1)).isoformat()})

    report = accepted(api.get(doc + "/content-evidence", headers=reviewer["headers"]))
    problem, = [r for r in report["statements"] if r["field"] == FIELD]
    assert not report["ready"] and problem["id"] == offer["finding"]
    assert problem["outcome"] == "contradiction" and problem["reason"] == "missing_qualifier"
    assert problem["handles"] == [fact["id"]]
    assert "copy" in accepted(sign(bad, "copy"))["approvals"]
    blocked = sign(bad, "seo")
    assert blocked.status_code == 409 and "evidence of every field" in blocked.text
    assert approve(api, doc, reviewer, terms).status_code == 409
    assert share(terms).status_code == 409

    # Pasting just the benefit still triggers the independent repetition check.
    duplicate = save_description(api, doc, editor, bad, bad["groups"], plan, offer["evidence"])
    assert not duplicate["approvals"]
    assert {"group": "seo", "field": "meta_description", "reason": "repetition"} in duplicate["quality_issues"]
    submit(api, doc, editor)
    assert sign(duplicate, "seo").status_code == 409
    restored = save_description(api, doc, editor, duplicate, bad["groups"], plan, offer["original"])
    fresh, = [s for s in restored["segment_suggestions"] if s["field"] == FIELD]
    assert fresh["finding"] != offer["finding"] and fresh["proposed"] == offer["proposed"]
    final = save_description(api, doc, owner, restored, restored["groups"], plan, fresh["proposed"])
    assert not final["quality_issues"] and final["groups"]["copy"] == bad["groups"]["copy"]
    assert not final["approvals"] and sign(bad, "seo").status_code == 412
    assert final["asset_digests"]["seo"] != bad["asset_digests"]["seo"]
    verified, = [r for r in final["findings"] if r["field"] == FIELD and r["reason"] == "exact_declaration"]
    assert verified["outcome"] == "verified" and verified["handles"] == [fact["id"]]
    assert verified["text"] == offer["evidence"]
    current = submit(api, doc, editor)
    assert accepted(api.get(doc + "/studio", headers=owner["headers"]))["requires_other_reviewer"]
    assert not accepted(api.get(doc + "/studio", headers=reviewer["headers"]))["requires_other_reviewer"]
    assert sign(final, "seo", owner).status_code == 403
    assert sign(final | {"revision": bad["revision"]}, "seo").status_code == 412
    assert sign(final | {"asset_digests": bad["asset_digests"]}, "seo").status_code == 412
    assert share(terms).status_code == 412
    for group in final["groups"]:
        accepted(sign(final, group))
    accepted(approve(api, doc, reviewer, current))
    shared = accepted(share(current))
    portal = base + "/reviews/" + shared["id"]
    for actor in (other, outsider):
        assert api.get(portal, headers=actor["headers"]).status_code == 404
    received = accepted(api.get(portal, headers=buyer["headers"]))
    assert received["preview"] == shared["preview"]
    label = c3_customer_assets.labels(snap["projection"]["locale"])["meta_description"]
    description, = [block.split("\n", 1)[1] for block in received["preview"].split("\n\n") if block.startswith(label + "\n")]
    assert description == fresh["proposed"] and offer["evidence"] in description.splitlines()
    assert all(q in description for q in fact["qualifiers"])
    if folder := os.getenv("AMC_SEO_EVIDENCE"):
        path = Path(folder)
        path.mkdir(parents=True, exist_ok=True)
        receipt = {"synthetic": True, "platform": platform, "plan": plan["digest"], "snapshot": snap["digest"],
                   "bad_revision": bad["revision"], "reason": problem["reason"], "blocked_status": blocked.status_code,
                   "revision": final["revision"], "source": offer["evidence"], "portal_description": description,
                   "asset_digest": final["asset_digests"]["seo"], "portal_digest": shared["digest"]}
        (path / (platform + "-" + plan["digest"][:12] + ".json")).write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf8")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_channel_seo_qualifier_sqlite(api, workforce, monkeypatch, case):  # noqa: F811
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, case)
    owner, buyer, _, base, *_ = workforce
    check_seo(api, base, owner, buyer, other, account(api, "OtherAgency"), doc, snap, plan, editor, "sqlite")


@PG
def test_channel_seo_qualifier_postgres(pool):  # noqa: F811
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}

    def before(snap, *_):
        plan.update(commission(pool.api, base, owner, campaign, snap))

    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=before)
    editor = reader(pool.api, owner, "editor")
    check_seo(pool.api, base, owner, buyer, pool.cases[1][2], pool.y, doc, snap, plan, editor, "postgres")


def test_description_proposal_keeps_source_and_does_not_overwrite_other_sentences():
    from app.seo_qualifiers import description_suggestions

    claim = "Matte surface."
    source = claim + " Indoor use only."
    context = "Explore the fabric sample in Hanoi."
    groups = {"copy": {"benefit": source}, "seo": {"meta_description": claim}}
    controls = {"seo": {"meta_description": context}}
    original = {"field": FIELD, "reason": "missing_qualifier", "proposed": source,
                "original": claim, "start": 0, "end": len(claim), "evidence": source}
    offer, = description_suggestions([original], groups, controls)
    assert offer["proposed"] == source + "\n" + context
    assert offer["evidence"] == original["proposed"] == source
    assert groups["seo"]["meta_description"] == claim
    assert description_suggestions([original], groups, {"seo": {"meta_description": "x" * 5000}}) == []
    for unrelated in (dict(original, field="studio.social.opening"), dict(original, reason="payment_direction")):
        assert description_suggestions([unrelated], groups, controls) == [unrelated]
    padded = dict(original, original=claim + " ", start=1, end=len(claim) + 2)
    groups["seo"]["meta_description"] = " " + claim + " "
    assert description_suggestions([padded], groups, controls)[0]["proposed"] == offer["proposed"]
    groups["seo"]["meta_description"] = claim
    groups["copy"]["benefit"] = "Another source."
    assert description_suggestions([original], groups, controls) == [original]
    groups["copy"]["commercial_terms"] = source
    groups["seo"]["meta_description"] = claim + "\n" + context
    assert description_suggestions([original], groups, controls) == [original]

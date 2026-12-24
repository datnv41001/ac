"""MKT-04 · Strategy — «So sánh 2 định vị theo nhu cầu. Battlecard cho Sales kèm qualifier.» (AD-11, part one).

Two positioning drafts of one approved brief are compared against the needs the brief itself names. Only sentences of drafts
that another approver approved are read; every remark quotes such a sentence as written, with the qualifier of the approved
fact it repeats, and a need without an approved sentence stays open instead of being filled. The battlecard goes to the sales
staff of the same tenant; another tenant and a client do not read it.
"""
from uuid import uuid4

import pytest
from agency_fixtures import account, create
from app import c3_assets
from c3_fixtures import withdraw
from fastapi import HTTPException
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_claim_desk import reader

LEFT = "Tấm gỗ tiêu âm Mộc dành cho Nhà thầu phòng thu. Lớp mặt phủ veneer, dùng trong nhà. Gửi yêu cầu báo giá theo hộp để chốt số lượng."
RIGHT = "Đề xuất định vị tấm gỗ tiêu âm Mộc qua quy cách đối chiếu được."
FIRST, SECOND, THIRD = [part.rstrip(".") + "." for part in LEFT.split(". ")]
UNAPPROVED = "Hai bản định vị phải được duyệt trước khi so."
SELF = "Không tự duyệt bản nháp của mình"
SAME_BRIEF = "cùng một manifest đã duyệt"
CHOOSE = "Chọn đúng hai bản nháp"


def _inputs(api, owner, customer, scope):
    """Two approved tasks of the first case in one campaign (a strategy task and a landing task); the landing one comes first."""
    cid = next(iter(scope["campaigns"]))
    campaigns = accepted(api.get("/api/tenants/" + owner["tenant"] + "/campaigns", headers=owner["headers"]))
    brand = next(c["brand_id"] for c in campaigns if c["id"] == cid)
    snaps, setup = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, CASES[0])
    return "/api/tenants/" + owner["tenant"] + "/campaigns/" + cid + "/engine/gtm", snaps[1], snaps[0], setup


def _other_tenant(api):
    """A second tenant with one client, one brand, one campaign and a client viewer of that client (the brief needs one)."""
    owner, buyer = account(api, "AgencyB"), account(api, "BuyerB")
    base = "/api/tenants/" + owner["tenant"]
    client = create(api, base + "/clients", owner, {"name": "Client B"})["id"]
    brand = create(api, base + "/brands", owner, {"client_id": client, "name": "Brand B"})["id"]
    campaign = create(api, base + "/campaigns", owner, {"brand_id": brand, "name": "Campaign B", "brief": "Synthetic marketing brief",
                                                        "objective": "Verify body identifiers"})["id"]
    invite_member(api, base, owner["headers"], buyer["headers"], email=buyer["email"], role="client_viewer", client_id=client)
    return owner, buyer, client, brand, campaign


def _draft(api, gtm, who, snap, text):
    return accepted(api.post(gtm + "/positionings", headers=who["headers"], json={"key": uuid4().hex, "manifest_id": snap["id"], "text": text}))


def _approve(api, gtm, who, draft, digest=None):
    return api.post(gtm + "/positionings/" + draft["id"] + "/approve", headers=who["headers"],
                    json={"key": uuid4().hex, "expected_digest": digest or draft["digest"]})


def _issue(api, gtm, who, left, right, **changes):
    body = {"key": uuid4().hex, "left": left["id"], "right": right["id"], "left_digest": left["digest"], "right_digest": right["digest"]}
    return api.post(gtm + "/battlecards", headers=who["headers"], json=body | changes)


def test_two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences(api, agency):
    owner, _, ((customer, scope), (other, _)) = agency
    gtm, snap, _, _ = _inputs(api, owner, customer, scope)
    admin = reader(api, owner, "admin")
    # each approver writes one draft and the other approves it
    left, right = _draft(api, gtm, owner, snap, LEFT), _draft(api, gtm, admin, snap, RIGHT)
    assert (left["status"], left["sentences"]) == ("proposed", [FIRST, SECOND, THIRD])
    assert [(d["id"], d["status"], d["approval"]) for d in accepted(api.get(gtm + "/positionings", headers=owner["headers"]))] == [
        (left["id"], "proposed", None), (right["id"], "proposed", None)]
    assert (left["digest"], left["manifest"]["id"], left["manifest"]["digest"]) and left["manifest"]["brief_id"]
    assert (left["manifest"]["id"], left["manifest"]["digest"]) == (snap["id"], snap["digest"])
    # a draft nobody approved yet cannot be compared
    refused = _issue(api, gtm, admin, left, right)
    assert refused.status_code == 409 and UNAPPROVED in refused.text, refused.text[:300]
    assert accepted(api.get(gtm + "/battlecards", headers=owner["headers"])) == []
    for one, who in ((left, admin), (right, owner)):
        approved = accepted(_approve(api, gtm, who, one))
        assert (approved["id"], approved["status"], approved["digest"]) == (one["id"], "approved", one["digest"])
    card = accepted(_issue(api, gtm, admin, left, right))
    needs = {n["id"]: n for n in card["comparison"]["needs"]}
    assert (needs["audience"]["left"]["quote"], needs["audience"]["right"]["quote"], needs["audience"]["verdict"]) == (FIRST, None, "left")
    assert needs["conditions"]["left"] == {"quote": SECOND, "matched": ["Dùng trong nhà."], "qualifiers": ["Dùng trong nhà."]}
    assert (needs["product"]["verdict"], needs["product"]["left"]["quote"], needs["product"]["right"]["quote"]) == ("both", FIRST, RIGHT)
    assert (needs["objective"]["left"]["quote"], needs["objective"]["verdict"]) == (None, "neither")
    assert (needs["next_step"]["left"]["quote"], needs["next_step"]["left"]["matched"]) == (THIRD, ["Gửi yêu cầu báo giá theo hộp."])
    assert (card["comparison"]["score"], card["comparison"]["chosen"]) == ({"left": 4, "right": 1}, "left")
    # the card names its reader, the chosen positioning as written, the approved sentences with their qualifiers and what is still open
    assert (card["recipient_role"], card["positioning"], card["chosen_text"]) == ("Sales", "left", LEFT)
    assert [(line["need"], line["quote"], line["qualifiers"]) for line in card["sales_lines"]] == [
        ("audience", FIRST, []), ("product", FIRST, []), ("next_step", THIRD, []), ("conditions", SECOND, ["Dùng trong nhà."])]
    assert [n["id"] for n in card["open_needs"]] == ["objective"]
    # the card repeats the approved facts as the approved manifest renders them (a price fact as its approved price line)
    facts = card["approved_facts"]
    assert (facts[0]["wording"], facts[0]["qualifiers"]) == ("Lớp mặt phủ veneer.", ["Dùng trong nhà."])
    assert (facts[1]["category"], facts[1]["qualifiers"]) == ("price", ["Xác nhận số lượng trước khi đặt."]) and "430000" in facts[1]["wording"]
    assert card["conditions"] == ["Dùng trong nhà.", "Xác nhận số lượng trước khi đặt."]
    assert (card["sides"]["left"]["draft_id"], card["sides"]["left"]["approved_by"]) == (left["id"], admin["id"])
    assert (card["sides"]["right"]["draft_id"], card["sides"]["right"]["approved_by"]) == (right["id"], owner["id"])
    assert (card["manifest"]["id"], card["manifest"]["digest"]) == (snap["id"], snap["digest"])
    # the same key with the same inputs hands back the same card; a changed input under that key is refused
    body = {"key": uuid4().hex, "left": left["id"], "right": right["id"], "left_digest": left["digest"], "right_digest": right["digest"]}
    again = accepted(api.post(gtm + "/battlecards", headers=admin["headers"], json=body))
    assert again["id"] == accepted(api.post(gtm + "/battlecards", headers=admin["headers"], json=body))["id"] and again["id"] != card["id"]
    assert api.post(gtm + "/battlecards", headers=admin["headers"], json=body | {"right": left["id"]}).status_code == 409
    # the sales staff of the same tenant read the cards and the drafts; a client of the tenant and another tenant do not
    viewer = reader(api, owner, "viewer")
    assert [c["id"] for c in accepted(api.get(gtm + "/battlecards", headers=viewer["headers"]))] == [card["id"], again["id"]]
    assert [d["status"] for d in accepted(api.get(gtm + "/positionings", headers=viewer["headers"]))] == ["approved", "approved"]
    assert api.get(gtm + "/battlecards", headers=customer["headers"]).status_code == 404
    foreign = account(api, "AgencyB")
    assert api.get(gtm + "/battlecards", headers=foreign["headers"]).status_code == 404
    assert api.get(gtm + "/positionings", headers=foreign["headers"]).status_code == 404


def test_the_comparison_reads_whole_terms_of_the_approved_brief_and_never_fills_an_open_need():
    from app.campaign_gtm import compare_positionings, needs_of

    projection = {
        "audience": "Nhà thầu phòng thu", "product": "Tấm gỗ tiêu âm Mộc", "objective": "Tăng yêu cầu báo giá tấm gỗ cho dự án phòng thu",
        "locale": "vi-VN", "facts": [{"wording": "Lớp mặt phủ veneer.", "qualifiers": ["Dùng trong nhà."]}],
        "task_intent": {"buyer_action": "rfq", "requirements": ["Gửi yêu cầu báo giá theo hộp."]},
    }
    needs = needs_of(projection)
    assert [(n["id"], n["at_least"]) for n in needs] == [("audience", 1), ("product", 1), ("objective", 2), ("next_step", 1), ("conditions", 1)]
    assert [n["terms"] for n in needs if n["id"] == "objective"] == [["phòng", "tăng"]]
    # a part of a term is not the term; one word of the objective is not the objective
    partial = ["Nhà thầu.", "Gỗ tiêu âm.", "Yêu cầu báo giá.", "Phòng thu."]
    comparison = compare_positionings(projection, partial, partial)
    assert [n["verdict"] for n in comparison["needs"]] == ["neither"] * 5 and comparison["chosen"] == "tie"
    assert all(n["left"]["quote"] is None and n["left"]["qualifiers"] == [] for n in comparison["needs"])
    # a qualifier counts with the approved sentence that carries it, quoted as written even without its last full stop
    lines = [FIRST, "Lớp mặt phủ veneer, dùng trong nhà", "Yêu cầu báo giá cho dự án phòng thu, tăng lựa chọn."]
    comparison = compare_positionings(projection, lines, [RIGHT])
    rows = {n["id"]: n for n in comparison["needs"]}
    assert (rows["audience"]["verdict"], rows["audience"]["left"]) == ("left", {"quote": FIRST, "matched": ["Nhà thầu phòng thu"], "qualifiers": []})
    assert (rows["product"]["verdict"], rows["product"]["right"]["quote"]) == ("both", RIGHT)
    assert (rows["objective"]["verdict"], rows["objective"]["left"]["matched"]) == ("left", ["phòng", "tăng"])
    assert rows["conditions"]["left"] == {"quote": "Lớp mặt phủ veneer, dùng trong nhà", "matched": ["Dùng trong nhà."], "qualifiers": ["Dùng trong nhà."]}
    assert (rows["next_step"]["verdict"], comparison["score"], comparison["chosen"]) == ("neither", {"left": 4, "right": 1}, "left")
    # the qualifier of an approved fact rides with every sentence that repeats the fact's wording
    ride = compare_positionings(projection, ["Lớp mặt phủ veneer dành cho Nhà thầu phòng thu."], [])
    assert (ride["needs"][0]["verdict"], ride["needs"][0]["left"]["qualifiers"]) == ("left", ["Dùng trong nhà."])
    # without approved requirements the brief's call to action stands for the next step; a short objective needs all its words
    bare = needs_of(projection | {"task_intent": {"buyer_action": "rfq"}})
    assert [n["terms"] for n in bare if n["id"] == "next_step"] == [["Yêu cầu báo giá"]]
    short = [n for n in needs_of(projection | {"objective": "Tăng doanh số"}) if n["id"] == "objective"]
    assert (short[0]["terms"], short[0]["at_least"]) == (["doanh", "tăng"], 2)
    one = [n for n in needs_of(projection | {"objective": "Bán chạy"}) if n["id"] == "objective"]
    assert (one[0]["terms"], one[0]["at_least"]) == (["chạy"], 1)
    bare = [n for n in needs_of(projection | {"objective": "Bán"}) if n["id"] == "objective"]
    assert (bare[0]["terms"], bare[0]["at_least"]) == ([], 1)
    empty = compare_positionings(projection | {"objective": "Bán"}, [FIRST], [RIGHT])
    assert [n["verdict"] for n in empty["needs"] if n["id"] == "objective"] == ["neither"]


def test_a_draft_whose_manifest_changed_after_it_was_written_is_stopped(monkeypatch):
    from types import SimpleNamespace

    import app.campaign_gtm as gtm_module

    looked = []
    monkeypatch.setattr(gtm_module, "selection", lambda store, cid, mid, stage: looked.append((cid, mid, stage)) or (SimpleNamespace(digest="e" * 64), {}, {}))
    draft = {"manifest": {"id": "m", "digest": "0" * 64, "brief_id": "b"}}
    with pytest.raises(HTTPException, match="Nguồn của bản nháp đã đổi") as stopped:
        gtm_module.approved_source(None, "c1", draft)
    assert stopped.value.status_code == 409 and looked == [("c1", "m", "queue")]
    # the same digest: the approved projection of the manifest is handed to the comparison
    monkeypatch.setattr(gtm_module, "selection", lambda store, cid, mid, stage: (SimpleNamespace(digest="0" * 64), {}, {"facts": []}))
    assert gtm_module.approved_source(None, "c1", draft)[1] == {"facts": []}


def test_an_identifier_of_another_tenant_in_the_body_is_refused_and_changes_nothing(api, agency):
    """Row 3 of the negative test matrix for the two new routes with identifier fields (pinned in tests/test_body_identifier_inventory.py)."""
    owner, _, ((customer, scope), _) = agency
    gtm, snap, _, _ = _inputs(api, owner, customer, scope)
    foreign, buyer, client, brand, campaign = _other_tenant(api)
    snaps, _ = prepare_inputs(api, foreign, buyer, client, brand, campaign, CASES[0], workflows=(c3_assets.LANDING,))
    theirs = "/api/tenants/" + foreign["tenant"] + "/campaigns/" + campaign + "/engine/gtm"
    their_draft = _draft(api, theirs, foreign, snaps[0], LEFT)
    # the manifest of another tenant in the body of a draft: refused, and no draft appears in either campaign
    mine = accepted(api.get(gtm + "/positionings", headers=owner["headers"]))
    kept = accepted(api.get(theirs + "/positionings", headers=foreign["headers"]))
    refused = api.post(gtm + "/positionings", headers=owner["headers"], json={"key": uuid4().hex, "manifest_id": snaps[0]["id"], "text": LEFT})
    assert refused.status_code == 404, refused.text[:300]
    assert accepted(api.get(gtm + "/positionings", headers=owner["headers"])) == mine
    # a draft of another tenant in the body of a battlecard: refused like an unknown draft (404), and no card is issued anywhere
    admin = reader(api, owner, "admin")
    own = _draft(api, gtm, owner, snap, LEFT)
    accepted(_approve(api, gtm, admin, own))
    for left, right in ((their_draft, own), (own, their_draft)):
        refused = api.post(gtm + "/battlecards", headers=owner["headers"], json={
            "key": uuid4().hex, "left": left["id"], "right": right["id"], "left_digest": left["digest"], "right_digest": right["digest"]})
        assert refused.status_code == 404, refused.text[:300]
    assert accepted(api.get(gtm + "/battlecards", headers=owner["headers"])) == []
    assert accepted(api.get(theirs + "/battlecards", headers=foreign["headers"])) == []
    assert accepted(api.get(theirs + "/positionings", headers=foreign["headers"])) == kept
    # positive control: the caller's own identifiers are accepted, and only in the caller's campaign
    mate = _draft(api, gtm, owner, snap, RIGHT)
    accepted(_approve(api, gtm, admin, mate))
    card = accepted(_issue(api, gtm, owner, own, mate))
    assert [c["id"] for c in accepted(api.get(gtm + "/battlecards", headers=owner["headers"]))] == [card["id"]]
    assert accepted(api.get(theirs + "/battlecards", headers=foreign["headers"])) == []


def test_only_another_approver_approves_and_a_draft_of_another_or_withdrawn_source_cannot_be_paired(api, agency):
    owner, _, ((customer, scope), (bob, _)) = agency
    gtm, snap, other_snap, setup = _inputs(api, owner, customer, scope)
    editor, admin, viewer = reader(api, owner, "editor"), reader(api, owner, "admin"), reader(api, owner, "viewer")
    # the manifest a draft is written against is in admin scope: a viewer, an editor, a client of the tenant, a client of
    # another client and another tenant write no draft
    body = {"key": uuid4().hex, "manifest_id": snap["id"], "text": LEFT}
    for who in (viewer, editor, customer, bob, account(api, "AgencyB")):
        assert api.post(gtm + "/positionings", headers=who["headers"], json=body).status_code == 404
    own = _draft(api, gtm, owner, snap, LEFT)
    # the author never approves their own draft, an editor never approves at all, a wrong digest is refused
    refused = _approve(api, gtm, owner, own)
    assert refused.status_code == 409 and SELF in refused.text, refused.text[:300]
    assert _approve(api, gtm, editor, own).status_code == 404
    assert _approve(api, gtm, admin, own, digest="0" * 64).status_code == 409
    assert accepted(api.get(gtm + "/positionings", headers=viewer["headers"]))[0]["status"] == "proposed"
    accepted(_approve(api, gtm, admin, own))
    assert _approve(api, gtm, admin, own).status_code == 409
    # a draft of another brief cannot be paired with it, and neither can an unknown draft
    foreign = _draft(api, gtm, owner, other_snap, RIGHT)
    accepted(_approve(api, gtm, admin, foreign))
    refused = _issue(api, gtm, owner, own, foreign)
    assert refused.status_code == 409 and SAME_BRIEF in refused.text, refused.text[:300]
    # an unknown draft and a draft of another campaign or tenant answer 404 (nothing tells whether it exists)
    assert _issue(api, gtm, owner, own, {"id": str(uuid4()), "digest": "0" * 64}).status_code == 404
    unknown = api.post(gtm + "/positionings/" + str(uuid4()) + "/approve", headers=admin["headers"], json={"key": uuid4().hex, "expected_digest": "0" * 64})
    assert unknown.status_code == 404
    # a known draft under another digest is refused as well
    refused = _issue(api, gtm, owner, own, foreign, right_digest="0" * 64)
    assert refused.status_code == 409 and CHOOSE in refused.text, refused.text[:300]
    # a viewer and an editor never issue a card
    assert _issue(api, gtm, viewer, own, foreign).status_code == 404 and _issue(api, gtm, editor, own, foreign).status_code == 404
    # once the source is withdrawn a new draft, an approval and a comparison all stop before anything is stored
    mate = _draft(api, gtm, owner, snap, RIGHT)
    accepted(_approve(api, gtm, admin, mate))
    pending = _draft(api, gtm, owner, snap, LEFT)
    withdraw(api, owner, setup)
    kept = accepted(api.get(gtm + "/positionings", headers=owner["headers"]))
    assert api.post(gtm + "/positionings", headers=owner["headers"], json=body | {"key": uuid4().hex}).status_code in (404, 409)
    assert _approve(api, gtm, admin, pending).status_code in (404, 409)
    assert _issue(api, gtm, owner, own, mate).status_code in (404, 409)
    assert accepted(api.get(gtm + "/positionings", headers=owner["headers"])) == kept
    assert accepted(api.get(gtm + "/battlecards", headers=owner["headers"])) == []

"""Positioning drafts of one approved brief, compared by the needs the brief names, and the battlecard for the sales staff (MKT-04).

A positioning draft is written by an approver against an approved task manifest (the manifest is in admin scope, as campaign
plans are). Another approver approves it; the author never approves their own draft. The comparison reads only sentences of
approved drafts: a sentence addresses a need when it contains a whole approved term of that need, and every remark quotes the
sentence as written together with the qualifier of the approved fact it repeats. A need without such a sentence stays open on
the battlecard; nothing is filled in.
"""
import re
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session

from .c3_actions import action_label
from .campaign_planner import campaign_store, selection
from .database import get_db
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand
from .knowledge_store import canonical, conflict, digest, missing
from .models import User, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/gtm", tags=["Campaign positioning"])

DRAFT, APPROVE, CARD = "gtm_positioning", "gtm_positioning_approve", "gtm_battlecard"
SHA256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
RULE = ("Chỉ đọc câu của bản nháp đã duyệt. Một câu nêu một nhu cầu khi chứa nguyên một thuật ngữ đã duyệt của nhu cầu đó "
        "(mục tiêu: ít nhất hai từ). Nhu cầu chưa có câu thì để trống, không tự bổ sung.")


class Draft(Input):
    key: Key
    manifest_id: Ref
    text: Annotated[str, Field(min_length=1, max_length=600)]


class Approval(Input):
    key: Key
    expected_digest: SHA256


class Issue(Input):
    key: Key
    left: Ref
    right: Ref
    left_digest: SHA256
    right_digest: SHA256


def fold(value):
    return " ".join(value.casefold().split())


def term(value):
    """An approved term as it is looked for: case and surrounding space do not matter, nor does its last full stop."""
    return fold(value).rstrip(".!? ")


def sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def needs_of(projection):
    """What the approved brief says the buyer needs to know, each need with the approved words it is measured against."""
    intent = projection["task_intent"]
    step = [r for r in intent.get("requirements", []) if isinstance(r, str)] or [action_label(intent["buyer_action"], projection["locale"], projection["product"])]
    words = sorted({w for w in re.findall(r"\w+", fold(projection["objective"])) if len(w) >= 4})
    return [
        {"id": "audience", "label": "Dành cho ai", "terms": [projection["audience"]], "at_least": 1},
        {"id": "product", "label": "Đề xuất gì", "terms": [projection["product"]], "at_least": 1},
        {"id": "objective", "label": "Để đạt điều gì", "terms": words, "at_least": min(2, max(len(words), 1))},
        {"id": "next_step", "label": "Người mua làm bước tiếp theo", "terms": step, "at_least": 1},
        {"id": "conditions", "label": "Điều kiện áp dụng", "terms": [q for f in projection["facts"] for q in f.get("qualifiers", [])], "at_least": 1},
    ]


def remark(need, facts, lines):
    """The first approved sentence that addresses the need, quoted as written, with the qualifiers of the approved facts it repeats."""
    for line in lines:
        folded = fold(line)
        if need["id"] == "objective":
            matched = [w for w in need["terms"] if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", folded)]
        else:
            matched = [t for t in need["terms"] if term(t) and term(t) in folded]
        if len(matched) < need["at_least"]:
            continue
        if need["id"] == "conditions":
            qualifiers = matched
        else:
            qualifiers = list(dict.fromkeys(q for f in facts if term(f["wording"]) and term(f["wording"]) in folded for q in f.get("qualifiers", [])))
        return {"quote": line, "matched": matched, "qualifiers": qualifiers}
    return {"quote": None, "matched": [], "qualifiers": []}


def compare_positionings(projection, left, right):
    """Deterministic: the same approved brief and the same two approved drafts always give the same comparison."""
    facts, needs = projection["facts"], []
    for need in needs_of(projection):
        first, second = remark(need, facts, left), remark(need, facts, right)
        verdict = "both" if first["quote"] and second["quote"] else "left" if first["quote"] else "right" if second["quote"] else "neither"
        needs.append({**need, "left": first, "right": second, "verdict": verdict})
    score = {"left": sum(n["verdict"] in ("left", "both") for n in needs), "right": sum(n["verdict"] in ("right", "both") for n in needs)}
    return {"method": "positioning-comparison/1", "rule": RULE, "needs": needs, "score": score,
            "chosen": "left" if score["left"] > score["right"] else "right" if score["right"] > score["left"] else "tie"}


def drafts(store, campaign_id):
    """Every positioning draft of the campaign with its approval, oldest first."""
    records = store.query(KnowledgeCommand).where(
        KnowledgeCommand.operation.in_((DRAFT, APPROVE)), KnowledgeCommand.result["campaign_id"].as_string() == campaign_id
    )
    rows, approvals = {}, {}
    for command in store.db.scalars(records):
        value = command.result
        if command.operation == DRAFT:
            rows[value["id"]] = (command.effective_at, value)
        else:
            approvals[value["id"]] = {"actor": command.actor, "receipt": command.id, "at": command.effective_at.isoformat()}
    return [
        {**value, "status": "approved" if i in approvals else "proposed", "approval": approvals.get(i)}
        for i, (_, value) in sorted(rows.items(), key=lambda item: item[1][0])
    ]


def approved_source(store, campaign_id, draft):
    """The draft must still stand on the approved manifest it was written against; a withdrawn or changed source stops here."""
    snap, _, projection = selection(store, campaign_id, draft["manifest"]["id"], stage="queue")
    if snap.digest != draft["manifest"]["digest"]:
        conflict("Nguồn của bản nháp đã đổi. Viết bản nháp mới theo manifest đã duyệt hiện tại.")
    return snap, projection


@router.get("/positionings")
def positionings(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = campaign_store(db, user, tenant_id, campaign_id, write=False)
    return drafts(s, campaign_id)


@router.post("/positionings", status_code=201)
def propose_positioning(tenant_id: str, campaign_id: str, body: Draft, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = campaign_store(db, user, tenant_id, campaign_id, write=True)
    # The manifest a draft is written against is in admin scope, as campaign plans are; so are the drafts.
    if not s.approver:
        missing()

    def make(_):
        snap, _, _ = selection(s, campaign_id, body.manifest_id, stage="queue")
        draft = {
            "id": new_id(),
            "campaign_id": campaign_id,
            "status": "proposed",
            "manifest": {"id": snap.id, "digest": snap.digest, "brief_id": snap.brief_id},
            "text": body.text,
            "sentences": sentences(body.text),
            "author": s.actor,
            "method": "positioning-draft/1",
        }
        draft["digest"] = digest(canonical(draft))
        return draft, "internal", None

    return s.command(DRAFT, body, make, target=campaign_id)


@router.post("/positionings/{draft_id}/approve")
def approve_positioning(
    tenant_id: str, campaign_id: str, draft_id: str, body: Approval, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    s = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not s.approver:
        missing()

    def accept(_):
        draft = next((d for d in drafts(s, campaign_id) if d["id"] == draft_id), None)
        if draft is None:
            missing()  # a draft of another campaign or tenant answers as an unknown one: nothing tells whether it exists
        if draft["digest"] != body.expected_digest:
            conflict("Duyệt đúng bản nháp hiện tại và digest của nó.")
        if draft["status"] == "approved":
            conflict("Bản nháp đã được duyệt rồi.")
        if draft["author"] == s.actor:
            conflict("Không tự duyệt bản nháp của mình. Người duyệt phải khác người viết.")
        approved_source(s, campaign_id, draft)
        return {"id": draft_id, "campaign_id": campaign_id, "digest": draft["digest"], "status": "approved", "author": draft["author"]}, "internal", None

    return s.command(APPROVE, body, accept, target=[campaign_id, draft_id])


@router.post("/battlecards", status_code=201)
def issue_battlecard(tenant_id: str, campaign_id: str, body: Issue, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not s.approver:
        missing()

    def make(_):
        rows = {d["id"]: d for d in drafts(s, campaign_id)}
        pair = []
        for side in ("left", "right"):
            draft = rows.get(getattr(body, side))
            if draft is None:
                missing()  # a draft of another campaign or tenant answers as an unknown one: nothing tells whether it exists
            if draft["digest"] != getattr(body, side + "_digest"):
                conflict("Chọn đúng hai bản nháp và digest của chúng.")
            if draft["status"] != "approved":
                conflict("Hai bản định vị phải được duyệt trước khi so.")
            pair.append(draft)
        left, right = pair
        if left["manifest"] != right["manifest"]:
            conflict("Hai bản định vị phải của cùng một manifest đã duyệt.")
        snap, projection = approved_source(s, campaign_id, left)
        comparison = compare_positionings(projection, left["sentences"], right["sentences"])
        sides = {name: {"draft_id": d["id"], "digest": d["digest"], "text": d["text"], "approved_by": d["approval"]["actor"],
                        "approved_at": d["approval"]["at"]} for name, d in (("left", left), ("right", right))}
        chosen = comparison["chosen"]
        # A tie shows the lines of both drafts side by side; otherwise the lines of the chosen one.
        side = "left" if chosen == "tie" else chosen
        lines = comparison["needs"] if chosen == "tie" else [n for n in comparison["needs"] if n[side]["quote"]]
        qualifiers = list(dict.fromkeys(q for f in projection["facts"] for q in f.get("qualifiers", [])))
        card = {
            "id": new_id(),
            "campaign_id": campaign_id,
            "kind": "sales_battlecard",
            "version": "sales-battlecard/1",
            "recipient_role": "Sales",
            "locale": projection["locale"],
            "product": projection["product"],
            "audience": projection["audience"],
            "objective": projection["objective"],
            "buyer_action": projection["task_intent"]["buyer_action"],
            "positioning": chosen,
            "chosen_text": None if chosen == "tie" else sides[chosen]["text"],
            "sales_lines": [{"need": n["id"], "label": n["label"], **{k: n[side][k] for k in ("quote", "matched", "qualifiers")}, "terms": n["terms"]} for n in lines],
            "lines_from": side,
            "open_needs": [{"id": n["id"], "label": n["label"]} for n in comparison["needs"] if n["verdict"] == "neither"],
            "approved_facts": [{"category": f.get("category"), "wording": f["wording"], "qualifiers": f.get("qualifiers", [])} for f in projection["facts"]],
            "conditions": qualifiers,
            "comparison": comparison,
            "sides": sides,
            "manifest": left["manifest"],
            "author": s.actor,
            "method": "positioning-comparison/1",
        }
        card["digest"] = digest(canonical(card))
        return card, "internal", None

    return s.command(CARD, body, make, target=campaign_id)


@router.get("/battlecards")
def battlecards(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = campaign_store(db, user, tenant_id, campaign_id, write=False)
    records = s.query(KnowledgeCommand).filter_by(operation=CARD).where(KnowledgeCommand.result["campaign_id"].as_string() == campaign_id)
    cards = [command.result for command in sorted(s.db.scalars(records), key=lambda command: command.effective_at)]
    from .rival_prices import with_prices  # that module reads the battlecards of this one

    return with_prices(s, campaign_id, cards)

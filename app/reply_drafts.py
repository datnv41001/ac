"""Answers to comments of the community desk (WF-10): a person writes the text, another person approves exactly that text.

Nothing is posted and no model writes. A complaint is answered only by the owner who accepted it. A figure stands only when an
approved public claim named by the draft states it, and the conditions of that claim stay in the text. Whether an approved answer may
still be used is worked out at every read, so a withdrawn source, a closed page or a new complaint owner ends it at once."""
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field

from . import community_desk
from .business_knowledge import reader, writer
from .knowledge_authority import eligible
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record, KnowledgeRevision
from .knowledge_store import canonical, conflict, digest, missing, stamp

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/community/replies", tags=["Community replies"])
WRITE, DECIDE = OPS = ("community_reply", "community_reply_decision")
LIMITS = ["Nothing is sent: a person posts the approved text on the page.",
          "Figures are compared as written with the word after them; a figure in words is left to the approver."]
FIGURE = re.compile(r"\d+(?:[.,]\d+)*\s*(?:%|[^\W\d_]+)?")


class Draft(Input):
    key: Key
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    text: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]+$")]
    claims: Annotated[list[Ref], Field(max_length=5)] = []


class Decision(Input):
    key: Key
    decision: Literal["approve", "return"]
    revision: Annotated[int, Field(strict=True, ge=1)]
    digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    note: Annotated[str, Field(min_length=1, max_length=400)]


def _plain(text):
    return " ".join(text.casefold().split())


def _figures(text):
    """Every figure with the word or sign after it, so «30%» is not covered by «30 cm»."""
    return {re.sub(r"(?<=\d)\s*(?=[^\d.,\s])", " ", _plain(found)): found.strip() for found in FIGURE.findall(text)}


def _rows(s):
    rows = {op: [] for op in OPS}
    for row in s.db.scalars(s.query(Record).where(Record.operation.in_(OPS))):
        rows[row.operation].append(row.result)
    drafts = {}
    for draft in sorted(rows[WRITE], key=lambda d: d["revision"]):
        drafts[draft["comment_id"]] = draft
    return drafts, {(d["comment_id"], d["revision"]): d for d in rows[DECIDE]}


def _place(desk, comment_id, author):
    """What the community desk says against an answer of this author to this comment."""
    permits, comments, steps = desk
    comment, step = comments[comment_id], steps.get(comment_id)
    if not any(p["state"] == "in_force" and (p["channel"], p["page"]) == (comment["channel"], comment["page"]) for p in permits.values()):
        yield "page_closed", "The permission to read this page is no longer in force"
    if comment["label"] == "spam":
        yield "spam", "A comment classified as spam gets no answer"
    if (step or comment["label"] == "complaint") and not (step and step["state"] == "accepted" and step["owner_id"] == author):
        yield "complaint_owner", "A complaint is answered only by the owner who accepted it"


def _problems(s, desk, draft, at):
    found = [{"issue": issue, "text": text} for issue, text in _place(desk, draft["comment_id"], draft["author"])]
    wording, text, hidden = [], _plain(draft["text"]), []
    for ref in draft["claims"]:
        row = s.get(KnowledgeRevision, ref["id"])
        try:
            eligible(s, row, at, {})
        except HTTPException as refused:
            if refused.status_code == 404 and not s.approver:  # a restricted source or mandate behind the claim
                hidden.append(ref["id"])
            else:
                found.append({"issue": "claim_not_in_force", "text": ref["id"]})
        stated = row.data["assertion"]
        wording += [stated["wording"], *stated["qualifiers"]]
        found += [{"issue": "condition_missing", "text": q} for q in stated["qualifiers"] if _plain(q).rstrip(".") not in text]
    known = set(_figures("\n".join(wording)))
    own = community_desk.CONTACT.sub(" ", draft["text"])
    found += [{"issue": "figure_without_claim", "text": shown} for figure, shown in _figures(own).items() if figure not in known]
    if own != draft["text"]:
        found.append({"issue": "contact_details", "text": "A public answer holds no telephone number or mail address"})
    return found, hidden


def _view(s, desk, draft, decision, at):
    problems, hidden = _problems(s, desk, draft, at)
    # A reader who cannot see what a claim rests on is told to ask, never that the answer is good.
    state = {None: "draft", "return": "returned", "approve": "out_of_use" if problems else "ask_approver" if hidden else "approved"}[decision and decision["decision"]]
    approved = decision if decision and decision["decision"] == "approve" else {}
    return {**draft, "state": state, "problems": problems, "claims_not_checked": hidden, "decision": decision, "approved_by": approved.get("decided_by"), "sent": False}


@router.get("")
def replies(s=Depends(reader)):
    desk, (drafts, decisions), at = community_desk._desk(s), _rows(s), s.now()
    return {"synthetic": True, "limits": LIMITS, "replies": [
        _view(s, desk, d, decisions.get((d["comment_id"], d["revision"])), at) for d in sorted(drafts.values(), key=lambda d: (d["written_at"], d["comment_id"]))]}


@router.post("/{comment_id}", status_code=201)
def write(comment_id: str, body: Draft, s=Depends(writer)):
    def make(at):
        desk, (drafts, _) = community_desk._desk(s), _rows(s)
        if comment_id not in desk[1]:
            missing()
        for _, reason in _place(desk, comment_id, s.actor):
            conflict(reason)
        if body.expected_revision != drafts.get(comment_id, {"revision": 0})["revision"]:
            conflict("The answer changed; reload it")
        claims = [s.get(KnowledgeRevision, ref) for ref in dict.fromkeys(body.claims)]
        if any(row.kind != "claim" for row in claims):
            missing()
        if any(row.visibility != "public" for row in claims):
            conflict("A public answer rests on public claims only")
        draft = {"comment_id": comment_id, "revision": body.expected_revision + 1, "text": body.text,
                 "claims": [{"id": row.id, "digest": row.digest} for row in claims], "author": s.actor, "written_at": stamp(at)}
        draft["digest"] = digest(canonical(draft))
        return _view(s, desk, draft, None, at), "internal", None
    return s.command(WRITE, body, make, target=comment_id)


@router.post("/{comment_id}/decisions")
def decide(comment_id: str, body: Decision, s=Depends(writer)):
    if not s.approver:
        missing()

    def make(at):
        desk, (drafts, decisions) = community_desk._desk(s), _rows(s)
        draft = drafts.get(comment_id)
        if not draft:
            missing()
        if (body.revision, body.digest) != (draft["revision"], draft["digest"]):
            conflict("Decide on the current revision and digest of the answer")
        if (comment_id, draft["revision"]) in decisions:
            conflict("This revision is already decided")
        if draft["author"] == s.actor:
            conflict("The approver is another person than the author")
        if body.decision == "approve" and (problems := _problems(s, desk, draft, at)[0]):
            conflict("The answer has open problems: " + ", ".join(p["issue"] for p in problems))
        return {"comment_id": comment_id, "revision": draft["revision"], "digest": draft["digest"], "decision": body.decision, "note": body.note,
                "decided_by": s.actor, "decided_at": stamp(at)}, "internal", None
    return s.command(DECIDE, body, make, target=comment_id)

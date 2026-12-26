"""Change requests pinned to a passage of a shared version (WF-21). A reader marks a passage and says what is wrong, the editor answers every
point before the draft can go back to QA, and the next version carries the answers.

A customer may write and read review_entries only, so a point is a `comment` entry of the version it was made on. The version never changes,
so its id and a range name the passage exactly; the entry stays readable as text, and its request key holds the range and the reason. The
editor's answers are journal rows for staff; sharing copies the ones in force into the new version."""
from datetime import timedelta
from hashlib import sha256
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session, aliased

from .database import get_db
from .delivery import Input, append, capabilities, find_review, lock_document, not_found, status, working_copy
from .delivery_models import ClientReview, ReviewEntry
from .knowledge_contracts import Key
from .knowledge_models import KnowledgeCommand
from .knowledge_store import Store, stamp
from .models import Brand, Campaign, Deliverable, Membership, User, new_id, utcnow
from .passages import place
from .review_changes import DECIDED
from .revision_qa import content_digest
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}", tags=["Client delivery"])
ANSWER = "change_answer"
PAGE, PER_VERSION = 50, 50
REASONS = {"wrong_fact": "Sai thông tin hoặc số liệu", "unclear": "Khó hiểu, cần viết rõ hơn", "tone": "Giọng văn chưa hợp thương hiệu",
           "missing": "Thiếu thông tin", "remove": "Bỏ đoạn này", "other": "Ý khác"}
OUTCOMES = {"done": "Đã sửa", "not_done": "Không sửa"}
PIN = re.compile(r"pin:(title|preview):(\d{1,5}):(\d{1,5}):(" + "|".join(REASONS) + r"):[0-9a-f]{24}")
SENT = re.compile(r"ans:([0-9A-Za-z-]{1,36}):(done|not_done)")
Words = Annotated[str, Field(max_length=1000)]


class Mark(Input):
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    request_key: str = Field(min_length=8, max_length=80)
    field: Literal["title", "preview"]
    start: int = Field(ge=0, le=30000, strict=True)  # characters (code points) of the stored text
    end: int = Field(ge=1, le=30000, strict=True)
    quote: str = Field(min_length=1, max_length=2000)
    reason: Literal["wrong_fact", "unclear", "tone", "missing", "remove", "other"]
    note: Words = ""


class Answer(Input):
    key: Key
    outcome: Literal["done", "not_done"]
    note: Words = ""
    expected_qa_revision: int = Field(ge=1, strict=True)
    expected_content_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


def written(headline, quote, words):
    """The first line is made here, the person's own words follow it unchanged."""
    short = " ".join(quote.split())
    return f"{headline} «{short if len(short) <= 160 else short[:159] + '…'}»" + ("\n" + words if words else "")


def own_words(note):
    return note.partition("\n")[2]


def versions(run, tenant_id, documents):
    """{document id: its shared versions, oldest first}, each with its points, its sent answers and its decision. `run` executes a statement."""
    r, e = ClientReview, ReviewEntry
    found, by_review = {}, {}
    for row in run(select(r.id, r.deliverable_id, r.version, r.digest, r.title, r.preview, r.requested_by, r.expires_at)
                   .where(r.tenant_id == tenant_id, r.deliverable_id.in_(documents)).order_by(r.version)):
        by_review[row.id] = {"row": row, "points": [], "answers": {}, "closed": None}
        found.setdefault(row.deliverable_id, []).append(by_review[row.id])
    for entry in run(select(e.id, e.review_id, e.actor_id, e.kind, e.note, e.request_key, e.created_at).join(r, r.id == e.review_id)
                     .where(r.tenant_id == tenant_id, r.deliverable_id.in_(documents)).order_by(e.created_at, e.id)):
        version = by_review[entry.review_id]
        row = version["row"]
        if entry.kind != "comment":
            version["closed"] = entry.kind
        elif pin := PIN.fullmatch(entry.request_key):
            field, start, end, reason = pin[1], int(pin[2]), int(pin[3]), pin[4]
            text = getattr(row, field)
            if start < end <= len(text):  # anybody may choose the key of a plain comment
                version["points"].append({
                    "id": entry.id, "review_id": row.id, "version": row.version, "digest": row.digest, "field": field, "start": start, "end": end,
                    "quote": text[start:end], "line": text.count("\n", 0, start) + 1, "reason": reason, "reason_text": REASONS[reason],
                    "note": own_words(entry.note), "by": entry.actor_id, "at": stamp(entry.created_at)})
        elif (sent := SENT.fullmatch(entry.request_key)) and entry.actor_id == row.requested_by:
            # Written while the version was shared, so the first one is the agency's answer.
            version["answers"].setdefault(sent[1], {"outcome": sent[2], "note": own_words(entry.note), "at": stamp(entry.created_at)})
    return found


def waiting(history, before=None):
    """The points a version number `before` (None = the draft) has to answer: every earlier one, until somebody decided on a version that
    carried its answer, or approved a later version without one."""
    past = [v for v in history if before is None or v["row"].version < before]
    return [(v, p) for v in past for p in v["points"] if not any(
        d["row"].version > p["version"] and (d["closed"] == "approved" or d["closed"] in DECIDED and p["id"] in d["answers"]) for d in past)]


def placed(items, title, preview):
    now = {"title": title, "preview": preview}
    return [{**p, "place": place(getattr(v["row"], p["field"]), p["start"], p["end"], now[p["field"]])} for v, p in items]


def basis(point):
    """What an answer was given about. A passage that still reads the same is itself; any other result is the text that took its place."""
    where = point["place"]
    text = [point["quote"]] if where["state"] in ("here", "moved") else where["after"]
    return sha256("\n".join([where["state"], *text]).encode()).hexdigest()


def answered(run, tenant_id, documents, history):
    """{document id: its waiting points with their place in the draft and the answer in force}. An answer falls when its passage changes again."""
    found = {did: placed(waiting(history.get(did, [])), *text) for did, text in documents.items()}
    if not any(found.values()):
        return found
    c, last = KnowledgeCommand, {}
    rows = run(select(c.result).where(c.tenant_id == tenant_id, c.operation == ANSWER, c.result["deliverable_id"].as_string().in_(list(found)))).scalars()
    for row in sorted(rows, key=lambda row: row["sequence"]):
        last[row["point_id"]] = row
    for point in (p for points in found.values() for p in points):
        answer = last.get(point["id"])
        holds = answer and answer["basis"] == basis(point)
        point["answer"], point["fallen"] = (answer, None) if holds else (None, answer)
    return found


def text_of(doc):
    return doc.title, str((doc.content or {}).get("client_preview") or "")


def points_of(db, doc):
    history = versions(db.execute, doc.tenant_id, [doc.id])
    return answered(db.execute, doc.tenant_id, {doc.id: text_of(doc)}, history)[doc.id]


def open_points(db, doc):
    return [point for point in points_of(db, doc) if point["answer"] is None]


def require_answers(db, doc):
    """Called when a draft goes to QA, the only way back to the customer."""
    if left := len(open_points(db, doc)):
        raise HTTPException(409, f"Answer every marked change request first: {left} still open")


@event.listens_for(ClientReview, "after_insert")
def carry_answers(_mapper, connection, review):
    """Every way of sharing a version writes the answers in force into it, in the same transaction."""
    history = versions(connection.execute, review.tenant_id, [review.deliverable_id]).get(review.deliverable_id, [])
    earlier = [v for v in history if v["row"].version < review.version]
    if not waiting(earlier):
        return
    points = answered(connection.execute, review.tenant_id, {review.deliverable_id: (review.title, review.preview)}, {review.deliverable_id: earlier})
    at = utcnow()
    for n, point in enumerate(p for p in points[review.deliverable_id] if p["answer"]):
        answer = point["answer"]
        connection.execute(ReviewEntry.__table__.insert().values(
            id=new_id(), tenant_id=review.tenant_id, review_id=review.id, digest=review.digest, actor_id=review.requested_by, kind="comment",
            note=written(OUTCOMES[answer["outcome"]], point["quote"], answer["note"]), request_key=f"ans:{point['id']}:{answer['outcome']}",
            created_at=at + timedelta(microseconds=n)))


def report(db, member, review):
    history = versions(db.execute, review.tenant_id, [review.deliverable_id])[review.deliverable_id]
    this = next(v for v in history if v["row"].id == review.id)
    earlier = placed(waiting(history, review.version), review.title, review.preview)
    is_open = status(review, []) == "pending" and this["closed"] is None
    return {"review_id": review.id, "version": review.version, "digest": review.digest, "reasons": REASONS, "points": this["points"],
            "can_mark": is_open and capabilities(db, member)[0], "earlier": [{**p, "answer": this["answers"].get(p["id"])} for p in earlier]}


@router.get("/reviews/{rid}/points")
def read_points(tenant_id: str, rid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member = require_tenant(db, user, tenant_id)
    return report(db, member, find_review(db, member, rid))


@router.post("/reviews/{rid}/points")
def mark(tenant_id: str, rid: str, body: Mark, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member = require_tenant(db, user, tenant_id)
    review, actor = find_review(db, member, rid), user.id
    lock_document(db, review.deliverable_id)
    db.expire_all()  # rights and entries are read again behind the lock, as for a decision
    member = db.get(Membership, (tenant_id, actor))
    if member is None or not capabilities(db, member)[0]:
        raise not_found()
    review = find_review(db, member, rid)
    if body.digest != review.digest:
        raise HTTPException(409, "Content digest does not match this version")
    if not body.quote.strip() or getattr(review, body.field)[body.start:body.end] != body.quote:
        raise HTTPException(422, "The marked passage is not in this version")
    words = body.note.strip()
    if body.reason == "other" and len(words) < 5:
        raise HTTPException(422, "Say in your own words what should change (at least 5 characters)")
    token = sha256(body.request_key.encode()).hexdigest()[:24]
    key = f"pin:{body.field}:{body.start}:{body.end}:{body.reason}:{token}"
    note = written(REASONS[body.reason] + ":", body.quote, words)
    mine = db.scalar(select(ReviewEntry).where(ReviewEntry.review_id == rid, ReviewEntry.actor_id == actor, ReviewEntry.request_key.like("pin:%:" + token)))
    if mine:
        if (mine.request_key, mine.note) != (key, note):
            raise HTTPException(409, "Request key already used for another point")
        return report(db, member, review)
    before = report(db, member, review)
    if not before["can_mark"]:
        raise HTTPException(409, "Review is closed or expired")
    if len(before["points"]) >= PER_VERSION:
        raise HTTPException(409, f"A version takes at most {PER_VERSION} marked points")
    append(db, review, actor, "comment", note, key)
    db.commit()
    return report(db, member, review)


@router.get("/change-points")
def work_list(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Documents with points that no decided version has answered: first the ones being edited, which cannot go to QA without the answers, then
    the last shared. `more` says that the list was cut."""
    if require_tenant(db, user, tenant_id).role == "client_viewer":
        raise not_found()
    r, e, d, later, decision = ClientReview, ReviewEntry, Deliverable, aliased(ClientReview), aliased(ReviewEntry)
    finished = (select(later.id).join(decision, decision.review_id == later.id)
                .where(later.deliverable_id == r.deliverable_id, later.version > r.version, decision.kind == "approved").exists())
    ids = db.scalars(select(d.id).join(r, r.deliverable_id == d.id).join(e, e.review_id == r.id)
                     .where(r.tenant_id == tenant_id, e.kind == "comment", e.request_key.like("pin:%"), ~finished)
                     .group_by(d.id, d.status).order_by(d.status == "shared", func.max(r.created_at).desc(), d.id).limit(PAGE + 1)).all()
    documents = {doc.id: doc for doc in db.scalars(select(d).where(d.tenant_id == tenant_id, d.id.in_(ids[:PAGE])))}
    history = versions(db.execute, tenant_id, list(documents))
    points = answered(db.execute, tenant_id, {did: text_of(doc) for did, doc in documents.items()}, history)
    items = []
    for did in (did for did in ids[:PAGE] if points.get(did)):
        doc, last = documents[did], history[did][-1]
        approved = doc.status == "shared" and last["closed"] == "approved"
        if doc.status == "shared" and all(p["id"] in last["answers"] or approved and p["answer"] for p in points[did]):
            continue  # answered and sent, or answered after the approval: nothing to do until the draft is edited
        items.append({"id": did, "title": doc.title, "status": doc.status, "qa_revision": doc.qa_revision, "content_digest": content_digest(*text_of(doc)),
                      "with_customer": doc.status == "shared" and last["closed"] is None, "approved": approved, "points": points[did],
                      "open": sum(p["answer"] is None for p in points[did])})
    return {"items": items, "more": len(ids) > PAGE}


@router.post("/deliverables/{did}/change-points/{point_id}/answers")
def answer_point(tenant_id: str, did: str, point_id: str, body: Answer, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "editor")
    doc = working_copy(db, tenant_id, did)
    brand = db.scalar(select(Brand).join(Campaign, Campaign.brand_id == Brand.id).where(Campaign.id == doc.campaign_id, Brand.tenant_id == tenant_id))
    store = Store(db, user, tenant_id, brand.client_id, brand.id, write=True)

    def make(at):
        point = next((p for p in points_of(db, doc) if p["id"] == point_id), None)
        if point is None:
            raise not_found()
        if (body.expected_qa_revision, body.expected_content_digest) != (doc.qa_revision, content_digest(*text_of(doc))):
            raise HTTPException(412, "The draft changed. Reload it before answering.")
        if doc.status in ("submitted", "approved"):
            raise HTTPException(409, "QA is reading these answers. Edit the draft to change them.")
        words = body.note.strip()
        if len(words) < 5 and (body.outcome == "not_done" or point["place"]["state"] == "here"):
            raise HTTPException(422, "Say why it is not done, or what was done while the passage still reads the same (at least 5 characters)")
        c = KnowledgeCommand
        past = db.scalar(select(func.count()).select_from(c).where(c.tenant_id == tenant_id, c.operation == ANSWER,
                                                                  c.result["point_id"].as_string() == point_id))
        return {"deliverable_id": did, "point_id": point_id, "sequence": past + 1, "outcome": body.outcome, "note": words, "by": store.actor,
                "at": stamp(at), "qa_revision": doc.qa_revision, "content_digest": body.expected_content_digest, "basis": basis(point)}, "internal", None
    return store.command(ANSWER, body, make, target=[did, point_id])

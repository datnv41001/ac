"""The post board of one brand (C1): one card per post, from an idea to the hour it is meant to go out.

Nothing is posted from here. A card is the sum of its records in the journal: every record carries the fields it sets, the state after it
and the next revision, so the newest value of each field is the card (`cards`). A post is approved only by a record of somebody else than
the person who wrote the text, on the digest of exactly this channel and text; another text or channel takes the card back to writing.

`approved` is therefore no state a person can move a card to. «Posted» is not here either: it follows from the log of posts that really
went out (C2), which reads `cards` and lays its own fact over them."""
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import Field, model_validator

from . import input_rules
from .business_knowledge import reader, writer
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, parse_time, stamp
from .models import new_id
from .period_report import ZONE
from .staff_directory import can_take_work

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/post-board", tags=["Post board"])
CARD, STEP, REVIEW = OPS = ("post_card", "post_card_step", "post_card_review")
Channel = Literal["facebook", "instagram", "tiktok", "youtube", "zalo", "linkedin", "website"]
Line = Annotated[str, Field(min_length=1, max_length=160, pattern=r"^[^\x00-\x1f\x7f]+$")]
Words = Annotated[str, Field(max_length=10000, pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]*$")]
Note = Annotated[str, Field(max_length=400, pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]*$")]
Moment = Annotated[input_rules.Moment, Field(ge=datetime(2000, 1, 1, tzinfo=timezone.utc), lt=datetime(2100, 1, 1, tzinfo=timezone.utc))]
Revision = Annotated[int, Field(strict=True, ge=1)]


class NewCard(Input):
    key: Key
    title: Line
    channel: Channel
    text: Words = ""
    person_id: Ref | None = None
    due: input_rules.Day | None = None
    publish_at: Moment | None = None


class Edit(NewCard):
    expected_revision: Revision


class Step(Input):
    """One move on the board: to another state, or to another time."""
    key: Key
    expected_revision: Revision
    to: Literal["idea", "writing", "waiting", "scheduled", "dropped"] | None = None
    publish_at: Moment | None = None

    @model_validator(mode="after")
    def one_move(self):
        if (self.to is None) == (self.publish_at is None):
            raise ValueError("Name either a state or a time")
        return self


class Review(Input):
    key: Key
    expected_revision: Revision
    digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    decision: Literal["approve", "return"]
    note: Note = ""

    @model_validator(mode="after")
    def reason(self):
        if self.decision == "return" and not self.note:
            raise ValueError("Say what has to change")
        return self


def cards(s, card_id=None):
    """The cards of the brand by id, or only one of them, as they stand now."""
    query, found = s.query(Record).where(Record.operation.in_(OPS)), {}
    if card_id:
        query = query.where(Record.result["card_id"].as_string() == card_id)
    for row in sorted((r.result for r in s.db.scalars(query)), key=lambda r: r["revision"]):
        found[row["card_id"]] = {**found.get(row["card_id"], {"review": None}), **row}
    return found


def _current(s, card_id, body):
    card = cards(s, card_id).get(card_id) or missing()
    if card["revision"] != body.expected_revision:
        conflict("The post changed since you read it")
    return card


def _local(moment):
    """Kept with the offset of Vietnam, so the first ten characters are the day on the calendar wherever it is read."""
    return moment.astimezone(ZONE).isoformat() if moment else None


def _goes_out(s, card, at):
    """What a scheduled post needs to be given its hour: a time ahead, and nothing that holds it (C5)."""
    from .post_check import stop_held  # it reads the cards of this module

    if card["state"] == "scheduled":
        if parse_time(card["publish_at"]) <= at:
            conflict("A scheduled post goes out in the future")
        stop_held(s, card, at)


def _written(s, body, card, at):
    """The record of a new or an edited card."""
    if body.person_id and not can_take_work(s.db, s.scope["tenant_id"], body.person_id):
        missing()
    made = {"title": body.title, "channel": body.channel, "text": body.text, "person_id": body.person_id,
            "due": body.due.isoformat() if body.due else None, "publish_at": _local(body.publish_at),
            "digest": digest(canonical({"channel": body.channel, "text": body.text})),
            "text_by": card["text_by"] if body.text == card["text"] else s.actor}
    state = card["state"]
    if made["digest"] != card["digest"]:
        state = "writing" if body.text or state != "idea" else "idea"
    elif state == "scheduled" and not made["publish_at"]:
        state = "approved"  # the text is still the approved one, it only has no time any more
    elif made["publish_at"] != card["publish_at"]:
        _goes_out(s, {**card, **made, "state": state}, at)
    return {"card_id": card["card_id"], "revision": card["revision"] + 1, "state": state, **made, "by": s.actor, "at": stamp(at)}


def new_card(s, body, at):
    """The first record of a card; a task of a meeting becomes one too (C9)."""
    blank = {"card_id": new_id(), "revision": 0, "state": "idea", "text": "", "text_by": None, "digest": None, "publish_at": None}
    return _written(s, body, blank, at)


@router.get("")
def board(s=Depends(reader)):
    """Every card without its text, which is read when a card is opened."""
    from .manual_post import standing  # both read the cards of this module
    from .posted_log import joined

    out, now = joined(s), aware(s.now())
    return {"today": now.astimezone(ZONE).date().isoformat(),
            "cards": [{**{k: v for k, v in card.items() if k != "text"}, "has_text": bool(card["text"]), "standing": standing(card, entry, now),
                       "posted_at": entry and entry["posted_at"]} for card in cards(s).values() for entry in [out.get(card["card_id"])]]}


@router.get("/{card_id}")
def read_card(card_id: str, s=Depends(reader)):
    return cards(s, card_id).get(card_id) or missing()


@router.post("", status_code=201)
def add_card(body: NewCard, s=Depends(writer)):
    return s.command(CARD, body, lambda at: (new_card(s, body, at), "internal", None))


@router.post("/{card_id}")
def edit_card(card_id: str, body: Edit, s=Depends(writer)):
    def make(at):
        card = _current(s, card_id, body)
        if card["state"] == "dropped":
            conflict("A dropped post is taken up again before it is edited")
        return _written(s, body, card, at), "internal", None
    return s.command(CARD, body, make, target=card_id)


@router.post("/{card_id}/steps")
def move_card(card_id: str, body: Step, s=Depends(writer)):
    def make(at):
        card = _current(s, card_id, body)
        state, publish_at = body.to or card["state"], _local(body.publish_at) or card["publish_at"]
        if body.to == card["state"]:
            conflict("The post is already there")
        if body.publish_at and state == "dropped":
            conflict("A dropped post is taken up again before it is edited")
        if body.to == "waiting" and not card["text"]:
            conflict("A post without a text cannot be approved")
        if body.to == "scheduled" and card["state"] != "approved":
            conflict("Only an approved post is scheduled")
        if state == "scheduled" and not publish_at:
            conflict("A scheduled post needs a time")
        _goes_out(s, {**card, "state": state, "publish_at": publish_at}, at)
        return {"card_id": card_id, "revision": card["revision"] + 1, "state": state, "publish_at": publish_at,
                "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(STEP, body, make, target=card_id)


@router.post("/{card_id}/reviews")
def review_card(card_id: str, body: Review, s=Depends(writer)):
    def make(at):
        card = _current(s, card_id, body)
        if card["state"] != "waiting":
            conflict("The post is not waiting for approval")
        if card["digest"] != body.digest:
            conflict("The post changed since you read it")
        if card["text_by"] == s.actor:
            conflict("The approver is another person than the writer")
        return {"card_id": card_id, "revision": card["revision"] + 1, "state": "approved" if body.decision == "approve" else "writing",
                "review": {"decision": body.decision, "digest": card["digest"], "note": body.note, "by": s.actor, "at": stamp(at)},
                "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(REVIEW, body, make, target=card_id)

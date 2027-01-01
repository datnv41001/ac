"""Brand memory: a decision, a correction or a preference learned in one session, offered to later work of the same brand.

An item is a chain of revisions in the knowledge journal. Only the newest revision counts, and only while a second person's approval, its
end date and its source all hold; this is derived on every read and nothing copies the text, so a correction, a withdrawal, the date or
a fallen source ends its use at once. The offer follows a fixed rule and names it. The text is data for people: it never enters a prompt."""
import re
import unicodedata
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .business_knowledge import reader, writer
from .campaign_planner import campaign_store
from .campaign_schedule import plan_day
from .community_desk import CONTACT, Moment, Revision
from .database import get_db
from .knowledge_authority import eligible, invalid, scoped_references
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_models import KnowledgeRevision
from .knowledge_store import canonical, conflict, digest, missing, parse_time, restrictive, stamp
from .models import Campaign, User, new_id
from .product_guide_admission import visible_brief
from .security import current_user
from .workforce_models import WorkforceBrief

router = APIRouter(tags=["Brand memory"])
BRAND = "/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/memory"
ITEM, DECISION = "memory_item", "memory_decision"
RULE = ("memory-offer/1: an approved item without topics is offered to all work of the brand; an item with topics only where one of them stands, "
        "as whole words, in the name, brief or objective of the campaign or in the opened brief. Most topics found first, then the newest approval.")
SHOWN, LISTED = 50, 200  # both answers say «more» when they leave something out


def _composed(value):
    return unicodedata.normalize("NFC", value)


def _words(value):
    """The words of a text between single spaces, so that «fair» is not found in «fairly»."""
    return f" {' '.join(re.findall(r'\w+', _composed(value).casefold()))} "


def _no_contact(*texts):
    """The journal is append-only: a phone number or an address written here could never be erased."""
    if any(CONTACT.search(text) for text in texts):
        invalid("Leave out phone numbers and email addresses; memory cannot be erased")


def _topic(value):
    if not _words(value).strip():
        raise ValueError("A topic needs a word")
    return value


def _calendar_day(value):
    return date.fromisoformat(value).isoformat()


Line = Annotated[str, Field(min_length=1, max_length=160, pattern=r"^[^\x00-\x1f\x7f]+$"), AfterValidator(_composed)]
Text = Annotated[str, Field(min_length=1, max_length=600, pattern=r"^[^\x00-\x1f\x7f]+$"), AfterValidator(_composed)]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class KnowledgeSource(Input):
    type: Literal["knowledge"]
    revision_id: Ref
    digest: Digest


class StatedSource(Input):
    """Somebody's word. The product cannot see it taken back, so a person then withdraws the item."""

    type: Literal["stated"]
    by: Line
    on: Annotated[str, Field(pattern=r"^\d{4}-\d\d-\d\d$"), AfterValidator(_calendar_day)]


class Item(Input):
    key: Key
    kind: Literal["decision", "correction", "preference"]
    text: Text
    why: Text
    source: Annotated[KnowledgeSource | StatedSource, Field(discriminator="type")]
    valid_until: Moment
    topics: Annotated[list[Annotated[Line, AfterValidator(_topic)]], Field(max_length=8)] = Field(default_factory=list)
    learned_in: Ref | None = None  # the campaign whose work taught it

    @field_validator("topics")
    @classmethod
    def distinct(cls, value):
        if len({_words(topic) for topic in value}) != len(value):
            raise ValueError("Name each topic once")
        return value


class Correction(Item):
    expected_revision: Annotated[Revision, Field(ge=1)]
    expected_digest: Digest


class Decision(Input):
    key: Key
    expected_revision: Annotated[Revision, Field(ge=1)]
    expected_digest: Digest
    decision: Literal["approve", "reject", "withdraw"]
    reason: Line


def _ground(store, source, at):
    """The pinned source must hold with everything it rests on. Returns the class of the most closed record behind it."""
    row, behind = store.get(KnowledgeRevision, source["revision_id"]), {}
    if row.digest != source["digest"]:
        conflict("The source differs from the one you read; reload it")
    eligible(store, row, at, behind)
    named = scoped_references(store, row.data).values() if row.kind == "source" else ()
    return restrictive("internal", *(r.visibility for r in (*behind.values(), *named)))


def _source_state(store, source, at):
    if source["type"] == "stated":
        return None
    try:
        _ground(store, source, at)
        return None
    except HTTPException:
        state = store.summary(store.get(KnowledgeRevision, source["revision_id"]), at)["state"]
        return "source_" + (state if state != "approved" else "basis_lost")


def items(store, at):
    """The newest revision of every item this reader may see, with its decisions and its state now."""
    newest, decisions = {}, {}
    for row in store.db.scalars(store.query(Record).where(Record.operation.in_((ITEM, DECISION)))):
        value = row.result
        if row.operation == DECISION:
            decisions.setdefault((value["item_id"], value["revision"]), {})[value["decision"]] = value
        elif value["item_id"] not in newest or value["revision"] > newest[value["item_id"]][0]["revision"]:
            newest[value["item_id"]] = value, row.visibility
    found, checked = {}, {}
    for item_id, (value, visibility) in newest.items():
        made = decisions.get((item_id, value["revision"]), {})
        approval = made.get("approve")
        state = "withdrawn" if "withdraw" in made else "rejected" if "reject" in made else "proposed" if not approval else None
        if state is None and at >= parse_time(value["valid_until"]):
            state = "expired"
        if state is None:
            source = canonical(value["source"])
            if source not in checked:
                checked[source] = _source_state(store, value["source"], at)
            state = checked[source] or "in_use"
        ended = made.get("withdraw") or made.get("reject")
        found[item_id] = {**value, "visibility": visibility, "state": state, "approved_by": approval and approval["by"], "approved_at": approval and approval["at"],
                          "ended": ended and {k: ended[k] for k in ("by", "at", "reason")}}
    return found


def offered(store, texts, at):
    """What is in use and fits this work, each with the rule that offered it."""
    work = [_words(text) for text in texts]
    chosen = []
    for item in items(store, at).values():
        if item["state"] != "in_use":
            continue
        hits = [topic for topic in item["topics"] if any(_words(topic) in words for words in work)]
        if hits or not item["topics"]:
            chosen.append({**item, "offered_because": {"rule": "topic_found" if hits else "whole_brand", "topics": hits}})
    chosen.sort(key=lambda i: (len(i["offered_because"]["topics"]), parse_time(i["approved_at"]), i["item_id"]), reverse=True)
    return {"rule": RULE, "items": chosen[:SHOWN], "more": len(chosen) > SHOWN}


def _expected(store, item_id, body, at):
    item = items(store, at).get(item_id)
    if item is None:
        missing()
    if (item["revision"], item["digest"]) != (body.expected_revision, body.expected_digest):
        conflict("The item changed; reload the memory")
    return item


def _record(store, body, item_id=None):
    said_by = [body.source.by] if body.source.type == "stated" else []

    def make(at):
        _no_contact(body.text, body.why, *said_by, *body.topics)
        before = _expected(store, item_id, body, at) if item_id else None
        if not at < body.valid_until <= at + timedelta(days=366):
            conflict("An item ends in the future, within one year; renew it with a new revision")
        value = body.model_dump(mode="json", exclude={"key", "expected_revision", "expected_digest"}) | {"valid_until": stamp(body.valid_until)}
        if body.source.type == "stated" and date.fromisoformat(body.source.on) > plan_day(at) + timedelta(days=1):  # tomorrow in UTC is today somewhere
            conflict("The source is dated in the future")
        visibility = _ground(store, value["source"], at) if body.source.type == "knowledge" else "internal"
        if body.learned_in and not store.db.scalar(select(Campaign.id).filter_by(tenant_id=store.scope["tenant_id"], brand_id=store.scope["brand_id"], id=body.learned_in)):
            missing()
        if before and before["visibility"] != visibility:
            conflict("The source has another visibility; withdraw this item and write a new one")
        value |= {"item_id": item_id or new_id(), "revision": before["revision"] + 1 if before else 1, "written_by": store.actor, "written_at": stamp(at)}
        return {**value, "digest": digest(canonical(value))}, visibility, None

    done = store.command(ITEM, body, make, target=item_id)
    # A replay repeats the receipt, not the text: that is read where its state stands beside it.
    return {k: done[k] for k in ("item_id", "revision", "digest", "written_by", "written_at")}


@router.get(BRAND)
def listing(store=Depends(reader)):
    def priority(item):
        # Keep actionable proposals reachable from the owner overview, even at the page limit.
        waiting = store.approver and item["state"] == "proposed" and item["written_by"] != store.actor
        return waiting, item["state"] in ("in_use", "proposed"), parse_time(item["written_at"]), item["item_id"]

    found = sorted(items(store, store.now()).values(), key=priority, reverse=True)
    return {"items": found[:LISTED], "more": len(found) > LISTED, "may_decide": store.approver}


@router.post(BRAND, status_code=201)
def write(body: Item, store=Depends(writer)):
    return _record(store, body)


@router.post(BRAND + "/{item_id}/corrections", status_code=201)
def correct(item_id: str, body: Correction, store=Depends(writer)):
    return _record(store, body, item_id)


@router.post(BRAND + "/{item_id}/decisions", status_code=201)
def decide(item_id: str, body: Decision, store=Depends(writer)):
    def make(at):
        _no_contact(body.reason)
        item = _expected(store, item_id, body, at)
        own = item["written_by"] == store.actor
        if not store.approver and not (own and body.decision == "withdraw"):
            missing()
        if item["state"] in ("withdrawn", "rejected") or body.decision != "withdraw" and item["state"] != "proposed":
            conflict("This revision already has a decision")
        if own and body.decision != "withdraw":
            conflict("A second person decides on what you wrote")
        if body.decision == "approve":
            if at >= parse_time(item["valid_until"]):
                conflict("The item is out of date; write a new revision")
            if item["source"]["type"] == "knowledge":
                _ground(store, item["source"], at)
        return {"item_id": item_id, "revision": item["revision"], "digest": item["digest"], "decision": body.decision, "reason": body.reason,
                "by": store.actor, "at": stamp(at)}, item["visibility"], None

    return store.command(DECISION, body, make, target=item_id)


def _values(node):
    if isinstance(node, str):
        yield node
    for child in node.values() if isinstance(node, dict) else node if isinstance(node, list) else ():
        yield from _values(child)


@router.get("/api/tenants/{tenant_id}/campaigns/{campaign_id}/memory", response_model=None)
def for_work(tenant_id: str, campaign_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)], brief_id: str | None = None):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    campaign = db.get(Campaign, campaign_id)
    texts = [campaign.name, campaign.brief, campaign.objective]
    if brief_id is not None:
        brief = db.scalar(select(WorkforceBrief).filter_by(**store.scope, campaign_id=campaign_id, id=brief_id))
        if not brief or not visible_brief(db, user, brief):
            missing()
        texts += [brief.title, *_values(brief.payload)]
    return offered(store, texts, store.now())

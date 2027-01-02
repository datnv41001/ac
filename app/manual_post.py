"""A post that a person puts out by hand (D5): its hour reminds them, they take exactly the approved text, and they paste the link.

It lives on the card of the post board (C1), where the person, the hour and the approval already are. The link becomes an ordinary entry of
the log (C2) with the digest of the approved text beside it, so there is one kind of receipt and the plan is compared in one place.

The link is what the person who posted says. Its address must belong to the channel; nobody opens it, so nothing here knows whether the post
is public or private. A scheduled post whose hour has passed without a link is «unconfirmed» and never «posted»."""
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field

from .business_knowledge import reader, writer
from .knowledge_contracts import Input, Key
from .knowledge_store import aware, conflict, missing, parse_time, stamp
from .post_board import Moment, cards
from .post_check import stop_held
from .posted_log import ENTRY, LATE, LINK, Posted, joined, new_entries

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/post-board/{card_id}/manual-post", tags=["Manual post"])
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class PostedLink(Input):
    key: Key
    digest: Digest
    link: Annotated[str, Field(min_length=1, max_length=LINK)]
    posted_at: Moment


def due_at(card):
    """Until when the link is expected: the delay after which the log calls a post late."""
    return parse_time(card["publish_at"]) + timedelta(minutes=LATE)


def standing(card, entry, at):
    """What is known of a card: a person said it went out, its hour is ahead, has come, or has passed without a link. None: not scheduled."""
    if entry:
        return "posted"
    if card["state"] != "scheduled":
        return None
    return "upcoming" if parse_time(card["publish_at"]) > at else "due" if at <= due_at(card) else "unconfirmed"


def waiting(s, at):
    """The cards whose hour has come and that no link confirms."""
    entries = joined(s)
    return [card for card in cards(s).values() if standing(card, entries.get(card["card_id"]), at) in ("due", "unconfirmed")]


def _may_post(s, card):
    return s.approver or s.role == "editor" and card["person_id"] == s.actor


def _to_post(s, card_id, digest):
    """The card, for the person who posts it, as long as the text they hold is the approved one."""
    card = cards(s, card_id).get(card_id) or missing()
    if not _may_post(s, card):
        raise HTTPException(403, "Only the person in charge of the post or an approver does this")
    if card["state"] != "scheduled" or card["digest"] != digest:  # another text or channel has taken the card out of this state
        conflict("This is not the approved text of a scheduled post")
    return card


@router.get("")
def read_standing(card_id: str, s=Depends(reader)):
    card, entry = cards(s, card_id).get(card_id) or missing(), joined(s).get(card_id)
    return {"state": standing(card, entry, aware(s.now())), "yours": _may_post(s, card), "person_id": card["person_id"], "publish_at": card["publish_at"],
            "digest": card["digest"] if card["state"] == "scheduled" else None,
            "entry": entry and {k: entry[k] for k in ("link", "posted_at", "digest", "by", "at")}}


@router.get("/text")
def approved_text(card_id: str, digest: Annotated[Digest, Query()], s=Depends(reader)):
    """The approved text to copy or to keep as a file. Not once it went out, so nobody posts it twice, and not while the checks hold it (C5)."""
    card = _to_post(s, card_id, digest)
    if card_id in joined(s):
        conflict("Another post is already joined to this card")
    stop_held(s, card, s.now())
    return {k: card[k] for k in ("card_id", "channel", "text", "digest")} | {"approved_by": card["review"]["by"], "approved_at": card["review"]["at"]}


@router.post("", status_code=201)
def confirm(card_id: str, body: PostedLink, s=Depends(writer)):
    def make(at):
        card = _to_post(s, card_id, body.digest)
        if body.posted_at + timedelta(minutes=1) <= parse_time(card["review"]["at"]):  # people write an hour without its seconds
            conflict("The post was approved after this time")
        item = Posted(channel=card["channel"], posted_at=body.posted_at, link=body.link, card_id=card_id)
        entries, _ = new_entries(s, [item], at, digest=card["digest"])
        return {"entries": entries, "skipped": [], "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(ENTRY, body, make, target=card_id)

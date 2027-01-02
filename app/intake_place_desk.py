"""The desk of places and source codes (B1): add one, end one, correct where a form or a request came in, and what each place brought.

The report adds up the forms of the lead desk and the quote requests of every campaign of the client. Each form, request and dong stands in
exactly one row by place and one row by source, and what is unknown has a row of its own, so the rows always add up to the whole."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import campaign_operations as operations, intake_places as places, post_board
from .campaign_operations_contracts import Id
from .campaign_operations_crm import counts
from .claim_desk import no_cache
from .database import get_db
from .input_rules import Day
from .knowledge_contracts import Input, Key, Ref
from .knowledge_store import Store, conflict, missing, parse_time, stamp
from .lead_desk import Desk, _leads, _open_text
from .models import Brand, Campaign, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/intake-places", tags=["Leads"], dependencies=[Depends(no_cache)])
Name = Annotated[str, Field(min_length=1, max_length=120, pattern=r"^[^\x00-\x1f\x7f]*[^\s\x00-\x1f\x7f][^\x00-\x1f\x7f]*$"), AfterValidator(_open_text)]
Channel = Literal["facebook", "instagram", "tiktok", "youtube", "zalo", "linkedin", "website", "phone", "email", "print", "other"]


class Place(Input):
    key: Key
    code: places.Code
    name: Name
    kind: places.Kind
    province: Name
    starts_on: Day
    ends_on: Day | None = None

    @model_validator(mode="after")
    def in_order(self):
        if self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("A place ends after it starts")
        return self


class Post(Input):
    brand_id: Ref
    card_id: Ref
    revision: Annotated[int, Field(strict=True, ge=1)]


class Source(Input):
    key: Key
    code: places.Code
    channel: Channel
    partner: Name | None = None
    place_id: Ref | None = None
    post: Post | None = None


class End(Input):
    key: Key
    reason: Name


class Correction(Input):
    key: Key
    kind: Literal["form", "rfq"]
    target_id: Id
    campaign_id: Ref | None = None
    expected_place_id: Ref | None  # the place the person saw
    place_id: Ref | None  # None: nobody knows
    reason: Name

    @model_validator(mode="after")
    def one_target(self):
        if (self.kind == "rfq") != bool(self.campaign_id):
            raise ValueError("Name the campaign of a quote request, and only of a quote request")
        return self


def desk(tenant_id: str, client_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return Desk(db, user, tenant_id, client_id)


def writer(tenant_id: str, client_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return Desk(db, user, tenant_id, client_id, write=True)


def decider(s=Depends(writer)):
    if not s.approver:  # before any receipt is read again
        missing()
    return s


def _free(known, code):
    if any(row["code"] == code for rows in known.values() for row in rows.values()):
        conflict("This code is already used for this client; a code is never used twice")


@router.get("")
def listed(s=Depends(desk)):
    known = places.book(s)
    return {**{name: sorted(rows.values(), key=lambda row: row["code"]) for name, rows in known.items()}, "today": places.day_of(s.now())}


@router.post("", status_code=201)
def add_place(body: Place, s=Depends(writer)):
    def make(at):
        _free(places.book(s), body.code)
        return {"id": new_id(), **body.model_dump(mode="json", exclude={"key"}), "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(places.PLACE, body, make)


@router.post("/sources", status_code=201)
def add_source(tenant_id: str, client_id: str, body: Source, s=Depends(writer), user=Depends(current_user)):
    def make(at):
        known = places.book(s)
        _free(known, body.code)
        if body.place_id and (known["places"].get(body.place_id) or missing())["end"]:
            conflict("This place has ended and takes nothing new")
        post = None
        if body.post:
            card = post_board.cards(Store(s.db, user, tenant_id, client_id, body.post.brand_id, write=False), body.post.card_id).get(body.post.card_id) or missing()
            if card["revision"] != body.post.revision:
                conflict("The post changed since you read it")
            if card["channel"] != body.channel:
                conflict("The code names another channel than its post")
            post = {**body.post.model_dump(), "title": card["title"], "digest": card["digest"]}
        return {"id": new_id(), **body.model_dump(mode="json", exclude={"key", "post"}), "post": post, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(places.SOURCE, body, make)


def _end(s, body, group, operation, ident):
    def make(at):
        if (places.book(s)[group].get(ident) or missing())["end"]:
            conflict("It has already ended")
        return {"id": ident, "reason": body.reason, "by": s.actor, "at": stamp(at)}, "internal", None
    return s.command(operation, body, make, target=ident)


@router.post("/{place_id}/end", status_code=201)
def end_place(place_id: str, body: End, s=Depends(decider)):
    return _end(s, body, "places", places.PLACE_END, place_id)


@router.post("/sources/{source_id}/end", status_code=201)
def end_source(source_id: str, body: End, s=Depends(decider)):
    return _end(s, body, "sources", places.SOURCE_END, source_id)


def _requests(s):
    """Every form and, for an approver, every quote request of the client, each as it counts today."""
    moved = places.moves(s)
    leads, _ = _leads(s)
    forms = [{"kind": "form", "target_id": f["form_id"], "campaign_id": None, "at": f["received_at"], "row": f,
              **places.now_at(f, moved=moved.get(("form", None, f["form_id"]), ()))} for lead in leads.values() for f in lead["forms"]]
    if not s.approver:
        return forms, None
    campaigns = s.db.scalars(select(Campaign.id).join(Brand, Brand.id == Campaign.brand_id).where(
        Campaign.tenant_id == s.scope["tenant_id"], Brand.tenant_id == s.scope["tenant_id"], Brand.client_id == s.scope["client_id"])).all()
    requests = []
    for cid, rows in operations.journals(s.db, s.scope["tenant_id"], s.scope["client_id"], campaigns).items():
        state = operations.state_of(rows)
        requests += [{"kind": "rfq", "target_id": lead["id"], "campaign_id": cid, "at": lead["occurred_at"], "row": lead,
                      **places.now_at(lead, places.visit_of(lead, state["sessions"]), moved.get(("rfq", cid, lead["id"]), ()))} for lead in state["leads"].values()]
    return forms, requests


@router.post("/corrections", status_code=201)
def correct(body: Correction, s=Depends(decider)):
    def make(at):
        forms, requests = _requests(s)
        found = next((r for r in (forms if body.kind == "form" else requests)
                      if (r["target_id"], r["campaign_id"]) == (body.target_id, body.campaign_id)), None) or missing()
        if found["place_id"] != body.expected_place_id:
            conflict("The place changed since you read it")
        if body.place_id == found["place_id"]:
            conflict("It already has this place")
        if body.place_id:
            places.pick(places.book(s), body.place_id, parse_time(found["at"]))
        return {"n": len(places.records(s, places.ASSIGN)) + 1, **body.model_dump(include={"kind", "target_id", "campaign_id", "reason"}), "from": found["place_id"],
                "to": body.place_id, "by": s.actor, "at": stamp(at)}, "restricted" if body.kind == "rfq" else "internal", None
    return s.command(places.ASSIGN, body, make)


def _sum(forms, requests):
    row = {"forms": len(forms), "requests": None, "quotes": None, "orders": None, "net_vnd": None}
    if requests is not None:
        leads = [r["row"] for r in requests]
        row.update(requests=len(leads), quotes=sum(bool(lead["quoted"]) for lead in leads), orders=sum(bool(lead["ordered"]) for lead in leads),
                   net_vnd=sum(lead["gross_vnd"] - lead["refunded_vnd"] for lead in leads if counts(lead)))
    return row


@router.get("/report")
def report(s=Depends(desk)):
    """Requests, quotes, orders and money only for an admin or owner; the others read how many forms came in where."""
    known, (forms, requests) = places.book(s), _requests(s)

    def split(field, rows):
        def of(ident):
            return [f for f in forms if f[field] == ident], None if requests is None else [r for r in requests if r[field] == ident]
        return [{"id": row["id"], **_sum(*of(row["id"]))} for row in sorted(rows, key=lambda r: r["code"])] + [{"id": None, **_sum(*of(None))}]
    reasons = {}
    for item in [*forms, *(requests or [])]:
        if not item["place_id"]:
            reasons[item["place_reason"]] = reasons.get(item["place_reason"], 0) + 1
    shown = [{k: r[k] for k in ("kind", "target_id", "campaign_id", "at", "place_id", "source_id", "place_reason")} for r in requests or []]
    return {"synthetic": True, "by_place": split("place_id", known["places"].values()), "by_source": split("source_id", known["sources"].values()),
            "total": _sum(forms, requests), "unknown_because": reasons, "requests": sorted(shown, key=lambda r: r["at"], reverse=True)}

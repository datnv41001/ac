"""Where a customer came in (B1): the places of one client, and the codes that say which channel, partner and post sent somebody.

A place and a source are two facts about one form or quote request: a fair is a place, the dealer who passed the link on is a source. Both are
records of the journal. A code is never changed, deleted or used again; a place that closed, or a code that was called back, only takes
nothing new. A person who picks a place must pick an open one. A code that arrives with a link is different: nobody is turned away because
of it, the request is kept and says why its place is unknown."""
from datetime import timedelta, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BeforeValidator, Field
from sqlalchemy import select, text

from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, conflict, missing, parse_time

ZONE = timezone(timedelta(hours=7))  # the day of a place is a day in Vietnam
PLACE, PLACE_END, SOURCE, SOURCE_END, ASSIGN = ("intake_place", "intake_place_end", "intake_source", "intake_source_end", "place_assign")
Code = Annotated[str, BeforeValidator(lambda v: v.strip().upper() if isinstance(v, str) else v),
                 Field(pattern=r"^[A-Z0-9](?:[A-Z0-9-]{0,22}[A-Z0-9])?$")]
# What a link carries is not checked here: a code somebody cut or changed is «unknown», not an error for the visitor.
Carried = Annotated[str, Field(min_length=1, max_length=200), AfterValidator(lambda v: v.strip().upper())]
Kind = Literal["showroom", "dealer", "fair", "site", "vehicle", "other"]
# How a person says a customer got in touch. The names shared with the channels of a source code (intake_place_desk.Channel) mean the same there;
# here somebody can also have walked in, and not knowing is an answer.
Contact = Literal["phone", "zalo", "showroom", "website", "other", "unknown"]


def hold(s):
    """One writer at a time for the places of a client, after the lock of the brand, as the lead desk takes them."""
    if s.postgres:
        s.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:held,145))"), {"held": f"leads:{s.scope['tenant_id']}:{s.scope['client_id']}"})


def records(s, *operations):
    """Across the brands of the client: a showroom sells all of them."""
    return s.db.scalars(select(Record).where(Record.tenant_id == s.scope["tenant_id"], Record.client_id == s.scope["client_id"],
                                             Record.operation.in_(operations))).all()


def book(s):
    """{"places": {id: place}, "sources": {id: source}}, each with `end`, the record that closed it, or None."""
    found = {PLACE: {}, SOURCE: {}, PLACE_END: {}, SOURCE_END: {}}
    for row in records(s, *found):
        found[row.operation][row.result["id"]] = row.result
    return {name: {key: {**value, "end": found[end].get(key)} for key, value in found[start].items()}
            for name, start, end in (("places", PLACE, PLACE_END), ("sources", SOURCE, SOURCE_END))}


def day_of(moment):
    return aware(moment).astimezone(ZONE).date().isoformat()


def _over(row, moment, dated):
    """Whether a place or a code that somebody ended takes this. A person adds nothing to it any more; what a file dates by itself (`dated`)
    still belongs to it up to the day it ended."""
    return bool(row["end"]) and not (dated and day_of(moment) <= day_of(parse_time(row["end"]["at"])))


def refusal(place, moment, dated=False):
    """Why this place takes no request that came in at this moment, or None. A fair that is over still takes yesterday's paper form."""
    if _over(place, moment, dated):
        return "place_ended"
    day = day_of(moment)
    return "outside_dates" if day < place["starts_on"] or place["ends_on"] and day > place["ends_on"] else None


def pick(known, place_id, moment):
    """The place a person chose: of this client, and open."""
    place = known["places"].get(place_id) or missing()
    if why := refusal(place, moment):
        conflict({"place_ended": "This place has ended and takes nothing new", "outside_dates": "This place was not open on that day"}[why])
    return place


def resolve(known, moment, *, place_code=None, source_code=None, dated=False):
    """What codes that came with a link or a file say: {"place_id", "source_id", "place_reason"}; never an error, always a reason when the place
    is unknown. The place named by itself counts before the place of the source."""
    def called(name, code):
        return next((row for row in known[name].values() if row["code"] == code.strip().upper()), None) if code else None
    place, source, reason = called("places", place_code), called("sources", source_code), "not_named"
    if source_code:
        if not source:
            reason = "unknown_source"
        elif _over(source, moment, dated):
            source, reason = None, "source_revoked"
        elif source["place_id"]:
            place = place or known["places"][source["place_id"]]
        else:
            reason = "source_without_place"
    if place_code and not called("places", place_code) and not place:
        reason = "unknown_place"
    if place:
        reason = refusal(place, moment, dated)
    return {"place_id": place["id"] if place and not reason else None, "source_id": source["id"] if source else None, "place_reason": reason}


def named(s, cmd, moment):
    """The fields a form, a visit or a quote request keeps. Nothing when it names no place: those records look as they always did."""
    place_id, code = getattr(cmd, "place_id", None), cmd.source_code
    if not place_id and not code:
        return {}
    hold(s)
    known = book(s)
    found = resolve(known, moment, source_code=code)
    if place_id:
        found.update(place_id=pick(known, place_id, moment)["id"], place_reason=None)
    return found


def moves(s):
    """{(kind, campaign or None, id of the form or request): every correction of its place, oldest first}."""
    found = {}
    for event in sorted((row.result for row in records(s, ASSIGN)), key=lambda e: e["n"]):
        found.setdefault((event["kind"], event.get("campaign_id"), event["target_id"]), []).append(event)
    return found


def now_at(row, visit=None, moved=()):
    """The place and source of a form or request as they count today. A request that named none takes those of its visit."""
    visit = visit or {}
    source = row.get("source_id") or visit.get("source_id")
    if moved:
        return {"place_id": moved[-1]["to"], "source_id": source, "place_reason": None if moved[-1]["to"] else "set_by_person"}
    own = next((r for r in (row, visit) if "place_reason" in r), {})
    return {"place_id": own.get("place_id"), "source_id": source, "place_reason": own.get("place_reason", "not_named")}


def visit_of(lead, sessions):
    """The visit a quote request came from, by the rule `reconcile` uses for its post."""
    visit = sessions.get(lead.get("session_id"))
    if visit and visit["plan_id"] == lead["plan_id"] and parse_time(visit["occurred_at"]) <= parse_time(lead["occurred_at"]):
        return visit
    return None

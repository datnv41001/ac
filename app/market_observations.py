"""Market intelligence (MKT-01): observations pinned to the excerpt and the date of a source, and the conclusions drawn from them.

An observation is one complete entry of an approved source revision: the server copies the excerpt, so nobody rephrases or shortens it.
The researcher states when it was observed, or null when the document does not say, and for how many days it counts as current. The day
the document was filed is shown apart and never stands in for that date. Every state is derived on read: a conclusion is `unsupported`
as soon as one source it cites is no longer approved, and `needs_review` while a cited observation is stale or undated. Nothing here
approves a public claim. Rows live in the knowledge journal and are never more open than the source."""

import re
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime, BeforeValidator, Field

from .business_knowledge import reader, writer
from .input_rules import Offset
from .knowledge_authority import invalid, scoped_references
from .knowledge_contracts import Input, Key, Name, Note, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_models import KnowledgeRevision
from .knowledge_store import aware, conflict, missing, parse_time, restrictive, stamp
from .models import new_id

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/market", tags=["Market intelligence"])
OBSERVATION, CONCLUSION = "market_observation", "market_conclusion"
Limit = Annotated[int, Query(ge=1, le=100)]


def _written(value):
    """A number such as 20260503 would be read as seconds since 1970, and the earliest years have no UTC form."""
    if not (isinstance(value, str) and re.match(r"[12]\d{3}-\d\d-\d\d", value)):
        raise ValueError("Write the time with its offset, like 2026-05-03T09:00:00+07:00")
    return value


class ObservationIn(Input):
    key: Key
    source_revision: Ref
    source_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    locator: Name
    observed_at: Annotated[AwareDatetime, BeforeValidator(_written)] | None  # required: an unknown date is said with null, not by leaving the field out
    fresh_days: Annotated[int, Field(strict=True, ge=1, le=730)]


class ConclusionIn(Input):
    key: Key
    statement: Note
    observations: Annotated[list[Ref], Field(min_length=1, max_length=12)]


def pinned_source(store, revision_id, at, sources):
    """The pinned revision and its state now; `sources` keeps the ones already read in this request."""
    if revision_id not in sources:
        row = store.get(KnowledgeRevision, revision_id)
        sources[revision_id] = row, store.summary(row, at)["state"]
    return sources[revision_id]


def observed(store, row, at, sources):
    """One observation as the API shows it: its excerpt, its date with the state of that date, and the source as it stands now."""
    pinned = row.result
    source, state = pinned_source(store, pinned["source_revision"], at, sources)
    when = parse_time(pinned["observed_at"]) if pinned["observed_at"] else None
    until = when + timedelta(days=pinned["fresh_days"]) if when else None
    return {"id": pinned["id"], "excerpt": pinned["excerpt"], "observed_at": pinned["observed_at"], "fresh_days": pinned["fresh_days"],
            "fresh_until": stamp(until) if until else None,
            "date_state": "undated" if when is None else "stale" if at >= until else "current",
            "source": {"revision_id": source.id, "digest": pinned["source_digest"], "locator": pinned["locator"], "state": state,
                       "publisher": source.data["publisher"], "document": source.data["document"], "recorded_at": stamp(source.created_at)},
            "recorded_by": row.actor, "recorded_at": stamp(row.effective_at)}


def cited_rows(store, ids):
    """The observation rows behind the ids. One that this reader may not see is missing, like one that does not exist."""
    rows = store.db.scalars(store.query(Record).filter_by(operation=OBSERVATION).where(Record.result["id"].as_string().in_(ids)))
    return {row.result["id"]: row for row in rows}


def support(observations):
    """(state, reasons) of a statement that rests on these observations, as `observed` shows them now."""
    reasons = []
    for item in observations:
        if item["source"]["state"] != "approved":
            reasons.append({"observation_id": item["id"], "issue": "source_" + item["source"]["state"]})
        if item["date_state"] != "current":
            reasons.append({"observation_id": item["id"], "issue": item["date_state"]})
    lost = any(reason["issue"].startswith("source_") for reason in reasons)
    return "unsupported" if lost else "needs_review" if reasons else "supported", reasons


def _concluded(row, observations):
    state, reasons = support(observations)
    return {"id": row.result["id"], "statement": row.result["statement"], "state": state, "reasons": reasons, "observations": observations,
            "recorded_by": row.actor, "recorded_at": stamp(row.effective_at)}


def _page(store, operation, limit, offset):
    rows = store.db.scalars(store.query(Record).filter_by(operation=operation)
                            .order_by(Record.effective_at.desc(), Record.id.desc()).offset(offset).limit(limit + 1)).all()
    return rows[:limit], len(rows) > limit


@router.post("/observations", status_code=201)
def observe(body: ObservationIn, store=Depends(writer)):
    def pin(at):
        source, state = pinned_source(store, body.source_revision, at, {})
        if source.kind != "source":
            invalid("An observation needs a source revision")
        if source.digest != body.source_digest:
            conflict("The source differs from the one you read; reload it")
        if state != "approved":
            conflict("Only a currently approved source can carry an observation")
        entry = next((e for e in source.data["entries"] if e["locator"] == body.locator), None)
        if entry is None:
            invalid("No entry at this source locator")
        if body.observed_at and body.observed_at > aware(source.created_at):
            invalid("The observation is dated after its source was recorded")
        # The copy is as closed as the source and everything the source names.
        visibility = restrictive("internal", source.visibility, *(row.visibility for row in scoped_references(store, source.data).values()))
        return {"id": new_id(), "source_revision": source.id, "source_digest": source.digest, "locator": body.locator, "excerpt": entry["excerpt"],
                "observed_at": stamp(body.observed_at) if body.observed_at else None, "fresh_days": body.fresh_days}, visibility, None

    return store.command(OBSERVATION, body, pin)


@router.get("/observations")
def observations(limit: Limit = 30, offset: Offset = 0, store=Depends(reader)):
    at, sources = store.now(), {}
    rows, more = _page(store, OBSERVATION, limit, offset)
    return {"items": [observed(store, row, at, sources) for row in rows], "more": more}


@router.post("/conclusions", status_code=201)
def conclude(body: ConclusionIn, store=Depends(writer)):
    def draw(at):
        if len(set(body.observations)) != len(body.observations):
            invalid("Duplicate observation")
        rows, sources = cited_rows(store, body.observations), {}
        if len(rows) != len(body.observations):
            missing()
        if any(pinned_source(store, row.result["source_revision"], at, sources)[1] != "approved" for row in rows.values()):
            conflict("A cited source is no longer approved")
        return ({"id": new_id(), "statement": body.statement, "observations": body.observations},
                restrictive(*(row.visibility for row in rows.values())), None)

    return store.command(CONCLUSION, body, draw)


@router.get("/conclusions")
def conclusions(limit: Limit = 30, offset: Offset = 0, store=Depends(reader)):
    at, sources = store.now(), {}
    rows, more = _page(store, CONCLUSION, limit, offset)
    cited = cited_rows(store, {key for row in rows for key in row.result["observations"]})
    shown = {key: observed(store, row, at, sources) for key, row in cited.items()}
    return {"items": [_concluded(row, [shown[key] for key in row.result["observations"]]) for row in rows], "more": more}

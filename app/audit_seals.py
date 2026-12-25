"""Seals that make tampering with the audit log visible (AD-14).

The log is append-only for the application, not for somebody with database access. A seal fixes one range of it: the fingerprint of every
event in order (time, then id) and the digest of the seal before. A seal is itself an event, `audit.sealed`, so it lies in the same
append-only table and the next seal covers it. Its id follows from tenant and number: two seals cannot take one place in the chain.

An event is sealed once it is SETTLE old, so that a transaction still under way does not look like an insertion. An event that
appears later than that inside a sealed period is reported: nobody can tell a very late event from a planted one.

What a check of the database alone cannot show stands in LIMITS. A seal kept outside the database closes the second limit."""

from datetime import timedelta, timezone
from typing import Annotated
from uuid import NAMESPACE_URL, uuid5

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import DateTime, String, Text, case, cast, func, literal_column, or_, select, text, type_coerce
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .knowledge_store import canonical, conflict, digest
from .models import AuditEvent, User, utcnow
from .security import current_user, require_tenant

EVENT = "audit.sealed"
SETTLE = timedelta(minutes=10)
BATCH, STEP = 200, 20  # events in one seal, seals in one request
FIRST = ("", "")  # before every event; a time that is no usable time (infinity, BC, a number) also sorts here and never looks new
LIMITS = ["Events after the last seal are not protected yet: sealing covers them once they are ten minutes old.",
          "Somebody who can write to the database can also make every seal anew or remove the newest ones. Only a seal kept outside the "
          "database shows that: note number and digest of the last seal and give them as kept_number and kept_digest."]
REASONS = {
    "changed": "This event is not the one that was sealed",
    "removed": "A sealed event is gone from the log of this tenant",
    "inserted": "This event is in a sealed period and no seal knows it: it was planted, moved here, or written more than ten minutes late",
    "seal_changed": "This seal was changed; the events of its period cannot be compared",
    "seal_missing": "This seal is missing, or a record that only looks like a seal was added",
    "seal_link": "This seal does not follow the one before it: one of the two was replaced",
    "seal_rewritten": "This seal is not the kept one: it, or something before it, was changed after the copy was made",
}
router = APIRouter(prefix="/api/tenants/{tenant_id}/event-seals", tags=["Audit seals"])


class Seal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    tenant: str
    number: int
    previous: str | None
    start: tuple[str, str]  # first key of the period
    until: tuple[str, str]  # first key after it
    count: int
    events: list[tuple[str, str]]  # id and fingerprint, in order
    by: str
    at: str
    digest: str

    def sound(self):
        return self.digest == digest(canonical(self.model_dump(mode="json", exclude={"digest"}))) and self.count == len(self.events)


def head(seal):
    return seal and {"number": seal.number, "digest": seal.digest, "until": seal.until[0], "count": seal.count, "at": seal.at, "by": seal.by}


def written(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")


def seal_id(tenant, number):
    return str(uuid5(NAMESPACE_URL, f"amc.audit-seal/{tenant}/{number}"))


def columns(db):
    """The stored values as text, compared byte by byte, so an odd value written by hand is reported and stops nothing."""
    table = AuditEvent.__table__.c
    if db.get_bind().dialect.name == "postgresql":
        utc = func.timezone(literal_column("'UTC'"), table.occurred_at, type_=DateTime())
        shown = func.to_char(utc, literal_column("'YYYY-MM-DD HH24:MI:SS.US'"), type_=Text())  # drops the era, NULL for infinity
        when = func.coalesce(case((table.occurred_at >= literal_column("'0001-01-01 00:00:00+00'"), shown)), "").collate("C")
        ident, plain = table.id.collate("C"), cast
    else:
        when = case((func.typeof(table.occurred_at) == "text", type_coerce(table.occurred_at, String)), else_="")
        ident, plain = table.id, type_coerce
    return when, ident, [plain(table[n], Text) for n in ("user_id", "event", "subject_id", "details")]


def fetch(db, tenant, start=FIRST, until=None, limit=None, ids=None, newest=False):
    """Rows (when, id, user, event, subject, details) of one tenant, in log order."""
    when, ident, rest = columns(db)
    query = select(when, ident, *rest).where(AuditEvent.tenant_id == tenant)
    if ids is not None:
        query = query.where(AuditEvent.id.in_(ids))
    if newest:
        query = query.where(AuditEvent.event == EVENT)
    if start != FIRST:
        query = query.where(or_(when > start[0], (when == start[0]) & (ident >= start[1])))
    if until:
        query = query.where(or_(when < until[0], (when == until[0]) & (ident < until[1])))
    order = (when.desc(), ident.desc()) if newest else (when, ident)
    return [tuple(v if isinstance(v, str) else repr(v) for v in row) for row in db.execute(query.order_by(*order).limit(limit))]


def fingerprint(tenant, row):
    return digest(canonical([tenant, *row]))


def read(tenant, row):
    """The seal a row holds, or None when it is not what `seal` wrote."""
    when, ident, user, event, subject, details = row
    try:
        found = Seal.model_validate_json(details)
        honest = found.sound() and ident == seal_id(tenant, found.number)
    except ValueError:  # also a ValidationError or a text that is no Unicode
        return None
    return found if honest and (when, user, event, subject, tenant) == (found.at, found.by, EVENT, tenant, found.tenant) else None


def stored(db, tenant, numbers):
    """The seals with these numbers; None stands for one that was changed."""
    places = {seal_id(tenant, n): n for n in numbers}
    return {places[row[1]]: read(tenant, row) for row in fetch(db, tenant, ids=list(places))}


def seal(db, tenant, actor):
    """Seal the settled events after the last seal, at most STEP seals; the caller commits."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,3))"), {"key": "audit-seal:" + tenant})
    now = utcnow()
    newest = fetch(db, tenant, limit=2 * STEP + 1, newest=True)
    last = max((s for row in newest if (s := read(tenant, row))), key=lambda s: s.number, default=None)
    if newest and (last is None or read(tenant, newest[0]) is None):
        conflict("The newest seal was changed or is not a seal. Run the check; sealing goes on once it is restored")
    start, end, made = last.until if last else FIRST, (written(now - SETTLE), ""), []
    rows = fetch(db, tenant, start, end, BATCH * STEP + 1) if start < end else []
    more = len(rows) > BATCH * STEP
    if not more and all(row[3] == EVENT for row in rows):
        rows = []  # a seal alone needs no further seal, or sealing would never come to rest
    for at in range(0, min(len(rows), BATCH * STEP), BATCH):
        part, after = rows[at:at + BATCH], rows[at + BATCH:at + BATCH + 1]
        body = dict(tenant=tenant, number=last.number + 1 if last else 1, previous=last and last.digest, start=start, count=len(part),
                    until=after[0][:2] if after else end, events=[(row[1], fingerprint(tenant, row)) for row in part], by=actor, at=written(now))
        last = Seal(**body, digest=digest(canonical(body)))
        start = last.until
        made.append(last)
        db.add(AuditEvent(id=seal_id(tenant, last.number), tenant_id=tenant, user_id=actor, event=EVENT, subject_id=tenant,
                          details=last.model_dump(mode="json"), occurred_at=now))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        conflict("Another seal took this place in the chain. Try again; if it stays, run the check")
    return {"seals": [head(s) for s in made], "more": more, "last_seal": head(last)}


def compare(db, tenant, rows, sealed):
    """What differs between the events of one period and its seal, in log order."""
    order, prints = {ident: n for n, (ident, _) in enumerate(sealed.events)}, dict(sealed.events)
    known = [order[row[1]] for row in rows if row[1] in order]
    seen, places = set(), []

    def place(rank, kind, ident, row=None):
        places.append((rank, dict(kind=kind, seal=sealed.number, event_id=ident, position=order.get(ident, -1) + 1 or None,
                                  event=row and row[3], occurred_at=row and row[0], reason=REASONS[kind])))

    for row in rows:
        if row[1] not in order:
            place((known[len(seen)] if len(seen) < len(known) else len(order)) - .5, "inserted", row[1], row)
            continue
        seen.add(row[1])
        if fingerprint(tenant, row) != prints[row[1]]:
            place(order[row[1]], "changed", row[1], row)
    gone = [ident for ident in order if ident not in seen]
    elsewhere = {row[1]: row for row in fetch(db, tenant, ids=gone)} if gone else {}
    for ident in gone:
        row = elsewhere.get(ident)
        if row is None or fingerprint(tenant, row) != prints[ident]:  # an equal one only lies behind the limit of this read
            place(order[ident], "changed" if row else "removed", ident, row)
    return [found for _, found in sorted(places, key=lambda p: p[0])]


def check(db, tenant, after=0, kept=None, copies=None):
    """One bounded step of the check: the seals after number `after`, up to the first that is broken.

    `kept` holds digests of seals kept outside, by number. `copies` holds whole ones; they take the place of the stored seals, so
    the events behind a remade or missing seal are still compared, and a damaged event is named before the seal."""
    kept, copies = kept or {}, copies or {}
    kept = {**kept, **{n: s.digest for n, s in copies.items()}}
    outside = max(kept, default=0)
    total = db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.tenant_id == tenant, AuditEvent.event == EVENT))
    found = stored(db, tenant, range(max(after, 1), after + STEP + 2))
    previous, walk = copies.get(after) or found.get(after), []
    for n in range(after + 1, after + STEP + 1):
        if n not in found and total <= n - 1 and outside < n:
            break
        here = found.get(n)
        use, fault = copies.get(n) or here, None
        if n not in found:
            fault = "seal_missing"
        elif here is None:
            fault = "seal_changed"
        elif kept.get(n, here.digest) != here.digest:
            fault = "seal_rewritten"
        elif (here.previous, here.start) != (previous.digest, previous.until) if previous else n == 1 and (here.previous, here.start) != (None, FIRST):
            fault = "seal_link"
        walk.append((n, use, fault))
        if fault and n not in copies:
            break
        previous = use
    if after and after not in found and not walk:
        raise HTTPException(404, "There is no seal with this number")
    periods = [use for _, use, _ in walk if use]
    rows = fetch(db, tenant, periods[0].start, max(s.until for s in periods), sum(s.count for s in periods) + BATCH) if periods else []
    events, seals, last, reached = [], [], None, after
    for reached, use, fault in walk:
        events = compare(db, tenant, [r for r in rows if use.start <= r[:2] < use.until], use) if use else []
        if fault:
            seals.append(dict(kind=fault, seal=reached, event_id=seal_id(tenant, reached), position=None, event=EVENT, occurred_at=None,
                              reason=REASONS[fault]))
        else:
            last = use
        if events:
            break
    broken = events + seals[:1]
    # More seals than this step reached: the next one may be missing, and then the next step says so.
    going = reached + 1 in found or reached + 1 in copies or total > reached or not broken and outside > reached
    state = "broken" if broken else "unfinished" if going else "rest_intact" if after else "intact" if walk else "nothing_sealed"
    unsealed = None
    if last and not going:
        when, ident, _ = columns(db)
        unsealed = db.scalar(select(func.count()).select_from(AuditEvent).where(
            AuditEvent.tenant_id == tenant, or_(when > last.until[0], (when == last.until[0]) & (ident >= last.until[1]))))
    return {"state": state, "after": after, "broken": broken, "next": reached if going else None, "last_seal": head(last),
            "unsealed_events": unsealed, "limits": LIMITS}


def listed(entry):
    """An audit entry for the listing; the fingerprints of a seal are for the check, not for reading."""
    if entry["event"] != EVENT or not isinstance(entry["details"], dict):
        return entry
    return entry | {"details": {k: v for k, v in entry["details"].items() if k != "events"}}


@router.post("")
def seal_events(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "admin")
    made = seal(db, tenant_id, user.id)
    db.commit()
    return made


@router.get("/check")
def check_events(tenant_id: str, after: int = Query(0, ge=0, le=10**9), kept_number: int | None = Query(None, ge=1, le=10**9),
                 kept_digest: Annotated[str | None, Query(pattern=r"^[0-9a-f]{64}$")] = None,
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "admin")
    if (kept_number is None) != (kept_digest is None):
        raise HTTPException(422, "Give kept_number and kept_digest together")
    return check(db, tenant_id, after, {kept_number: kept_digest} if kept_number else None)

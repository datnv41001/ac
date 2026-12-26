"""Snapshots of measured figures (WF-17, MKT-16): a person imports the CSV export of an ad account, a site, a search console or an AI answer report.

The original bytes, their digest, the source, the account, the period, the time zone and the time of retrieval are written once and never
changed; the rows read from them stand beside. The same file counts once. A corrected file becomes the next revision and shows what changed.
Rows live in the knowledge journal; what is in force is derived on read. Nothing is fetched from a platform."""
import csv
import hashlib
import io
import zlib
from base64 import b64decode, b64encode
from datetime import date, datetime, timedelta
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import AfterValidator, Field, model_validator
from sqlalchemy import or_, select

from . import figure_file as file
from .business_knowledge import reader, writer
from .claim_desk import no_cache
from .input_rules import INTEGER, Day, Moment, Offset
from .knowledge_contracts import Input, Key, Name, Note, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, parse_time, stamp
from .models import new_id
from .webhook_models import WebhookEffect, WebhookEndpoint, WebhookEvent

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/figures", tags=["Figure snapshots"], dependencies=[Depends(no_cache)])
SNAPSHOT, WITHDRAWAL = "figure_snapshot", "figure_withdrawal"
REPORT_ZONE = "Asia/Ho_Chi_Minh"
SHOWN, MAX_DAYS, MAX_EVENTS = 100, 366, 20_000
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Whole = Annotated[int, Field(strict=True, ge=1, le=10_000)]
LIMITS = ["The person who imports states the source, the account, the period and the time of retrieval; no platform confirms them.",
          "Figures of a platform count what the platform attributes to itself; they are not confirmed orders."]


def known_zone(name):
    try:
        ZoneInfo(name)
    except (ValueError, OSError, LookupError):
        raise ValueError("Write a time zone such as Asia/Ho_Chi_Minh") from None
    return name


Revision = Annotated[int, Path(le=INTEGER)]
Zone = Annotated[str, Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9_+/-]+$"), AfterValidator(known_zone)]


class Pin(Input):
    id: Ref
    revision: Whole
    digest: Digest


class Column(Input):
    column: Annotated[int, Field(strict=True, ge=0, lt=file.MAX_COLUMNS)]
    field: Literal[tuple(file.HEADINGS)]


class FileIn(Input):
    name: Name
    content: Annotated[str, Field(min_length=4, max_length=file.MAX_BYTES * 4 // 3 + 100, json_schema_extra={"contentEncoding": "base64"})]  # base64: the bytes as they are on disk
    source: Literal[tuple(file.SOURCES)]
    account: Name
    currency: Literal["VND", "USD"] | None = None
    time_zone: Zone
    from_day: Day
    to_day: Day
    retrieved_at: Moment
    columns: Annotated[list[Column], Field(max_length=file.MAX_COLUMNS)] | None = None
    numbers: Literal["comma", "dot"] | None = None
    dates: Literal["dmy", "mdy"] | None = None
    corrects: Pin | None = None

    @model_validator(mode="after")
    def in_order(self):
        if self.from_day.year < 2000 or not 0 <= (self.to_day - self.from_day).days < MAX_DAYS:
            raise ValueError("The period runs from its first day to its last day, one year at most, not before 2000")
        if self.columns and len({item.column for item in self.columns}) != len(self.columns):
            raise ValueError("Name each column once")
        return self


class SaveIn(FileIn):
    key: Key
    digest: Digest  # of the reading the person saw: another reading of the same file is not saved under it


class WithdrawIn(Input):
    key: Key
    revision: Whole
    digest: Digest
    reason: Note


class Already(Exception):
    pass


def account_key(name):
    """An ad account is written 123-456-7890 or 1234567890; the hyphen of a site address belongs to its name."""
    text = "".join(name.split()).casefold()
    return digits if (digits := text.replace("-", "")).isdigit() else text


def heads(store):
    """The newest revision of every snapshot, without its rows; `withdrawn` names who ended it and why."""
    r = Record.result
    rows = store.db.execute(store.query(Record).where(Record.operation.in_((SNAPSHOT, WITHDRAWAL))).with_only_columns(
        Record.operation, r["id"].as_string().label("id"), r["revision"].as_integer().label("revision"), r["digest"].as_string().label("digest"),
        r["meta"].label("meta"), r["reason"].as_string().label("reason"), Record.actor, Record.effective_at)).all()
    ended = {row.id: {"reason": row.reason, "by": row.actor, "at": stamp(row.effective_at)} for row in rows if row.operation == WITHDRAWAL}
    newest = {}
    for row in rows:
        if row.operation == SNAPSHOT and row.revision > getattr(newest.get(row.id), "revision", 0):
            newest[row.id] = row
    return [{"id": row.id, "revision": row.revision, "digest": row.digest, **row.meta, "recorded_by": row.actor, "recorded_at": stamp(row.effective_at),
             "withdrawn": ended.get(row.id)} for row in sorted(newest.values(), key=lambda row: (row.meta["from_day"], row.id), reverse=True)]


def stored(store, snapshot_id, revision):
    # The revision is read, not filtered: a database may try the cast on journal rows of another kind first.
    keys = store.db.execute(store.query(Record).where(Record.operation == SNAPSHOT, Record.result["id"].as_string() == snapshot_id).with_only_columns(
        Record.id, Record.result["revision"].as_integer().label("revision"))).all()
    return store.get(Record, next((row.id for row in keys if row.revision == revision), None) or missing())


def pinned(store, snapshot_id, revision, expected):
    """The snapshot in force under exactly this revision and digest."""
    head = next((item for item in heads(store) if item["id"] == snapshot_id), None) or missing()
    if head["withdrawn"]:
        conflict("This snapshot was withdrawn")
    if (head["revision"], head["digest"]) != (revision, expected):
        conflict("The snapshot has a newer revision; reload it")
    return head


def reading(store, body):
    """(answer of the reader, what is kept about the file) for the stated terms."""
    now = aware(store.now())
    if body.retrieved_at > now:
        file.refuse("The file cannot have been retrieved in the future")
    zone = ZoneInfo(body.time_zone)
    if body.retrieved_at < datetime.combine(body.from_day, datetime.min.time(), zone):
        file.refuse("The file was retrieved before its period began")
    try:
        raw = b64decode(body.content, validate=True)
    except ValueError:
        file.refuse("The content is not base64")
    found = file.read(raw, body)
    metrics = [field for field in file.METRICS if any(c["field"] == field for c in found["reading"]["columns"])]
    after = datetime.combine(body.to_day + timedelta(days=1), datetime.min.time(), zone)
    terms = {"source": body.source, "account": body.account, "currency": body.currency, "time_zone": body.time_zone,
             "from_day": body.from_day.isoformat(), "to_day": body.to_day.isoformat()}
    meta = {**terms, "file": {"name": body.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}, "retrieved_at": stamp(body.retrieved_at),
            # Retrieved before the last day was over: the platform can still change these figures.
            "provisional": body.retrieved_at < after, "reading": found["reading"],
            "breakdown": [c["field"] for c in found["reading"]["columns"] if c["field"] in ("day", *file.TEXTS)],
            "rows": len(found["rows"]), "left_out": len(found["left_out"]), "totals": file.total(found["rows"], metrics)}
    meta["breakdown"].sort()
    meta["same_file"] = digest(canonical([{**terms, "account": account_key(body.account)}, meta["file"]["sha256"], found["reading"]]))
    return raw, found, meta


def place(store, meta, corrects):
    """What saving this file would do: (state, the snapshot it meets). Two files never count the same figures twice."""
    active = [item for item in heads(store) if not item["withdrawn"]]
    target = pinned(store, corrects.id, corrects.revision, corrects.digest) if corrects else None
    # The same bytes taken again after the last day are news: the figures are final now.
    kept = next((item for item in ([target] if target else active) if item["same_file"] == meta["same_file"] and item["provisional"] <= meta["provisional"]), None)
    if kept:
        return "already_recorded", kept

    def account(item):
        return item["source"], account_key(item["account"])

    met = [item for item in active if (target is None or item["id"] != target["id"]) and (
        item["file"]["sha256"] == meta["file"]["sha256"] or account(item) == account(meta) and item["breakdown"] == meta["breakdown"]
        and item["from_day"] <= meta["to_day"] and meta["from_day"] <= item["to_day"])]
    if target:
        if account(target) != account(meta):
            conflict("A correction keeps the source and the account of the snapshot")
        return ("overlaps", met[0]) if met else ("correction", target)
    if not met:
        return "new", None
    first = met[0]
    # A shorter file is no correction of a longer one: it would drop the days it does not hold.
    covers = first["file"]["sha256"] == meta["file"]["sha256"] or meta["from_day"] <= first["from_day"] and first["to_day"] <= meta["to_day"]
    return ("needs_correction" if len(met) == 1 and account(first) == account(meta) and covers else "overlaps"), first


def changes(before, after):
    """What a corrected file changes, row by row; `before` and `after` hold meta and rows."""
    old, new = ({canonical(file.same(row)): row for row in side["rows"]} for side in (before, after))
    changed = [{"day": row["day"], "of": row["of"], "values": {name: [old[key]["v"].get(name), row["v"].get(name)] for name in {**old[key]["v"], **row["v"]}
                                                                if old[key]["v"].get(name) != row["v"].get(name)}} for key, row in new.items() if key in old]
    changed = [item for item in changed if item["values"]]
    added, removed = [row for key, row in new.items() if key not in old], [row for key, row in old.items() if key not in new]
    a, b = before["meta"], after["meta"]
    return {"counts": {"changed": len(changed), "added": len(added), "removed": len(removed)}, "changed": changed[:SHOWN], "added": added[:SHOWN],
            "removed": removed[:SHOWN], "totals": {name: [a["totals"].get(name), b["totals"].get(name)] for name in {**a["totals"], **b["totals"]}},
            "stated": {name: [a[name], b[name]] for name in ("from_day", "to_day", "time_zone", "currency", "retrieved_at", "breakdown", "left_out") if a[name] != b[name]}}


def brief(head):
    return None if head is None else {name: head[name] for name in ("id", "revision", "digest", "source", "account", "from_day", "to_day")}


@router.get("")
def snapshots(store=Depends(reader)):
    return {"sources": [{"id": key, **value} for key, value in file.SOURCES.items()], "fields": list(file.HEADINGS), "items": heads(store), "limits": LIMITS,
            "may_import": store.role != "viewer", "may_withdraw": store.approver}


@router.post("/check")
def check(body: FileIn, store=Depends(writer)):
    """Reads the file and says what saving would do. Nothing is saved."""
    _, found, meta = reading(store, body)
    answer = {**found, "rows": found["rows"][:20], "left_out": found["left_out"][:SHOWN], "meta": meta, "state": "question", "current": None, "changes": None, "digest": None}
    if found["questions"]:
        return answer
    state, met = place(store, meta, body.corrects)
    answer |= {"state": state, "current": brief(met), "digest": digest(canonical([meta, found["rows"], found["left_out"]]))}
    if state in ("correction", "needs_correction"):
        answer["changes"] = changes(stored(store, met["id"], met["revision"]).result, {"meta": meta, "rows": found["rows"]})
        answer["older_than_current"] = parse_time(meta["retrieved_at"]) < parse_time(met["retrieved_at"])
    return answer


@router.post("", status_code=201)
def save(body: SaveIn, store=Depends(writer)):
    def record(at):
        raw, found, meta = reading(store, body)
        if found["questions"]:
            file.refuse("The file leaves a question open; check it first")
        if digest(canonical([meta, found["rows"], found["left_out"]])) != body.digest:
            conflict("This is not the reading you checked; check the file again")
        state, met = place(store, meta, body.corrects)
        if state == "already_recorded":
            raise Already(met)
        if state == "needs_correction":
            conflict("Figures of this account and period, or this file, are recorded already; send the file as a correction of them")
        if state == "overlaps":
            conflict("This file counts figures that another snapshot already counts")
        return {"id": met["id"] if met else new_id(), "revision": met["revision"] + 1 if met else 1, "digest": body.digest, "meta": meta, "rows": found["rows"],
                "left_out": found["left_out"], "raw": b64encode(zlib.compress(raw)).decode("ascii")}, "internal", None

    try:
        made = store.command(SNAPSHOT, body, record)
    except Already as kept:  # nothing is written, so the first time of retrieval stays
        head = kept.args[0]
        return {"id": head["id"], "revision": head["revision"], "digest": head["digest"], "already_recorded": True}
    return {"id": made["id"], "revision": made["revision"], "digest": made["digest"], "already_recorded": False}


def _days(first, last):
    return [(first + timedelta(days=n)).isoformat() for n in range((last - first).days + 1)]


def figures(store, from_day, to_day):
    """The figures in force for these days, one entry for each snapshot: the weekly report pins id, revision and digest of what it uses."""
    asked, found, left = _days(from_day, to_day), [], []
    for head in heads(store):
        if head["withdrawn"] or head["from_day"] > asked[-1] or head["to_day"] < asked[0]:
            continue
        rows, source = stored(store, head["id"], head["revision"]).result["rows"], file.SOURCES[head["source"]]
        inside = [day for day in asked if head["from_day"] <= day <= head["to_day"]]
        dated = "day" in head["breakdown"]
        entry = {**brief(head), "group": source["group"], "zero_may_be_unknown": source.get("zero_may_be_unknown", False), "breakdown": head["breakdown"], "currency": head["currency"],
                 "money_unit": {"VND": "dong", "USD": "millionth of a dollar", None: None}[head["currency"]], "time_zone": head["time_zone"],
                 "other_time_zone": head["time_zone"] != REPORT_ZONE, "retrieved_at": head["retrieved_at"], "provisional": head["provisional"],
                 "left_out": head["left_out"], "sha256": head["file"]["sha256"]}
        if not dated and len(inside) < len(_days(date.fromisoformat(head["from_day"]), date.fromisoformat(head["to_day"]))):
            left.append({**entry, "reason": "The file has no day column and covers days outside the ones asked for"})
            continue
        mine = [row for row in rows if not dated or row["day"] in inside]
        metrics = list(rows[0]["v"])
        found.append({**entry, "totals": file.total(mine, metrics), "rows": len(mine), "not_added": [name for name in metrics if name in file.NOT_ADDED],
                      "unmeasured": {name: gaps for name in metrics if (gaps := sum(row["v"][name] is None for row in mine))},
                      "days_not_covered": [day for day in asked if day not in inside],
                      "days_without_a_row": [day for day in inside if day not in {row["day"] for row in mine}] if dated else None})
    for entry in found:
        entry["also_in"] = [other["id"] for other in found if other is not entry and other["breakdown"] != entry["breakdown"]
                            and other["from_day"] <= entry["to_day"] and entry["from_day"] <= other["to_day"]
                            and (other["source"], account_key(other["account"])) == (entry["source"], account_key(entry["account"]))]
    return {"from_day": asked[0], "to_day": asked[-1], "time_zone": REPORT_ZONE, "entries": found, "not_counted": left, "limits": LIMITS}


@router.get("/period")
def period(from_day: Day, to_day: Day, store=Depends(reader)):
    if not 0 <= (to_day - from_day).days < MAX_DAYS:
        file.refuse("Choose the days in order, one year at most")
    return figures(store, from_day, to_day)


@router.get("/{snapshot_id}/revisions/{revision}")
def detail(snapshot_id: str, revision: Revision, limit: Annotated[int, Query(ge=1, le=200)] = 100, offset: Offset = 0, store=Depends(reader)):
    row = stored(store, snapshot_id, revision)
    kept = row.result
    head = next(item for item in heads(store) if item["id"] == snapshot_id)
    return {"id": snapshot_id, "revision": revision, "digest": kept["digest"], **kept["meta"], "recorded_by": row.actor, "recorded_at": stamp(row.effective_at),
            "current_revision": head["revision"], "withdrawn": head["withdrawn"], "items": kept["rows"][offset:offset + limit],
            "more": len(kept["rows"]) > offset + limit, "lines_left_out": kept["left_out"][:SHOWN],
            "changes": changes(stored(store, snapshot_id, revision - 1).result, kept) if revision > 1 else None}


@router.get("/{snapshot_id}/revisions/{revision}/file")
def download(snapshot_id: str, revision: Revision, kind: Literal["original", "rows"] = "original", store=Depends(reader)):
    kept = stored(store, snapshot_id, revision).result
    meta = kept["meta"]
    if kind == "original":
        raw = zlib.decompress(b64decode(kept["raw"]))
        if hashlib.sha256(raw).hexdigest() != meta["file"]["sha256"]:
            conflict("The stored bytes no longer match their digest")
        name = meta["file"]["name"]  # a colleague downloads it: it opens as a table and never as a program
        return {"name": name if name.lower().endswith((".csv", ".tsv", ".txt")) else name + ".csv", "sha256": meta["file"]["sha256"], "base64": b64encode(raw).decode("ascii")}
    out, first = io.StringIO(newline=""), kept["rows"][0]
    names, metrics = [n for n in file.TEXTS if n in first["of"]], [n for n in file.METRICS if n in first["v"]]
    unit = {"VND": "_vnd", "USD": "_micro_usd", None: ""}[meta["currency"]]
    table = csv.writer(out)
    table.writerow(["source", "account", "time_zone", "retrieved_at", "revision", "line", "day", *names, *(m + unit if m in file.MONEY else m for m in metrics)])
    for row in kept["rows"]:
        table.writerow([meta["source"], file.safe_cell(meta["account"]), meta["time_zone"], meta["retrieved_at"], revision, row["line"], row["day"],
                        *(file.safe_cell(row["of"][name]) for name in names), *(row["v"][name] for name in metrics)])
    raw = out.getvalue().encode("utf-8-sig")
    return {"name": f"figures-{snapshot_id[:8]}-r{revision}.csv", "sha256": hashlib.sha256(raw).hexdigest(), "base64": b64encode(raw).decode("ascii")}


@router.get("/{snapshot_id}/reconciliation")
def reconciliation(snapshot_id: str, endpoint_id: str, revision: Annotated[int, Query(le=INTEGER)], digest: Annotated[str, Query(pattern=r"^[0-9a-f]{64}$")], store=Depends(reader)):
    """The rows of one revision against the signed events of one endpoint: by event id, by day in the time zone of the snapshot, by amount."""
    head = pinned(store, snapshot_id, revision, digest)
    endpoint = store.db.scalar(select(WebhookEndpoint).filter_by(tenant_id=store.scope["tenant_id"], id=endpoint_id)) or missing()
    if "event_id" not in head["breakdown"]:
        conflict("This file has no column with event ids, so its rows cannot be matched with events")
    rows = {row["of"]["event_id"]: row for row in stored(store, snapshot_id, revision).result["rows"]}
    zone, utc = ZoneInfo(head["time_zone"]), ZoneInfo("UTC")
    begin = datetime.combine(date.fromisoformat(head["from_day"]), datetime.min.time(), zone)
    end = datetime.combine(date.fromisoformat(head["to_day"]) + timedelta(days=1), datetime.min.time(), zone)
    e, f = WebhookEvent, WebhookEffect
    events = store.db.execute(
        select(e.provider_event_id, e.created_at, f.kind, f.subject, f.amount, f.currency).join(f, (f.event_id == e.id) & (f.tenant_id == e.tenant_id))
        .where(e.tenant_id == store.scope["tenant_id"], e.endpoint_id == endpoint_id,
               or_(e.provider_event_id.in_(list(rows)), (e.created_at >= begin.astimezone(utc)) & (e.created_at < end.astimezone(utc))))
        .order_by(e.created_at, e.id).limit(MAX_EVENTS + 1)).all()
    if len(events) > MAX_EVENTS:
        conflict("Too many events in this period; import a shorter one")
    campaigns = {row["of"].get("campaign") for row in rows.values()} - {None}
    found, agreed, elsewhere, uncompared = [], 0, 0, 0

    def differs(kind, event_id, in_file, in_event):
        found.append({"kind": kind, "event_id": event_id, "line": rows[event_id]["line"] if event_id in rows else None, "file": in_file, "event": in_event})

    for event in events:
        row, before = rows.get(event.provider_event_id), len(found)
        local, plain = (aware(event.created_at).astimezone(where).date().isoformat() for where in (zone, utc))
        if row is None:
            # An endpoint serves the whole agency: only an event of a campaign in this file is said to be missing from it.
            if event.subject in campaigns:
                differs("missing_in_file", event.provider_event_id, None, {"day": local, "amount": event.amount, "currency": event.currency})
            else:
                elsewhere += 1
            continue
        if row["day"] and row["day"] != local:
            differs("time_zone" if row["day"] == plain else "day", event.provider_event_id, row["day"], local)
        if event.kind == "spend" and "cost" in row["v"]:
            if event.currency != head["currency"]:
                differs("currency", event.provider_event_id, head["currency"], event.currency)
            elif event.currency != "VND":  # the event does not say whether it counts dollars, cents or millionths
                uncompared += 1
            elif row["v"]["cost"] != event.amount:
                differs("amount", event.provider_event_id, row["v"]["cost"], event.amount)
        if "campaign" in row["of"] and event.kind == "spend" and row["of"]["campaign"] != event.subject:
            differs("campaign", event.provider_event_id, row["of"]["campaign"], event.subject)
        agreed += len(found) == before
    known = {event.provider_event_id for event in events}
    for event_id, row in rows.items():
        if event_id not in known:
            differs("missing_in_events", event_id, {"day": row["day"], "amount": row["v"].get("cost")}, None)
    kinds = [item["kind"] for item in found]
    return {"snapshot": brief(head), "time_zone": head["time_zone"], "endpoint": {"id": endpoint.id, "provider": endpoint.provider},
            "rows": len(rows), "agreed": agreed, "counts": {kind: kinds.count(kind) for kind in sorted(set(kinds))}, "differences": found[:2 * SHOWN],
            "more": len(found) > 2 * SHOWN, "events_of_other_campaigns": elsewhere, "amounts_not_compared": uncompared,
            "limits": ["An event carries the time AMC received it, not the time the platform counted it."]}


@router.post("/{snapshot_id}/withdrawal", status_code=201)
def withdraw(snapshot_id: str, body: WithdrawIn, store=Depends(writer)):
    """Takes a wrong snapshot out of every report; its record stays readable. An owner or admin decides."""
    if not store.approver:
        raise HTTPException(403, "Only an owner or admin withdraws figures")

    def end(at):
        pinned(store, snapshot_id, body.revision, body.digest)
        return {"id": snapshot_id, "revision": body.revision, "digest": body.digest, "reason": body.reason}, "internal", None

    return store.command(WITHDRAWAL, body, end, target=snapshot_id)

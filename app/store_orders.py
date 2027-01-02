"""Orders of a shop, from the CSV it exports (B8): what each order says now, what is set apart, and which ones AMC already knows.

Every file and every decision of a person is one record of the journal, for the owner and the admins only. Nothing is added up when a file is
saved: what counts is worked out on read, from the files in the order they were written and the time each was exported. So a file imported
twice adds nothing, an older file never overwrites a newer one, and the order of the lines does not matter. Nothing here creates an order of
AMC, and nothing but the code of an order joins one by itself. The bytes of the file are not kept, because a column nobody named may hold
anything; its digest is."""
import hashlib
from base64 import b64decode
from collections import Counter
from datetime import date, datetime
from itertools import groupby
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import Field, model_validator
from sqlalchemy import select

from . import campaign_operations as operations, figure_file, intake_places as places, store_order_file as file
from .business_knowledge import reader, writer
from .campaign_operations_contracts import Id
from .campaign_operations_crm import counts
from .claim_desk import no_cache
from .input_rules import Moment, Offset
from .knowledge_contracts import Input, Key, Name, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, parse_time, stamp
from .lead_desk import Open
from .models import Brand, Campaign, new_id
from .redaction import mask

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/store-orders", tags=["Store orders"], dependencies=[Depends(no_cache)])
FILE, MATCH = "store_order_file", "store_order_match"
SHOWN, NEAR_DAYS = 100, 3
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Code = Annotated[str, Field(min_length=1, max_length=80)]


class Column(Input):
    column: Annotated[int, Field(strict=True, ge=0, lt=figure_file.MAX_COLUMNS)]
    field: Literal[tuple(file.HEADINGS)]


class Status(Input):
    label: Annotated[str, Field(max_length=figure_file.MAX_CELL)]
    state: Literal[file.STATES]


class FileIn(Input):
    name: Name
    content: Annotated[str, Field(min_length=4, max_length=figure_file.MAX_BYTES * 4 // 3 + 100, json_schema_extra={"contentEncoding": "base64"})]
    taken_at: Moment  # when the shop exported it: this decides which of two files is newer, never the time of the import
    columns: Annotated[list[Column], Field(max_length=figure_file.MAX_COLUMNS)] | None = None
    statuses: Annotated[list[Status], Field(max_length=file.MAX_STATUSES)] | None = None
    numbers: Literal["comma", "dot"] | None = None
    dates: Literal["dmy", "mdy"] | None = None
    reconciled: bool = False  # the person compared the orders this file changes and takes the new content
    replaces: Ref | None = None  # the same bytes, read in another way or with a corrected time of export

    @model_validator(mode="after")
    def once(self):
        if self.columns and len({item.column for item in self.columns}) != len(self.columns):
            raise ValueError("Name each column once")
        if self.statuses and len({file.label(item.label) for item in self.statuses}) != len(self.statuses):
            raise ValueError("Name each status once")
        return self


class SaveIn(FileIn):
    key: Key
    digest: Digest  # of what the person saw


class WithdrawIn(Input):
    key: Key
    revision: Annotated[int, Field(strict=True, ge=1)]
    reason: Open


class ChoiceIn(Input):
    key: Key
    code: Code
    event: Annotated[str, Field(max_length=80)] | None  # None: the order itself; "": its refunds without an event code
    seen: Digest  # of the answers the person was offered
    pick: Digest


class MatchIn(Input):
    key: Key
    code: Code
    campaign_id: Ref
    rfq_id: Id
    same: bool


class Already(Exception):
    pass


def approver(s=Depends(reader)):
    return s if s.approver else missing()


def decider(s=Depends(writer)):
    return s if s.approver else missing()  # before any receipt is read again


def journal(s):
    """{brand: its records, oldest first}. A store of one client, such as a desk of leads, gets all its brands."""
    found = {}
    for row in s.db.scalars(s.query(Record).where(Record.operation.in_((FILE, MATCH)))):
        found.setdefault(row.brand_id, []).append({**row.result, "by": row.actor, "recorded_at": stamp(row.effective_at)})
    return {brand: sorted(rows, key=lambda row: row["n"]) for brand, rows in found.items()}


def files(rows):
    """{id: newest reading of a file}, also of a withdrawn one. `first` is its place in the journal: a file that is read again keeps it, so the
    files after it are not taken for files that came before."""
    found = {}
    for row in rows:
        if row["kind"] == "file":
            found[row["id"]] = {**row, "first": found.get(row["id"], {"first": row["n"]})["first"]}
    return found


def standing_files(rows):
    return [row for row in files(rows).values() if not row["withdrawn"]]


def _option(content, found=None):
    return {"pick": digest(canonical(content)), "content": content, "found": found}


def _refunds(parts):
    return _option({"refunds": sorted(parts, key=lambda part: (part["day"] or "", part["amount_vnd"]))})


def _unique(options):
    return list({option["pick"]: option for option in options if option}.values())


def told(rows):
    """{(order code, event): what one file says}. The event is None for the order itself and "" for its refunds without an event code: those
    stay together, since nothing in the file tells two of them apart."""
    found, bare = {}, {}
    for row in sorted(rows, key=canonical):
        if not row["refund"]:
            content = {"day": row["day"], "state": row["state"], "total_vnd": row["total"], "refunded_vnd": row["refunded"], "refund_day": row["refund_day"],
                       "place_code": row["place"], "source_code": row["source"]}
            found.setdefault((row["code"], None), []).append(_option(content, row["found"]))
        elif row["event"]:
            found.setdefault((row["code"], row["event"]), []).append(_refunds([{"amount_vnd": row["refunded"], "day": row["refund_day"]}]))
        else:
            bare.setdefault(row["code"], []).append({"amount_vnd": row["refunded"], "day": row["refund_day"]})
    return {**{key: _unique(options) for key, options in found.items()}, **{(code, ""): [_refunds(parts)] for code, parts in bare.items()}}


def _readings(now, new):
    """The ways to read refunds without an event code: the ones before, the new ones, both together, or equal lines as one refund."""
    before, after = (option["content"]["refunds"] if option else [] for option in (now, new))
    both = Counter(map(canonical, before)) | Counter(map(canonical, after))
    each = {canonical(part): part for part in [*before, *after]}
    distinct = list({canonical(part): part for part in after}.values())
    return _unique([now, new, _refunds([each[name] for name in both.elements()]), _refunds(distinct), *(_refunds([part]) for part in distinct[:4])])


def _take(slot, event, options, at, reconciled):
    """Adds what one file says about one order or refund, and says what that did."""
    now, held = slot["now"], slot["held"]
    fresh = [option for option in options if option["pick"] not in slot["settled"]]
    if not fresh or now and [option["pick"] for option in fresh] == [now["pick"]]:
        if at >= slot["at"]:
            slot["at"] = at
            if held and at >= held["at"]:
                slot["held"] = None
        return "repeated"
    if now and at < slot["at"]:
        if len(fresh) == 1:
            slot["trail"].append((at, fresh[0]["content"]))
        return "older"
    several = len(fresh) > 1 or event == "" and len(fresh[0]["content"]["refunds"]) > 1
    if not several and (not now or reconciled and event != ""):
        slot.update(now=fresh[0], at=at, held=held if held and held["at"] > at else None)
        slot["trail"].append((at, fresh[0]["content"]))
        return "changed" if now else "new"
    if held and held["at"] > at:
        return "older"
    slot["held"] = {"at": at, "reason": "no_event_code" if event == "" else "two_lines" if several else "changed",
                    "options": _readings(now, fresh[0]) if event == "" else _unique([now, *fresh])}
    return "held"


def _seen(held):
    return digest(canonical([option["pick"] for option in held["options"]]))


def fold(rows):
    """{(code, event): slot}: `now` is what counts, `held` what waits for a person, `log` every file and decision about it. An older file only
    adds to the log; equal content is dropped; other content of the same code counts after a person compared it."""
    slots = {}
    for entry in sorted([*standing_files(rows), *(row for row in rows if row["kind"] == "content")], key=lambda row: row.get("first", row["n"])):
        if entry["kind"] == "content":
            slot = slots.get((entry["code"], entry["event"]))
            held = slot and slot["held"]
            chosen = held and _seen(held) == entry["seen"] and next((option for option in held["options"] if option["pick"] == entry["pick"]), None)
            if chosen:  # otherwise the file behind the question was withdrawn
                slot.update(now=chosen, at=held["at"], held=None)
                slot["trail"].append((held["at"], chosen["content"]))
                if entry["event"] == "":
                    slot["settled"] |= {option["pick"] for option in held["options"]}
                slot["log"].append({"file_id": None, "file": None, "at": entry["recorded_at"], "outcome": "decided", "contents": [chosen["content"]], "by": entry["by"]})
            continue
        at = parse_time(entry["meta"]["taken_at"])
        for key, options in told(entry["rows"]).items():
            slot = slots.setdefault(key, {"now": None, "at": at, "held": None, "settled": set(), "trail": [], "log": []})
            outcome = _take(slot, key[1], options, at, entry["reconciled"])
            slot["log"].append({"file_id": entry["id"], "file": entry["meta"]["name"], "at": entry["meta"]["taken_at"], "outcome": outcome,
                                "contents": [option["content"] for option in options], "by": entry["by"]})
    return slots


def _months(trail, content):
    """[(amount, day)] of a refund that the order states as one growing sum: what a newer file adds belongs to the day of that file."""
    parts = []
    for step in [*(said for _, said in sorted(trail, key=lambda item: item[0])), content]:
        amount, day = step["refunded_vnd"], step["refund_day"]
        before = sum(part[0] for part in parts)
        if parts and amount == before and day == parts[-1][1]:
            continue
        if parts and amount > before and (day is None or parts[-1][1] is None or day > parts[-1][1]):
            parts.append((amount - before, day))
        else:
            parts = [(amount, day)] if amount else []
    return parts


def _refund(amount, day, event):
    return {"amount_vnd": amount, "day": day, "month": day and day[:7], "event": event}


def _order(code, slots):
    """One order as its file states it, before the orders of AMC are looked at."""
    order, apart, refunds, asked = slots.get(None), [], [], []
    for event, slot in sorted(slots.items(), key=lambda item: (item[0] is not None, item[0] or "")):
        if held := slot["held"]:
            asked.append({"event": event, "reason": held["reason"], "seen": _seen(held),
                          "options": [{"pick": option["pick"], "content": option["content"], "now": bool(slot["now"]) and option["pick"] == slot["now"]["pick"]} for option in held["options"]]})
            apart.append({"reason": held["reason"], "event": event})
    content = order["now"]["content"] if order and order["now"] else None
    state = content and content["state"]
    standing = {None: "apart", "pending": "pending", "cancelled": "cancelled"}.get(state, "counted")
    if content is None and order is None:
        apart.append({"reason": "no_order", "event": None})
    elif standing == "counted" and content["refunded_vnd"] > content["total_vnd"]:
        standing = "apart"
        apart.append({"reason": "refund_too_large", "event": None, **_refund(content["refunded_vnd"], content["refund_day"], None)})
    lines = [_refund(part["amount_vnd"], part["day"], event) for event, slot in slots.items() if event is not None and slot["now"]
             for part in slot["now"]["content"]["refunds"]]
    if standing == "counted" and content["refunded_vnd"]:
        refunds = [_refund(amount, day, None) for amount, day in _months(order["trail"], content)]
        why = "stated_twice"
    else:
        why = None if standing == "counted" else "no_order" if order is None else "order_not_counted"
    left = content["total_vnd"] if standing == "counted" else 0
    # By day, and what has no day last: never by the order of the lines. Refunds of one day that do not fit together are all set apart.
    for _, same_day in groupby(sorted(lines, key=lambda part: (part["day"] is None, part["day"] or "", part["event"], part["amount_vnd"])), key=lambda part: part["day"]):
        whole = list(same_day)
        sized = [part for part in whole if part["amount_vnd"]]
        fits = why is None and sum(part["amount_vnd"] for part in sized) <= left
        if fits:
            refunds += sized
            left -= sum(part["amount_vnd"] for part in sized)
        apart += [{"reason": why or ("refund_too_large" if part["amount_vnd"] else "refund_without_amount"), **part} for part in whole if not (fits and part["amount_vnd"])]
    if state == "refund" and standing == "counted" and not refunds:
        standing = "apart"
        apart.append({"reason": "refund_without_amount", "event": None})
    return {"code": code, "day": content and content["day"], "month": content and content["day"] and content["day"][:7], "state": state, "standing": standing,
            "total_vnd": content and content["total_vnd"], "refunds": refunds, "apart": apart, "questions": asked, "amc": None, "suspects": [],
            "versions": max(len(slot["log"]) for slot in slots.values())}


def _place(known, item, now):
    """The place and source as the file named them. What was found at the import stays, also after the place ended; a code that was unknown then
    is looked up again, because a place may be written down after its first order."""
    content = now["content"] if now else {}
    asked = {"place_code": content.get("place_code"), "source_code": content.get("source_code")}
    first = now["found"] if now else {"place_id": None, "source_id": None, "place_reason": "not_named"}
    if any(asked.values()) and not (first["place_id"] and (first["source_id"] or not asked["source_code"])):
        again = places.resolve(known, moment_of(content["day"]), dated=True, **asked)
        first = {"place_id": first["place_id"] or again["place_id"], "source_id": first["source_id"] or again["source_id"],
                 "place_reason": None if first["place_id"] else again["place_reason"]}
    item.update(first, **asked)


def moment_of(day):
    return datetime.combine(date.fromisoformat(day), datetime.min.time(), places.ZONE)


def amc_orders(s):
    """{brand: {(campaign, request): the order}} of every campaign, read and never written."""
    wanted = select(Campaign.id, Campaign.brand_id).join(Brand, Brand.id == Campaign.brand_id).where(
        Campaign.tenant_id == s.scope["tenant_id"], Brand.tenant_id == s.scope["tenant_id"], Brand.client_id == s.scope["client_id"])
    brands, found = dict(s.db.execute(wanted).all()), {}
    for cid, rows in operations.journals(s.db, s.scope["tenant_id"], s.scope["client_id"], list(brands)).items():
        for lead in operations.state_of(rows)["leads"].values():
            if lead["ordered"]:
                deal = lead.get("opportunity") or {}
                closed = deal.get("won_at") or (deal.get("closed_at") if deal.get("status") == "won" else None) or lead["last_event_at"]
                found.setdefault(brands[cid], {})[cid, lead["id"]] = {
                    "campaign_id": cid, "rfq_id": lead["id"], "state": lead["state"], "day": places.day_of(parse_time(closed)),
                    "total_vnd": lead["gross_vnd"] if lead["confirmed"] else deal.get("order_amount_vnd"),
                    "net_vnd": lead["gross_vnd"] - lead["refunded_vnd"] if counts(lead) else None,
                    "codes": {code.upper() for code in (lead["id"], deal.get("order_id")) if code}}
    return found


def _join(items, amc, rows):
    """By code, or because a person said so. Equal money within three days is only a suspicion, and its order waits apart."""
    said = {(row["code"], row["campaign_id"], row["rfq_id"]): row["same"] for row in rows if row["kind"] == "amc"}
    joined = {code: ((cid, rid), "person") for (code, cid, rid), same in said.items() if same and (cid, rid) in amc and code in items}
    taken = {key for key, _ in joined.values()}
    by_code = {code: [key for key, order in amc.items() if code in order["codes"] and key not in taken and said.get((code, *key)) is not False]
               for code in items if code not in joined}
    joined |= {code: (keys[0], "code") for code, keys in by_code.items() if len(keys) == 1}
    taken = {key for key, _ in joined.values()}
    for code, item in items.items():
        if code in joined:
            key, by = joined[code]
            item["amc"] = {**_shown(amc[key]), "by": by}
            if item["standing"] == "counted":
                item["standing"] = "in_amc"
        elif item["standing"] == "counted":
            near = [key for key, order in amc.items() if key in by_code[code] or key not in taken and said.get((code, *key)) is not False
                    and order["state"] != "cancelled" and order["total_vnd"] and order["total_vnd"] == item["total_vnd"]
                    and abs((date.fromisoformat(order["day"]) - date.fromisoformat(item["day"])).days) <= NEAR_DAYS]
            if near:
                item.update(standing="apart", suspects=[_shown(amc[key]) for key in sorted(near)])
                item["apart"].append({"reason": "suspected_duplicate", "event": None})


def _shown(order):
    return {name: value for name, value in order.items() if name != "codes"}


def view(rows, slots, known, amc):
    """{code: order} of one brand. Money only where it counts, here or in the books of AMC; elsewhere it is None and never zero."""
    of = {}
    for (code, event), slot in slots.items():
        of.setdefault(code, {})[event] = slot
    items = {code: _order(code, found) for code, found in sorted(of.items())}
    for code, item in items.items():
        _place(known, item, of[code].get(None, {}).get("now"))
    _join(items, amc, rows)
    for item in items.values():
        has = item["standing"] in ("counted", "in_amc")
        back = sum(part["amount_vnd"] for part in item["refunds"])
        item.update(gross_vnd=item["total_vnd"] if has else None, refunded_vnd=back if has else None, net_vnd=item["total_vnd"] - back if has else None,
                    refunds=item["refunds"] if has else [])
    return items


def summary(items):
    """Counted money by month: a sale in the month of its order, a refund in the month of the refund, and None where the file names no day."""
    counted, months = [item for item in items if item["standing"] == "counted"], {}
    for item in counted:
        months.setdefault(item["month"], [0, 0])[0] += item["gross_vnd"]
        for part in item["refunds"]:
            months.setdefault(part["month"], [0, 0])[1] += part["amount_vnd"]
    return {"orders": len(counted), "gross_vnd": sum(i["gross_vnd"] for i in counted), "refunded_vnd": sum(i["refunded_vnd"] for i in counted),
            "net_vnd": sum(i["net_vnd"] for i in counted), "in_amc": sum(i["standing"] == "in_amc" for i in items),
            "apart": sum(i["standing"] == "apart" for i in items), "waiting": sum(bool(i["questions"] or i["suspects"]) for i in items),
            "months": [{"month": month, "gross_vnd": sold, "refunded_vnd": back} for month, (sold, back) in sorted(months.items(), key=lambda m: (m[0] is None, m[0] or ""))]}


def orders(s):
    """What the shop orders say now, for a report: {"items", "totals"}. `s` is the store of a brand, or a desk of the client for all its brands.

    `standing` decides what may be added: "counted" is money AMC does not know yet, "in_amc" stands in the ledger of a campaign already,
    "pending" and "cancelled" are no money, and "apart" waits for the reason in `apart`. Add up `net_vnd` of the counted ones only."""
    if not s.approver:
        missing()
    known, amc, found = places.book(s), amc_orders(s), []
    for brand, rows in sorted(journal(s).items()):
        found += [{"brand_id": brand, **item} for item in view(rows, fold(rows), known, amc.get(brand, {})).values()]
    return {"items": found, "totals": summary(found)}


def _brief(row):
    return {"id": row["id"], "revision": row["revision"], "recorded_by": row["by"], "recorded_at": row["recorded_at"], "withdrawn": row["withdrawn"], **row["meta"]}


def _elsewhere(s, sha):
    """Whether another brand of this client holds the same file: the same orders would count twice for the client."""
    newest = {}
    for row in places.records(s, FILE):
        if row.brand_id != s.scope["brand_id"] and row.result["revision"] > newest.get(row.result["id"], {"revision": 0})["revision"]:
            newest[row.result["id"]] = row.result
    return any(not row["withdrawn"] and row["meta"]["sha256"] == sha for row in newest.values())


def reading(s, body):
    """(answer for the person, the record that would be kept or None, the file it meets or None). Nothing is written here."""
    if body.taken_at > aware(s.now()):
        figure_file.refuse("The file cannot have been exported in the future")
    try:
        raw = b64decode(body.content, validate=True)
    except ValueError:
        figure_file.refuse("The content is not base64")
    rows = journal(s).get(s.scope["brand_id"], [])
    active, sha = standing_files(rows), hashlib.sha256(raw).hexdigest()
    last = max(active, key=lambda row: row["n"], default=None)
    found = file.read(raw, body, last["statuses"] if last else {})
    answer = {**found, "rows": found["rows"][:20], "left_out": found["left_out"][:SHOWN], "state": "question", "current": None, "digest": None,
              "counts": {"rows": len(found["rows"]), "left_out": len(found["left_out"])}}
    if found["questions"]:
        return answer, None, None
    known = places.book(s)
    for row in found["rows"]:
        row["found"] = None if row["refund"] else places.resolve(known, moment_of(row["day"]), place_code=row["place"], source_code=row["source"], dated=True)
    meaning = digest(canonical([found["reading"], [{k: v for k, v in row.items() if k != "found"} for row in found["rows"]], found["left_out"]]))
    met = next((row for row in active if row["meta"]["sha256"] == sha), None)
    if body.replaces and (met is None or met["id"] != body.replaces):
        conflict("Only the same file can be read again; withdraw the other one")
    taken = stamp(body.taken_at)
    if _elsewhere(s, sha):
        state = "other_brand"
    elif met and met["meaning"] == meaning and (not body.replaces or met["meta"]["taken_at"] == taken):
        state = "already_recorded"
    else:
        state = "new" if met is None else "read_again" if body.replaces else "same_file"
    entry = {"kind": "file", "id": met["id"] if met else "", "revision": met["revision"] + 1 if met else 1, "n": rows[-1]["n"] + 1 if rows else 1,
             "withdrawn": None, "reconciled": body.reconciled, "meaning": meaning, "rows": found["rows"], "left_out": found["left_out"],
             "statuses": {file.label(item["label"]): item["state"] for item in found["statuses"]},
             "meta": {"name": mask(body.name), "sha256": sha, "bytes": len(raw), "taken_at": taken, "reading": found["reading"], "rows": len(found["rows"]), "left_out": len(found["left_out"])}}
    after = rows if state == "already_recorded" else [*rows, {**entry, "by": s.actor, "recorded_at": stamp(s.now())}]
    before, slots, amc = fold(rows), fold(after), amc_orders(s).get(s.scope["brand_id"], {})
    mine = {key: said for key, slot in slots.items() if after is not rows for said in slot["log"] if said["file_id"] == entry["id"]}
    outcomes = {key: said["outcome"] for key, said in mine.items()}
    changes = []
    for key in sorted(mine, key=lambda key: (key[0], key[1] is not None, key[1] or "")):
        was, now = before.get(key, {}).get("now"), slots[key]["now"]
        if was and (outcomes[key] in ("changed", "held") or now and now["pick"] != was["pick"]):
            changes.append({"code": key[0], "event": key[1], "outcome": outcomes[key], "before": was["content"], "after": mine[key]["contents"]})
    items = view(after, slots, known, amc)
    unknown = Counter(row["place"] or row["source"] for row in found["rows"] if not row["refund"] and (row["place"] or row["source"]) and not row["found"]["place_id"])
    answer.update(
        state=state, current=met and _brief(met), digest=digest(canonical([entry, sorted([code, event or "", event is None, how] for (code, event), how in outcomes.items())])),
        counts={**answer["counts"], **{how: 0 for how in ("new", "changed", "repeated", "older", "held")}, **Counter(outcomes.values())},
        changes=changes[:SHOWN], more_changes=max(0, len(changes) - SHOWN), unknown_places=[{"code": code, "lines": n} for code, n in sorted(unknown.items())][:SHOWN],
        before=summary(view(rows, before, known, amc).values()), after=summary(items.values()),
        apart=[items[code] for code in sorted({code for code, _ in mine}) if items[code]["apart"]][:SHOWN])
    return answer, entry, met


@router.get("")
def listed(limit: Annotated[int, Query(ge=1, le=200)] = 50, offset: Offset = 0, waiting: bool = False, s=Depends(approver)):
    """The newest orders first; with `waiting`, only the ones set apart or waiting for a person."""
    rows = journal(s).get(s.scope["brand_id"], [])
    items = list(view(rows, fold(rows), places.book(s), amc_orders(s).get(s.scope["brand_id"], {})).values())
    shown = [item for item in items if not waiting or item["apart"]]
    shown.sort(key=lambda item: item["day"] or "", reverse=True)
    return {"files": [_brief(row) for row in sorted(files(rows).values(), key=lambda row: row["n"], reverse=True)], "totals": summary(items),
            "fields": list(file.HEADINGS), "states": list(file.STATES), "items": shown[offset:offset + limit], "found": len(shown), "more": len(shown) > offset + limit}


@router.get("/history")
def history(code: Annotated[str, Query(min_length=1, max_length=80)], s=Depends(approver)):
    """Everything the files and the people said about one order, in the order it was written."""
    slots = {event: slot for (name, event), slot in fold(journal(s).get(s.scope["brand_id"], [])).items() if name == code.strip().upper()} or missing()
    return {"code": code.strip().upper(), "lines": [{"event": event, "log": slot["log"]} for event, slot in sorted(slots.items(), key=lambda item: (item[0] is not None, item[0] or ""))]}


@router.post("/check")
def check(body: FileIn, s=Depends(decider)):
    """Reads the file and says what saving would do. Nothing is saved."""
    return reading(s, body)[0]


@router.post("", status_code=201)
def save(body: SaveIn, s=Depends(decider)):
    def record(at):
        places.hold(s)  # two brands of one client cannot take the same file at once
        answer, entry, met = reading(s, body)
        if answer["questions"]:
            figure_file.refuse("The file leaves a question open; check it first")
        if answer["state"] == "already_recorded":
            raise Already(met)
        if answer["state"] == "other_brand":
            conflict("Another brand of this client holds this file already")
        if answer["state"] == "same_file":
            conflict("This file is recorded with another reading; say that it replaces it")
        if answer["digest"] != body.digest:
            conflict("This is not the reading you checked; check the file again")
        return {**entry, "id": entry["id"] or new_id()}, "restricted", None

    try:
        made = s.command(FILE, body, record)
    except Already as kept:  # nothing is written, so the first time of export stays
        return {"id": kept.args[0]["id"], "revision": kept.args[0]["revision"], "already_recorded": True}
    return {"id": made["id"], "revision": made["revision"], "already_recorded": False}


@router.post("/files/{file_id}/withdrawal", status_code=201)
def withdraw(file_id: Ref, body: WithdrawIn, s=Depends(decider)):
    """Takes a wrong file out of the count; what it said before stays in the journal."""
    def end(at):
        rows = journal(s).get(s.scope["brand_id"], [])
        row = files(rows).get(file_id) or missing()
        if row["withdrawn"] or row["revision"] != body.revision:
            conflict("The file changed since you read it")
        kept = {name: value for name, value in row.items() if name not in ("by", "recorded_at", "first")}
        return {**kept, "revision": row["revision"] + 1, "n": rows[-1]["n"] + 1, "rows": [], "left_out": [], "withdrawn": {"reason": body.reason}}, "restricted", None
    made = s.command(FILE, body, end, target=file_id)
    return {"id": made["id"], "revision": made["revision"], "withdrawn": made["withdrawn"]}


def _decide(s, body, kind, allowed):
    def write(at):
        rows = journal(s).get(s.scope["brand_id"], [])
        items = view(rows, fold(rows), places.book(s), amc_orders(s).get(s.scope["brand_id"], {}))
        allowed(items.get(body.code) or missing(), items, rows)
        return {"kind": kind, "n": rows[-1]["n"] + 1, **body.model_dump(mode="json", exclude={"key"})}, "restricted", None
    return s.command(MATCH, body, write)


@router.post("/choices", status_code=201)
def choose(body: ChoiceIn, s=Depends(decider)):
    """Which of the contents one code came with is right."""
    def allowed(item, items, rows):
        asked = next((question for question in item["questions"] if question["event"] == body.event), None)
        if not asked or asked["seen"] != body.seen or body.pick not in [option["pick"] for option in asked["options"]]:
            conflict("The question changed since you read it")
    return _decide(s, body, "content", allowed)


@router.post("/matches", status_code=201)
def match(body: MatchIn, s=Depends(decider)):
    """Whether a shop order and an order of AMC are one sale. Only for a pair that was shown, or that somebody decided about before."""
    def allowed(item, items, rows):
        pair = body.campaign_id, body.rfq_id
        linked = item["amc"] and (item["amc"]["campaign_id"], item["amc"]["rfq_id"]) == pair
        shown = linked or any((order["campaign_id"], order["rfq_id"]) == pair for order in item["suspects"])
        if not shown and not any(row["kind"] == "amc" and (row["code"], row["campaign_id"], row["rfq_id"]) == (body.code, *pair) for row in rows):
            missing()
        others = [other for other in items.values() if other["amc"] and (other["code"] == body.code) != ((other["amc"]["campaign_id"], other["amc"]["rfq_id"]) == pair)]
        if body.same and others:
            conflict("One of the two is joined to another order already")
    return _decide(s, body, "amc", allowed)

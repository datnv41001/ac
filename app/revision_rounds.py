"""The agreed number of revision rounds. A statement of work the customer signed says how many rounds each document includes; every request
of the customer on a shared version is counted from the review journal, with the reason a person of the agency gave.

The count is derived on read: new wishes in the order of the versions, a mistake of the agency never. A round beyond the number starts only
after an approver made it free or the customer signed its price, which is a statement of work of its own. Nothing here stops a request."""
from decimal import Decimal
from hashlib import sha256
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, model_validator
from sqlalchemy import and_, event, inspect, select
from sqlalchemy.orm import Session

from . import commercial
from .commercial_models import SowDocument, SowRevision, SowSignoff
from .database import get_db
from .delivery import Input, as_utc, not_found, working_copy
from .delivery_models import ClientReview, ReviewEntry
from .input_rules import Stored
from .knowledge_contracts import Key
from .knowledge_models import KnowledgeCommand
from .knowledge_store import Store, conflict, stamp
from .models import Client, Deliverable, User, new_id, utcnow
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/revision-rounds", tags=["Client delivery"])
REASON, CHOICE, PAGE = "round_reason", "round_choice", 100
REQUESTS = ("changes_requested", "rejected")
HOLDS = {"needs_reason": "Record the reason why the customer returned this version first: our mistake or a new wish",
         "needs_choice": "This revision round is beyond the agreed number: an approver makes it free or offers a price first",
         "waiting_customer": "This revision round is beyond the agreed number: it starts when the customer has signed its price"}
STATES = {"before_agreement": "gửi trước khi khách ký số vòng, không tính", "withdrawn": "khách đã duyệt lại đúng bản cũ, không tính",
          "outside": "ngoài các hợp đồng có số vòng, không tính", "needs_reason": "chưa ghi lý do", "our_mistake": "lỗi của chúng tôi, không tính",
          "same_round": "yêu cầu mới, cùng vòng với yêu cầu trước", "included": "yêu cầu mới, nằm trong số đã gồm",
          "needs_choice": "yêu cầu mới, vượt số đã gồm, chưa chọn miễn phí hay tính giá", "free": "yêu cầu mới, vượt số đã gồm, làm miễn phí",
          "waiting_customer": "yêu cầu mới, vượt số đã gồm, chờ khách ký giá", "priced": "yêu cầu mới, vượt số đã gồm, khách đã ký giá"}


class Pinned(Input):
    """What the person read: the version of the customer's request and the number of notes on the document."""
    key: Key
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    sequence: int = Field(ge=0, strict=True)


class Reason(Pinned):
    reason: Literal["our_mistake", "new_wish"]
    note: Annotated[str, Field(min_length=5, max_length=400), Stored]  # the customer reads it
    sow_id: str | None = Field(max_length=36)  # None = work outside every agreement about rounds


class Choice(Pinned):
    choice: Literal["free", "priced"]
    price_amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def price_or_free(self):
        if (self.choice == "priced") != (self.price_amount is not None):
            raise ValueError("A priced round has a price above zero, a free round has none")
        return self


def statements(run, tenant_id):
    """{id: statement of work}. What counts is the last revision the customer signed, so an unsigned change of the terms lifts nothing;
    `since` is the first signature under a number."""
    d, r, s, found = SowDocument, SowRevision, SowSignoff, {}
    for row in run(select(d.id, d.client_id, d.title, r.revision, r.digest, r.scope, r.price_minor, r.currency, s.created_at.label("signed_at"))
                   .join(r, and_(r.tenant_id == d.tenant_id, r.sow_id == d.id))
                   .outerjoin(s, and_(s.tenant_id == d.tenant_id, s.sow_id == d.id, s.revision == r.revision))
                   .where(d.tenant_id == tenant_id).order_by(d.created_at, d.id, r.revision)):
        sow = found.setdefault(row.id, {"id": row.id, "client_id": row.client_id, "title": row.title, "signed": None, "since": None, "included": None})
        sow["current"] = row
        if row.signed_at:
            sow["signed"], sow["included"] = row, commercial.rounds_of(row.scope)
            if sow["included"] is not None and not sow["since"]:
                sow["since"] = as_utc(row.signed_at)
    return found


def documents(run, tenant_id, only=None, extra=()):
    """The documents a customer returned at least once, those that wait before the others, then the last returned first, and the agreements about rounds. `run` executes a statement,
    `extra` holds a note that is being written."""
    sows, c = statements(run, tenant_id), KnowledgeCommand
    if not any(sow["since"] for sow in sows.values()):
        return [], []
    notes = [*run(select(c.result).where(c.tenant_id == tenant_id, c.operation.in_((REASON, CHOICE)))).scalars(), *extra]
    notes.sort(key=lambda note: note["sequence"])
    orders = {note.get("order_id") for note in notes}
    agreements = [sow for sow in sows.values() if sow["included"] is not None and sow["id"] not in orders]
    r, e, versions = ClientReview, ReviewEntry, {}
    stmt = (select(r.id, r.deliverable_id, r.client_id, r.version, r.digest, r.title, Deliverable.status, e.id.label("entry_id"), e.kind, e.note, e.created_at)
            .join(Deliverable, Deliverable.id == r.deliverable_id).outerjoin(e, and_(e.review_id == r.id, e.kind != "comment"))
            .where(r.tenant_id == tenant_id, r.client_id.in_({sow["client_id"] for sow in agreements})).order_by(r.version))
    for row in run(stmt if only is None else stmt.where(r.deliverable_id == only)):
        versions.setdefault(row.deliverable_id, []).append(row)
    found = [counted(rows, [n for n in notes if n["deliverable_id"] == did], sows, [s for s in agreements if s["client_id"] == rows[0].client_id])
             for did, rows in versions.items() if any(row.kind in REQUESTS for row in rows)]
    return sorted(found, key=lambda item: (any(held(x) for x in item["lines"]), item["lines"][-1]["at"]), reverse=True), agreements


def held(line):
    """The round of this request may not start yet."""
    return not line["started"] and line["state"] in HOLDS


def counted(rows, notes, sows, agreements):
    """One document. Versions with the same text belong to one round: until the text changes, a further request opens no second one, and an
    approval of that text ends the request."""
    reasons, choices = ({n["request_id"]: n for n in notes if n["kind"] == kind} for kind in (REASON, CHOICE))
    placed = max(reasons.values(), key=lambda n: n["sequence"], default=None)  # the last reason says which agreement the document is under
    sow = sows[placed["sow_id"]] if placed and placed["sow_id"] else None
    included, since = (sow["included"], sow["since"]) if sow else (None, None if placed else min(s["since"] for s in agreements))
    blocks, lines, used, last = [], [], 0, rows[-1]
    for row in rows:
        if not blocks or blocks[-1][-1].digest != row.digest or blocks[-1][-1].kind == "approved":
            blocks.append([])
        blocks[-1].append(row)
    for block in blocks:
        started, opened = block is not blocks[-1] or last.status != "shared", False
        for row in (row for row in block if row.kind in REQUESTS):
            reason, choice = reasons.get(row.entry_id), choices.get(row.entry_id)
            order = sows[choice["order_id"]] if choice and choice["order_id"] else None
            position = price = None
            if placed and not sow:
                state = "outside"
            elif as_utc(row.created_at) < since:
                state = "before_agreement"
            elif block[-1].kind == "approved":
                state = "withdrawn"
            elif not reason:
                state = "needs_reason"
            elif reason["reason"] == "our_mistake":
                state = "our_mistake"
            elif opened:
                state = "same_round"
            else:
                opened, used = True, used + 1
                position = used
                if included is None or used <= included:
                    state = "included"
                elif choice and choice["choice"] == "free":
                    state = "free"
                elif order and order["current"].price_minor:  # an offer that was taken back stands at zero
                    state, price = ("priced", order["signed"]) if order["signed"] else ("waiting_customer", order["current"])
                else:
                    state = "needs_choice"
            lines.append({"id": row.entry_id, "review_id": row.id, "version": row.version, "digest": row.digest, "request": row.note, "at": stamp(row.created_at),
                          "started": started, "state": state, "state_text": STATES[state], "position": position, "reason": reason and reason["reason"],
                          "note": reason and reason["note"], "order_id": order and order["id"], "price_minor": price and price.price_minor,
                          "currency": price and price.currency, "order_revision": price and price.revision, "order_digest": price and price.digest})
    return {"deliverable_id": last.deliverable_id, "client_id": last.client_id, "title": last.title, "sequence": len(notes), "sow_id": sow and sow["id"],
            "sow_title": sow and sow["title"], "outside": bool(placed and not sow), "included": included, "used": used, "lines": lines,
            "orders": sorted({n["order_id"] for n in notes if n.get("order_id")})}


def short(text, size=90):
    text = " ".join(text.split())
    return text if len(text) <= size else text[:size - 1] + "…"


def told(item, leave_out=None, most=12):
    """The count as the customer reads it: one row per request, the last ones when there are many."""
    rows = [f"- Bản {x['version']}, khách yêu cầu «{short(x['request'])}»: {x['state_text']}" + (f" (vòng {x['position']})" if x["position"] else "")
            + (f". Lý do: {short(x['note'])}" if x["note"] else "") for x in item["lines"] if x["id"] != leave_out]
    return "\n".join([f"- {len(rows) - most} yêu cầu trước đó: xem ở các bản đã gửi"] * (len(rows) > most) + rows[-most:])


def charges(db, tenant_id, client_id=None):
    """The rounds to bill: beyond the number, not free, price signed by the customer."""
    return charged(documents(db.execute, tenant_id)[0], client_id)


def charged(items, client_id=None):
    keep = ("order_id", "order_revision", "order_digest", "price_minor", "currency", "position", "version", "digest")
    return [{"request_id": x["id"], "deliverable_id": item["deliverable_id"], "client_id": item["client_id"], "sow_id": item["sow_id"], **{k: x[k] for k in keep}}
            for item in items if client_id in (None, item["client_id"]) for x in item["lines"] if x["state"] == "priced"]


@event.listens_for(Deliverable, "before_update")
def hold_round(_mapper, connection, doc):
    """Every way of saving a new text of a document raises qa_revision, so this is where a round starts."""
    if not inspect(doc).attrs.qa_revision.history.has_changes():
        return
    r, e = ClientReview, ReviewEntry
    if connection.execute(select(e.id).join(r, r.id == e.review_id).where(r.deliverable_id == doc.id, e.kind.in_(REQUESTS)).limit(1)).first() is None:
        return
    for item in documents(connection.execute, doc.tenant_id, doc.id)[0]:
        for line in item["lines"]:
            if held(line):
                raise HTTPException(409, HOLDS[line["state"]])


@event.listens_for(ClientReview, "after_insert")
def tell_customer(_mapper, connection, review):
    """The next version carries the count to the customer, who cannot read the notes of the agency."""
    for item in documents(connection.execute, review.tenant_id, review.deliverable_id)[0]:
        if item["included"] is not None:
            head = f"Vòng sửa của tài liệu này: đã đếm {item['used']} vòng, hợp đồng «{item['sow_title']}» gồm {item['included']} vòng."
            connection.execute(ReviewEntry.__table__.insert().values(
                id=new_id(), tenant_id=review.tenant_id, review_id=review.id, digest=review.digest, actor_id=review.requested_by, kind="comment",
                note=head + "\n" + told(item), request_key="rounds:" + review.id, created_at=utcnow()))


@router.get("")
def read_rounds(tenant_id: str, client_id: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if require_tenant(db, user, tenant_id).role == "client_viewer":
        raise not_found()
    if client_id and not db.scalar(select(Client.id).filter_by(tenant_id=tenant_id, id=client_id)):
        raise not_found()
    items, agreements = documents(db.execute, tenant_id)
    items = [item for item in items if client_id in (None, item["client_id"]) and any(x["state"] != "before_agreement" for x in item["lines"])]
    return {"items": items[:PAGE], "more": len(items) > PAGE, "charges": charged(items),
            "agreements": [{"id": s["id"], "client_id": s["client_id"], "title": s["title"], "included": s["included"], "revision": s["signed"].revision,
                            "digest": s["signed"].digest, "currency": s["signed"].currency, "unsigned_change": s["current"].revision != s["signed"].revision}
                           for s in agreements if client_id in (None, s["client_id"])]}


def write(db, user, tenant_id, request_id, body, kind, decide):
    """Both notes: the document is locked, the screen must show the current count, and offers that no longer hold are taken back."""
    member = require_tenant(db, user, tenant_id, "editor")
    review = db.scalar(select(ClientReview).join(ReviewEntry, ReviewEntry.review_id == ClientReview.id)
                       .where(ClientReview.tenant_id == tenant_id, ReviewEntry.id == request_id, ReviewEntry.kind.in_(REQUESTS)))
    if review is None:
        raise not_found()
    did, client_id = review.deliverable_id, review.client_id
    working_copy(db, tenant_id, did)
    store = Store(db, user, tenant_id, client_id, review.brand_id, write=True)

    def make(at):
        items, agreements = documents(db.execute, tenant_id, did)
        if not items:
            conflict("No statement of work signed by this customer states a number of revision rounds")
        item, line = items[0], next(x for x in items[0]["lines"] if x["id"] == request_id)
        if (body.digest, body.sequence) != (line["digest"], item["sequence"]):
            conflict("The count of this document changed. Read it again")
        note = {"kind": kind, "deliverable_id": did, "request_id": request_id, "digest": line["digest"], "sequence": item["sequence"] + 1, "by": store.actor,
                "at": stamp(at), **decide(store, member, item, line, [s for s in agreements if s["client_id"] == client_id])}
        after = documents(db.execute, tenant_id, did, [note])[0][0]
        standing = {x["order_id"] for x in after["lines"] if x["state"] in ("waiting_customer", "priced")}
        for order_id in set(after["orders"]) - standing:
            order = commercial.fetch(db, member, order_id, lock=True)
            now = commercial.revision_of(db, order, order.current_revision)
            if now.price_minor:
                if not store.approver:
                    raise HTTPException(403, "An approver takes back a price that was offered to the customer")
                commercial.add_revision(db, member, user, order, 0, now.currency, now.scope, "Vòng sửa này không còn tính tiền.")
        return note, "internal", None
    return store.command(kind, body, make, target=request_id)


@router.post("/{request_id}/reason")
def record_reason(tenant_id: str, request_id: str, body: Reason, user: User = Depends(current_user), db: Session = Depends(get_db)):
    def decide(store, member, item, line, agreements):
        sow = next((s for s in agreements if s["id"] == body.sow_id), None)
        if body.sow_id and not sow:
            raise not_found()
        if line["state"] in ("before_agreement", "withdrawn"):
            conflict("This request is not counted")
        if line["started"] and line["reason"] == "our_mistake" and body.reason == "new_wish":
            conflict("This round has started as our own mistake")
        moved = body.sow_id != item["sow_id"] if item["sow_id"] or item["outside"] else sow is None
        if moved and not store.approver:
            raise HTTPException(403, "An approver says that a document is under another agreement, or under none")
        return {"reason": body.reason, "note": body.note, "sow_id": body.sow_id,
                "agreement": sow and {"revision": sow["signed"].revision, "digest": sow["signed"].digest, "included": sow["included"]}}
    return write(db, user, tenant_id, request_id, body, REASON, decide)


@router.post("/{request_id}/choice")
def choose(tenant_id: str, request_id: str, body: Choice, user: User = Depends(current_user), db: Session = Depends(get_db)):
    def decide(store, member, item, line, agreements):
        if not store.approver:
            raise HTTPException(403, "An approver decides on a round beyond the agreed number")
        if line["state"] not in ("needs_choice", "free", "waiting_customer", "priced"):
            conflict("This request is not beyond the agreed number of revision rounds")
        made = {"choice": body.choice, "position": line["position"], "included": item["included"], "sow_id": item["sow_id"], "order_id": None}
        if body.choice == "free":
            return made
        if line["started"]:
            conflict("This round has started, so it is not priced any more")
        if line["state"] in ("waiting_customer", "priced"):
            conflict("A price was offered already. Change it in the statement of work that carries it")
        signed = next(s for s in agreements if s["id"] == item["sow_id"])["signed"]
        minor, currency = commercial.minor_units(body.price_amount), signed.currency
        # Six rows at most: the text stays within the 4000 characters a statement of work takes when its price is changed.
        scope = (f"Một vòng sửa thêm cho tài liệu «{item['title']}», sau bản {line['version']} (mã bản {line['digest']}).\n"
                 f"Hợp đồng «{item['sow_title']}», bản {signed.revision}, đã gồm {item['included']} vòng sửa cho mỗi tài liệu. Đây là vòng thứ {line['position']}.\n"
                 f"Khách yêu cầu: «{short(line['request'], 600)}»\nVì sao là yêu cầu mới: {short(line['note'], 400)}\nCác yêu cầu khác đã đếm:\n{told(item, request_id, 6) or '- không có'}")
        key = f"{commercial.ROUND_KEY}{request_id}:{item['sequence']}"
        order = commercial.add_document(db, member, user, item["client_id"], f"Vòng sửa thêm: {item['title']}"[:160], key,
                                        sha256("\n".join([key, str(minor), currency, scope]).encode()).hexdigest(), minor, currency, scope)
        return made | {"order_id": order.id, "price_minor": minor, "currency": currency}
    return write(db, user, tenant_id, request_id, body, CHOICE, decide)

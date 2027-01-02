"""Lead desk (WF-01): forms of one person become one lead, and the lead leads to a signed statement of work and to onboarding.

Forms are put together by a telephone number or a mail address, never by a name, and only inside one customer of one agency. A person can
take a form out again or put it with another lead. A form, its consents and every decision are append-only records of the journal; the
leads are worked out from them at every read, so nothing is merged or lost. What a person typed about themselves lies outside the journal
(lead_contacts) and can be erased there: every desk reads a masked copy. Whether the scope is signed is asked from the statement of work itself, so a new price ends it."""
import hmac
import re
import unicodedata
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import AfterValidator, BeforeValidator, EmailStr, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import commercial, contact_guard, intake_places, lead_contacts, redaction
from .claim_desk import no_cache
from .commercial_models import SowDocument
from .contact_sequences import Digest, Moment
from .database import get_db
from .input_rules import Day, Offset
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import Store, canonical, conflict, digest, missing, parse_time, stamp
from .models import Brand, new_id
from .security import current_user, require_tenant
from .session_keys import key as secret
from .text_hygiene import IGNORABLE
from .text_search import exact, plain

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/leads", tags=["Leads"])
FORM, PLACE, SCOPE, ONBOARD, WITHDRAW = OPS = ("lead_form", "lead_place", "lead_scope", "lead_onboarding", "lead_withdraw")
HIDDEN = "•••"
LIMITS = ["Synthetic people only; nobody is written to or called from here.",
          "Forms are put together by telephone number or mail address, never by name; a person can take them apart."]


def _seen(value):
    """The characters a person sees: no hidden ones, full-width digits as ordinary digits."""
    return "".join(c for c in unicodedata.normalize("NFKC", IGNORABLE.sub("", value)) if unicodedata.category(c) != "Cf").strip()


def phone_key(value):
    """One form of a number however it is written: 0900 000 678, +84 (0) 900.000.678 and 84900000678 are +84900000678."""
    number = re.sub(r"[\s().\-/\u2010-\u2015]", "", _seen(value))
    number = "+" + number[2:] if number.startswith("00") else number
    local = re.fullmatch(r"(?:\+840?|0)([1-9]\d{8,9})|84([1-9]\d{8,9})|([35789]\d{8})", number, re.ASCII)
    if local:
        return "+84" + next(filter(None, local.groups()))
    if number.startswith("+84") or not re.fullmatch(r"\+[1-9]\d{7,14}", number, re.ASCII):
        raise ValueError("Write the whole telephone number, starting with 0 or +84")
    return number


def mail_key(value):
    return _seen(value).casefold()


_MONTH = r"(?:0?[1-9]|1[0-2])"
_DAY = "(?:" + "|".join(rf"(?:0?[1-9]|[12]\d|3[01]){sep}{_MONTH}{sep}(?:19|20)\d\d" for sep in ("/", r"\.", "-")) + r")(?:,? \d{1,2}[:h]\d\d)?"
_AMOUNT = "(?:" + "|".join(rf"[1-9]\d{{0,2}}(?:{sep}\d{{3}})+" for sep in (r"\.", ",", " ")) + ")"
_TO = r" ?[-\u2013] ?"
NOT_A_PHONE = re.compile(rf"(?<![\d/.,+-])(?:(?:{_DAY}(?:{_TO}{_DAY})?|{_MONTH}/20\d\d(?:{_TO}{_MONTH}/20\d\d)?)(?![\d/.-]*\d)"
                         rf"|{_AMOUNT}(?:{_TO}{_AMOUNT})? ?(?:đồng|vnđ|vnd|đ|₫)(?!\w))", re.I)


def _open_text(value):
    visible = _seen(value)
    # Forms, places and audit reasons are visible to staff. Match phone_key's local
    # nine-digit spelling and slash separators too, without rejecting ordinary dates.
    # A day with its hour and an amount of money are no telephone number.
    compact = re.sub(r"[\s().\-/\u2010-\u2015]|(?<=\d)[,_\u00b7](?=\d)|(?<=\d{3}):(?=\d{3})", "", NOT_A_PHONE.sub("|", visible))
    phone = re.search(r"(?<!\d)(?:[35789]\d{8}|0\d{9,16}|84\d{9,10}|\+\d{8,15})(?!\d)", compact)
    if not visible or phone or redaction.mask(visible) != visible:
        raise ValueError("Everybody at the agency reads this field; leave telephone numbers, addresses and link parameters out")
    return value


def _number(value):
    phone_key(value)
    return value


Line = Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$")]
Open = Annotated[Line, AfterValidator(_open_text)]
Whole = Annotated[int, Field(strict=True, ge=1)]
Mail = Annotated[EmailStr, BeforeValidator(lambda v: _seen(v) if isinstance(v, str) else v)]


Purpose = Literal["quote_request", "appointment_request", "newsletter", "offers", "service_follow_up"]


class Consent(Input):
    purpose: Purpose
    wording: Open
    valid_until: Moment | None = Field(default=None, exclude_if=lambda value: value is None)


class Form(Input):
    key: Key
    synthetic: Literal[True]
    brand_id: Ref
    form: Open
    page: Open
    received_at: Moment
    name: Line
    phone: Annotated[str, Field(max_length=60), AfterValidator(_number)] | None
    email: Mail | None
    need: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"^[^\x00-\x08\x0b-\x1f\x7f]+$")]
    consents: Annotated[list[Consent], Field(max_length=5)]
    place_id: Ref | None = None
    source_code: intake_places.Carried | None = None
    keep_until: Day | None = None  # the last day the contact is wanted; after it the desk reminds, and a person decides

    @model_validator(mode="after")
    def usable(self):
        if not self.phone and not self.email:
            raise ValueError("A form needs a telephone number or a mail address")
        if len({c.purpose for c in self.consents}) != len(self.consents):
            raise ValueError("A form names each purpose once")
        if any(c.valid_until and parse_time(c.valid_until) <= parse_time(self.received_at) for c in self.consents):
            raise ValueError("Consent must expire after receipt")
        if self.keep_until and self.keep_until.isoformat() < intake_places.day_of(parse_time(self.received_at)):
            raise ValueError("A contact is kept at least until the day it arrived")
        return self


class Change(Input):
    key: Key
    expected_revision: Whole


class ContactAction(Change):
    form_id: Ref
    channel: Literal["phone", "email"]
    action: Literal["view", "prepare", "block", "lift", "result"]
    reason: Open
    purpose: Purpose | None = None
    call_id: Ref | None = None
    block_id: Ref | None = None
    outcome: Literal["reached", "no_answer", "do_not_call", "reschedule"] | None = None

    @model_validator(mode="after")
    def required_fields(self):
        if self.action in ("prepare", "result") and self.channel != "phone":
            raise ValueError("A call needs a telephone")
        fields = {"purpose", "call_id", "block_id", "outcome"}
        expected = {"block": set(), "lift": {"block_id", "purpose"}, "result": {"call_id", "outcome"}}
        if {name for name in fields if getattr(self, name) is not None} != expected.get(self.action, {"purpose"}):
            raise ValueError("Supply just the fields of this contact action")
        return self


class Withdrawal(Change):
    form_id: Ref
    purpose: Purpose


class ErasureRequest(Change):
    scope: Literal["forms", "person"]  # the named forms, or everything the card still holds about the person
    form_ids: Annotated[list[Ref], Field(min_length=1, max_length=100)]
    reason: Open

    @model_validator(mode="after")
    def once(self):
        if len(set(self.form_ids)) != len(self.form_ids):
            raise ValueError("Name each form once")
        return self


class ErasureDecision(Input):
    expected_revision: Whole
    decision: Literal["approve", "reject", "withdraw"]


class Placement(Change):
    expected_target_revision: Whole | None = None
    form_id: Ref
    to_lead: Ref | None  # None: another person, who gets a lead of their own; the lead itself: a form that waited stays here
    reason: Open


class Scope(Change):
    sow_id: Ref | None  # None: linked by mistake, so another lead can take it


class Onboarding(Change):
    brand_id: Ref
    sow_revision: Whole
    sow_digest: Digest


class Desk(Store):
    """The journal of one customer across its brands; a write also holds the customer, because two brands may get a form at once."""

    def __init__(self, db, user, tenant_id, client_id, brand_id=None, *, write=False):
        require_tenant(db, user, tenant_id)
        brand_id = brand_id or db.scalar(select(Brand.id).filter_by(tenant_id=tenant_id, client_id=client_id).order_by(Brand.id).limit(1))
        super().__init__(db, user, tenant_id, client_id, brand_id, write=write)
        if write and self.postgres:
            db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:held,145))"), {"held": f"leads:{tenant_id}:{client_id}"})

    def query(self, table):
        rows = select(table).where(table.tenant_id == self.scope["tenant_id"], table.client_id == self.scope["client_id"])
        return rows if self.approver else rows.where(table.visibility != "restricted")

    def keyed(self, *parts):
        """The same contact gives another digest at another agency or customer, and none can be guessed without the key."""
        message = canonical(["lead-desk/1", self.scope["tenant_id"], self.scope["client_id"], *parts])
        return hmac.new(secret("AMC_QUOTA_KEY"), message.encode(), "sha256").hexdigest()

    def sow(self, sow_id, lock=False):
        found = select(SowDocument).filter_by(tenant_id=self.scope["tenant_id"], client_id=self.scope["client_id"], id=sow_id)
        row = self.db.scalar(found.with_for_update() if lock and self.postgres else found)
        if not row:
            missing()
        return commercial.view(self.db, row)

    def sows(self, leads):
        """The statements of work these leads are linked to, by id; one that cannot be read answers as it does for a single lead."""
        linked = {lead["sow_id"] for lead in leads if lead["sow_id"]}
        rows = self.db.scalars(select(SowDocument).where(SowDocument.tenant_id == self.scope["tenant_id"], SowDocument.client_id == self.scope["client_id"],
                                                         SowDocument.id.in_(linked))).all() if linked else []
        if len(rows) != len(linked):
            missing()
        return {row["id"]: row for row in commercial.views(self.db, rows)}

    def change(self, operation, lead_id, body, make):
        """One decision about a lead as it was read; `make` gets the leads and the lead and returns what the journal keeps."""
        def write(at):
            leads, count = _leads(self)
            lead = leads.get(lead_id) or missing()
            if lead["revision"] != body.expected_revision:
                conflict("The lead changed since it was read; reload it")
            return {"n": count + 1, "lead_id": lead_id, "by": self.actor, "at": stamp(at), **make(leads, lead)}, "internal", None
        # Older placement receipts include to_lead=null on splits, but predate the target revision.
        inputs = None
        if operation == PLACE and body.expected_target_revision is None:
            inputs = body.model_dump(mode="json", exclude={"expected_target_revision"})
        return _public(self.command(operation, body, write, target=lead_id, fingerprint_input=inputs))


def _public(row):
    return {k: v for k, v in row.items() if k not in ("match", "request_key", "n")}


def _leads(s):
    """Every lead with its forms, worked out from the journal in the order it was written (`n`, never the clock)."""
    events = [(row.operation, row.result) for row in s.db.scalars(s.query(Record).where(Record.operation.in_(OPS)))]
    leads, forms, withdrawn = {}, {}, {}
    for operation, event in sorted(events, key=lambda e: e[1]["n"]):
        lead = leads.setdefault(event["lead_id"], {"id": event["lead_id"], "forms": [], "placements": [], "sow_id": None, "onboarding": None})
        lead["revision"] = event["n"]
        if operation == FORM:
            forms[event["form_id"]] = event
            lead["forms"].append(event)
        elif operation == WITHDRAW:
            withdrawn.setdefault(event["form_id"], {})[event["purpose"]] = event
        elif operation == SCOPE:
            lead["sow_id"] = event["sow_id"]
        elif operation == ONBOARD:
            lead["onboarding"] = event
        else:
            # A person decided: what the desk guessed about this form no longer counts.
            form, move = {**forms[event["form_id"]], "placement": event["n"], "candidates": [], "matched_on": [], "differs_on": []}, _public(event)
            target = leads.setdefault(event["to_lead"], {**lead, "id": event["to_lead"], "forms": [], "placements": [], "sow_id": None, "onboarding": None})
            lead["forms"] = [f for f in lead["forms"] if f["form_id"] != event["form_id"]]
            target["forms"] = sorted([*target["forms"], form], key=lambda f: f["n"])
            target["revision"] = event["n"]
            for touched in {lead["id"]: lead, target["id"]: target}.values():
                touched["placements"] = [*touched["placements"], move]
    # Project withdrawals only after all placements. A move must not resurrect a grant
    # by reading the immutable original form, or revoke a different person's purpose.
    for lead in leads.values():
        lead["forms"] = [{**f, "withdrawn": withdrawn.get(f["form_id"], {})} for f in lead["forms"]]
    return {k: lead for k, lead in leads.items() if lead["forms"]}, len(events)


def _place(leads, match):
    """The lead that shares most contact details with a form. Two leads that share equally many are left to a person."""
    shared = {}
    for lead in leads.values():
        if kinds := [k for k, v in match.items() if any(f["match"].get(k) == v for f in lead["forms"])]:
            shared[lead["id"]] = kinds
    best = [k for k, kinds in shared.items() if len(kinds) == max(map(len, shared.values()))]
    if len(best) != 1:
        return None, [], [], sorted(best)
    others = [k for k in match if k not in shared[best[0]] and any(k in f["match"] for f in leads[best[0]]["forms"])]
    return best[0], shared[best[0]], others, []


def _masked(body):
    """The copy for staff without the right. The name is hidden in any case and also without its accents, but «mái» stays when the name is Mai."""
    need = redaction.mask(_seen(body.need)).replace(redaction.HIDDEN, HIDDEN)
    if body.phone:  # also without the 0 in front, which nobody would take for a number elsewhere
        need = re.sub(r"\D{0,3}".join(phone_key(body.phone)[-9:]), HIDDEN, need)
    name = {form(word) for word in re.findall(r"\w\w+", _seen(body.name)) for form in (exact, plain)}
    need = re.sub(r"\w+", lambda word: HIDDEN if exact(word[0]) in name else word[0], need)
    return {"masked": True, "name": " ".join(w[0].upper() + "." for w in body.name.split()), "phone": f"{HIDDEN} {phone_key(body.phone)[-3:]}" if body.phone else None,
            "email": f"{body.email[0]}{HIDDEN}@{HIDDEN}" if body.email else None, "need": need}


def _current_candidates(form, leads):
    # Only recheck the original suggestions. A new form with a shared phone must
    # never silently resolve an earlier ambiguity or make two waiting forms point at each other.
    return [key for key in form["candidates"] if key in leads and any(
        f["match"].get(kind) == value for f in leads[key]["forms"] for kind, value in form["match"].items())]


def _show(s, leads, chosen, book=None):
    """The chain of each lead as one record: forms, consents, statement of work and onboarding as they stand now."""
    history, at = contact_guard.History(s), s.now()
    book = (book or lead_contacts.Book(s)).read(chosen)
    shown, sows, moved = [], s.sows(chosen), intake_places.moves(s)
    for lead in chosen:
        scope, opened, state = None, lead["onboarding"], "new"
        if lead["sow_id"]:
            sow = sows[lead["sow_id"]]
            now, state = sow["revisions"][-1], "signed" if sow["effective"] else "signoff_needed"
            scope = {"sow_id": sow["id"], "title": sow["title"], "signed": sow["effective"], "signed_before": any(r["signed_by"] for r in sow["revisions"][:-1]),
                     **{k: now[k] for k in ("revision", "digest", "scope", "price_amount", "currency", "signed_by", "signed_at")}}
            if opened:
                same = (opened["sow_id"], opened["sow_revision"], opened["sow_digest"]) == (sow["id"], now["revision"], now["digest"])
                stands = "signoff_needed" if not sow["effective"] else "in_force" if same else "terms_changed"
                opened, state = {**_public(opened), "state": stands}, {"in_force": "onboarding", "terms_changed": "confirm_onboarding"}.get(stands, state)
        forms = [{"id": f["form_id"], **{k: f[k] for k in ("brand_id", "form", "page", "received_at", "matched_on", "differs_on", "by")},
                  **dict(zip(("contact", "erasure"), book.show(f))), "guard": history.summary(f, s.actor, at), "candidates": _current_candidates(f, leads),
                  **intake_places.now_at(f, moved=moved.get(("form", None, f["form_id"]), ())),
                  "place_moves": [{k: m[k] for k in ("from", "to", "reason", "by", "at")} for m in moved.get(("form", None, f["form_id"]), ())]} for f in lead["forms"]]
        consents, withdrawals = [], []
        for form in lead["forms"]:
            origin = {k: form[k] for k in ("form_id", "form", "page", "brand_id", "received_at")}
            for consent in form["consents"]:
                event = form["withdrawn"].get(consent["purpose"])
                if event:
                    withdrawals.append({**origin, **consent, "at": event["at"], "by": event["by"]})
                elif not consent.get("valid_until") or parse_time(consent["valid_until"]) > at:
                    consents.append({**origin, **consent})
        shown.append({"id": lead["id"], "revision": lead["revision"], "state": state, "forms": forms, "placements": lead["placements"],
                      "consents": consents, "withdrawals": withdrawals, "erasures": book.of(lead),
                      "candidates": sorted({c for f in forms for c in f["candidates"]}), "scope": scope, "onboarding": opened})
    return shown


def onboarding_for(db, user, tenant_id, client_id, brand_id):
    """For the next step (brand kit, WF-02): the newest onboarding of this brand whose signed scope still holds, or None."""
    s = Desk(db, user, tenant_id, client_id, brand_id)
    leads, _ = _leads(s)
    newest = sorted((lead for lead in leads.values() if (lead["onboarding"] or {}).get("brand_id") == brand_id), key=lambda lead: -lead["onboarding"]["n"])
    return next((row["onboarding"] for row in _show(s, leads, newest) if row["onboarding"]["state"] == "in_force"), None)


def reader(tenant_id: str, client_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return Desk(db, user, tenant_id, client_id)


def writer(tenant_id: str, client_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return Desk(db, user, tenant_id, client_id, write=True)


@router.get("")
def listed(s=Depends(reader), limit: Annotated[int, Query(ge=1, le=100)] = 50, offset: Offset = 0, only: Literal["erasure"] | None = None):
    """`only=erasure`: the cards with a request that waits or a contact past its day. The machine reminds; it erases nothing by itself."""
    leads, _ = _leads(s)
    book = lead_contacts.Book(s)
    newest = sorted((lead for lead in leads.values() if not only or book.needs_a_look(lead)), key=lambda lead: -lead["revision"])
    return {"synthetic": True, "limits": LIMITS, "total": len(newest), "leads": _show(s, leads, newest[offset:offset + limit], book),
            "erasure": {"waiting": len({q["id"] for q in book.waiting.values()}), "overdue": len(book.overdue - set(book.waiting)),
                        "administrators": [row["id"] for row in lead_contacts.administrators(s)]}}


@router.get("/{lead_id}")
def one(lead_id: str, s=Depends(reader)):
    leads, _ = _leads(s)
    return _show(s, leads, [leads.get(lead_id) or missing()])[0]


@router.post("/{lead_id}/contact", dependencies=[Depends(no_cache)])
def contact(lead_id: str, body: ContactAction, s=Depends(writer)):
    return contact_guard.decide(s, lead_id, body, _leads)


@router.post("/{lead_id}/erasures", status_code=201, dependencies=[Depends(no_cache)])
def ask_erasure(lead_id: str, body: ErasureRequest, s=Depends(writer)):
    return lead_contacts.ask(s, lead_id, body, _leads)


@router.post("/{lead_id}/erasures/{request_id}/decisions", dependencies=[Depends(no_cache)])
def decide_erasure(lead_id: str, request_id: str, body: ErasureDecision, s=Depends(writer)):
    return lead_contacts.decide(s, lead_id, request_id, body, _leads)


@router.post("/forms", status_code=201)
def record(tenant_id: str, client_id: str, body: Form, user=Depends(current_user), db: Session = Depends(get_db)):
    s = Desk(db, user, tenant_id, client_id, body.brand_id, write=True)
    if not s.approver:  # only an approver may write a contact
        missing()
    masked = None

    def make(at):
        nonlocal masked
        if parse_time(body.received_at) > at:
            conflict("A form cannot arrive in the future")
        leads, count = _leads(s)
        request = s.keyed("request", body.key)
        if any(f["request_key"] == request for lead in leads.values() for f in lead["forms"]):
            conflict("This request is already recorded for this customer")
        where = intake_places.named(s, body, parse_time(body.received_at))
        match = {k: s.keyed(k, v) for k, v in (("phone", body.phone and phone_key(body.phone)), ("email", body.email and mail_key(body.email))) if v}
        lead_id, matched, differs, candidates = _place(leads, match)
        form_id, masked = new_id(), _masked(body)
        lead_contacts.save(s, form_id, body, masked, at)
        return {"n": count + 1, "form_id": form_id, "lead_id": lead_id or new_id(), "joined": bool(lead_id), "matched_on": sorted(matched), "differs_on": differs,
                "candidates": candidates, "match": match, "request_key": request, "by": s.actor, "at": stamp(at), **where,
                **body.model_dump(include={"brand_id", "form", "page", "received_at", "consents"})}, "internal", None
    done = s.command(FORM, body, make, fingerprint_input=s.keyed("form", {k: v for k, v in body.model_dump(mode="json").items()
                                                                         if v is not None or k not in ("place_id", "source_code", "keep_until")}))
    return {**_public(done), "contact": masked or lead_contacts.Book(s).read([{"forms": [done]}]).show(done)[0]}


@router.post("/{lead_id}/withdrawals", status_code=201)
def withdraw(lead_id: str, body: Withdrawal, s=Depends(writer)):
    if not s.approver:  # authorise before replaying any receipt
        missing()

    def make(leads, lead):
        form = next((f for f in lead["forms"] if f["form_id"] == body.form_id), None)
        if not form or not any(c["purpose"] == body.purpose for c in form["consents"]):
            missing()
        if body.purpose in form["withdrawn"]:
            conflict("Consent already withdrawn for this form and purpose")
        return {"form_id": body.form_id, "purpose": body.purpose, "brand_id": form["brand_id"]}

    return s.change(WITHDRAW, lead_id, body, make)


@router.post("/{lead_id}/placements", status_code=201)
def place(lead_id: str, body: Placement, s=Depends(writer)):
    def make(leads, lead):
        form = next((f for f in lead["forms"] if f["form_id"] == body.form_id), None) or missing()
        only, target = len(lead["forms"]) == 1, body.to_lead
        if only and not target:
            if not form["candidates"]:
                conflict("This is the only form of the lead; there is nothing to separate")
            target = lead_id
        if target and target not in leads or target == lead_id and not form["candidates"]:
            missing()
        if body.expected_target_revision is not None and (not target or leads[target]["revision"] != body.expected_target_revision):
            conflict("The target changed since it was read; reload both cards")
        if target in form["candidates"] and target not in _current_candidates(form, leads) and body.expected_target_revision is None:
            conflict("The suggested contact changed since it was read; reload both cards")
        if only and target != lead_id and lead["sow_id"]:
            conflict("This lead already has a statement of work; move the forms of the other lead here instead")
        return {"form_id": body.form_id, "to_lead": target or new_id(), "reason": body.reason}
    done = s.change(PLACE, lead_id, body, make)
    return {**done, "lead_id": done["to_lead"], "from_lead": lead_id}


@router.post("/{lead_id}/scope", status_code=201)
def link(lead_id: str, body: Scope, s=Depends(writer)):
    def make(leads, lead):
        if body.sow_id:
            s.sow(body.sow_id)  # a statement of work of another customer reads as one that exists nowhere
            if any(other["sow_id"] == body.sow_id for other in leads.values()):
                conflict("This statement of work already belongs to a lead")
        elif not lead["sow_id"]:
            conflict("No statement of work is linked")
        if lead["onboarding"]:
            conflict("Onboarding is open on the linked statement of work; change its price or scope there")
        return {"sow_id": body.sow_id}
    return s.change(SCOPE, lead_id, body, make)


@router.post("/{lead_id}/onboarding", status_code=201)
def onboard(tenant_id: str, client_id: str, lead_id: str, body: Onboarding, user=Depends(current_user), db: Session = Depends(get_db)):
    s = Desk(db, user, tenant_id, client_id, body.brand_id, write=True)

    def make(leads, lead):
        if not lead["sow_id"]:
            conflict("Link the statement of work first")
        sow, before = s.sow(lead["sow_id"], lock=True), lead["onboarding"]  # held, so the price cannot change while this is written
        now, read = sow["revisions"][-1], (body.sow_revision, body.sow_digest)
        if read != (now["revision"], now["digest"]):
            conflict("The statement of work changed; read the current revision")
        if not sow["effective"]:
            conflict("The customer has not signed the current revision")
        if before and (*read, body.brand_id) == (before["sow_revision"], before["sow_digest"], before["brand_id"]):
            conflict("Onboarding is already open on these terms for this brand")
        opened = {"id": new_id(), "revision": before["revision"] + 1 if before else 1, "brand_id": body.brand_id, "sow_id": sow["id"],
                  "sow_revision": now["revision"], "sow_digest": now["digest"], "opened_by": s.actor, "opened_at": stamp(s.now())}
        return {**opened, "digest": digest(canonical({**opened, "lead_id": lead_id}))}
    return s.change(ONBOARD, lead_id, body, make)

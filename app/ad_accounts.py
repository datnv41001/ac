"""The ad accounts of a customer (WF-12): which account a paid action pays from, and who approved that account for this customer.

One approver proposes an account and a different one approves it, bound to the revision and digest of its terms. A paid action keeps a
copy of the entry it names; authorizing, previewing and executing it read the list again and stop when the entry is missing, withdrawn,
changed, in another currency than the plan, or approved for a second customer as well. Nothing here reaches an ad platform: whether an
account exists there is known only to the two people who entered and approved it."""
import re
from functools import lru_cache
from typing import Annotated, Literal
from zoneinfo import available_timezones

from fastapi import APIRouter, Depends
from pydantic import Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import text_hygiene
from .campaign_planner import campaign_store
from .database import get_db
from .knowledge_contracts import Currency, Input, Key, Name
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import Client, User
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/ad-accounts", tags=["Ad accounts"])
OP = "ad_account"
MONEY = "VND"  # the money of every plan and every action
UNREAD = "The ad account is not the one you read; reload the action and name its account digest"
TERMS = ("id", "platform", "number", "name", "currency", "time_zone", "customer", "revision")
# Google Ads shows ten digits with hyphens and its API takes them without; Meta writes act_ before the number.
GOOGLE, OTHER = r"[0-9]{10}", r"[1-9][0-9]{4,19}"


@lru_cache
def zones():
    return frozenset(name for name in available_timezones() if "/" in name or name == "UTC")


class Account(Input):
    key: Key
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    platform: Literal["google_ads", "meta_ads", "tiktok_ads", "zalo_ads"]
    number: Annotated[str, Field(min_length=1, max_length=40)]
    name: Name
    currency: Currency
    time_zone: Annotated[str, Field(max_length=64)]

    @field_validator("name")
    @classmethod
    def seen(cls, value):
        # A hidden character can turn the direction of the line, so the approver would read another currency or customer than is stored.
        if text_hygiene.hidden(value)["total"]:
            raise ValueError("The name holds a hidden character; type it again")
        return value

    @field_validator("time_zone")
    @classmethod
    def known(cls, value):
        if value not in zones():
            raise ValueError("Name the time zone as in Asia/Ho_Chi_Minh")
        return value

    @model_validator(mode="after")
    def one_spelling(self):
        plain = re.sub(r"[ -]", "", self.number)
        if self.platform == "meta_ads":
            plain = plain.removeprefix("act_")
        if not re.fullmatch(GOOGLE if self.platform == "google_ads" else OTHER, plain):
            raise ValueError("This is not an account number of this platform")
        self.number = plain
        return self


class Decision(Input):
    key: Key
    decision: Literal["approve", "withdraw"]
    digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


def _books(store):
    """{(client, brand): {account id: its entries by revision, and its decisions by digest}} of the agency."""
    books = {}
    for row in store.db.scalars(select(Record).where(Record.tenant_id == store.scope["tenant_id"], Record.operation == OP)):
        said = row.result
        held = books.setdefault((row.client_id, row.brand_id), {}).setdefault(said["id"], {"entries": {}, "approve": {}, "withdraw": {}})
        if said["step"] == "propose":
            held["entries"][said["revision"]] = {k: v for k, v in said.items() if k != "step"}
        else:
            held[said["step"]][said["digest"]] = {"by": said["by"], "at": said["at"]}
    return books


def _own(store, books):
    return books.get((store.scope["client_id"], store.scope["brand_id"]), {})


def _current(held):
    """The newest approved entry, also when it was withdrawn: an older one never comes back by itself."""
    return max((e for e in held["entries"].values() if e["digest"] in held["approve"]), key=lambda e: e["revision"], default=None)


def _latest(held):
    return max(held["entries"].values(), key=lambda e: e["revision"])


def held_elsewhere(store, books, ident):
    """Another customer of the agency has this account approved."""
    for (client, _), book in books.items():
        entry = _current(book[ident]) if client != store.scope["client_id"] and ident in book else None
        if entry and entry["digest"] not in book[ident]["withdraw"]:
            return True
    return False


def _only_here(store, books, ident):
    if held_elsewhere(store, books, ident):
        conflict("This ad account is approved for another customer; withdraw it there first")


def bind(store, ref, books=None):
    """The entry an action may name now, as the action keeps it."""
    books = _books(store) if books is None else books
    held = _own(store, books).get(ref["account_id"])
    entry = _current(held) if held else None
    if not entry:
        conflict("This ad account is not on the approved list of this customer")
    if entry["digest"] in held["withdraw"]:
        conflict("The ad account was withdrawn; name another approved account")
    if entry["digest"] != ref["digest"]:
        conflict("The ad account changed; read it again and name it again")
    if entry["currency"] != MONEY:
        conflict("The ad account pays in another currency than the plan")
    _only_here(store, books, entry["id"])
    return {"account_id": entry["id"], "digest": entry["digest"], **{k: entry[k] for k in TERMS if k != "id"}}


def require(store, action, inspect=None):
    """The account of a paid action, still in force; else the action stops here, before it reserves, shows or writes anything.
    `inspect` (action_outlook.Inspection) asks for a whole screen, which reads the list once."""
    if not action.get("ad_account"):
        conflict("Name the ad account of this action first")
    return bind(store, action["ad_account"], inspect.once(("ad_accounts",), lambda: _books(store)) if inspect else None)


def name(store, row, ref):
    """The action pays from this account; the authorization given for another one, or for none, does not carry over."""
    if row["state"] not in {"scheduled", "authorized", "failed"}:
        conflict("Only pending sandbox work can change its ad account")
    kept = {k: v for k, v in row.items() if k != "spend_lock_digest"}
    return {**kept, "ad_account": bind(store, ref), "state": "scheduled", "authorized_by": None, "authorization": None, "account_named_by": store.actor}


def require_read(cmd, row):
    """An account can change between the reading and the click: a decision names the one it read, always when it was named later."""
    read, held = cmd.account_digest, (row.get("ad_account") or {}).get("digest")
    if read != held and (read or (cmd.kind == "authorize" and row.get("account_named_by"))):
        conflict(UNREAD)


def view(store):
    """Every account of this customer with its state, the entry in force and a newer one that waits."""
    shown = []
    for ident, held in sorted(_own(store, _books(store)).items()):
        latest, current = _latest(held), _current(held)
        entry = current or latest
        by = held["approve"].get(entry["digest"], {})
        waits = not (latest["digest"] in held["approve"] or latest["digest"] in held["withdraw"])
        state = "withdrawn" if entry["digest"] in held["withdraw"] else "approved" if current else "proposed"
        shown.append({**entry, "state": state, "approved_by": by.get("by"), "approved_at": by.get("at"),
                      "usable": state == "approved" and entry["currency"] == MONEY, "latest_revision": latest["revision"],
                      "waiting": latest if waits else None})
    return shown


def _store(write):
    def opened(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        store = campaign_store(db, user, tenant_id, campaign_id, write=write)
        if not store.approver:
            missing()
        return store
    return opened


reader, writer = _store(False), _store(True)


@router.get("")
def accounts(s=Depends(reader)):
    return {"accounts": view(s), "external_writes": 0}


@router.post("", status_code=201)
def propose(body: Account, s=Depends(writer)):
    ident = f"{body.platform}-{body.number}"

    def make(at):
        books = _books(s)
        held = _own(s, books).get(ident)
        if body.expected_revision != (_latest(held)["revision"] if held else 0):
            conflict("The ad account has a newer revision; reload the list")
        _only_here(s, books, ident)
        customer = {"client_id": s.scope["client_id"], "brand_id": s.scope["brand_id"], "brand": s.brand.name,
                    "name": s.db.scalar(select(Client.name).filter_by(tenant_id=s.scope["tenant_id"], id=s.scope["client_id"]))}
        entry = {"id": ident, "customer": customer, "revision": body.expected_revision + 1,
                 **body.model_dump(include={"platform", "number", "name", "currency", "time_zone"})}
        entry["digest"] = digest(canonical({k: entry[k] for k in TERMS}))
        return {"step": "propose", **entry, "proposed_by": s.actor, "proposed_at": stamp(at)}, "restricted", None
    return s.command(OP, body, make)


@router.post("/{account_id}/decisions")
def decide(account_id: str, body: Decision, s=Depends(writer)):
    def make(at):
        books = _books(s)
        held = _own(s, books).get(account_id)
        if not held:
            missing()
        latest, current = _latest(held), _current(held)
        waits = body.digest == latest["digest"] and body.digest not in held["approve"]
        if body.digest in held["withdraw"] or not (waits or body.decision == "withdraw" and current and body.digest == current["digest"]):
            conflict("The ad account entry was changed or decided already; reload the list")
        if body.decision == "approve":
            if latest["proposed_by"] == s.actor:
                conflict("A different approver must approve the ad account")
            _only_here(s, books, account_id)
        return {"step": body.decision, "id": account_id, "digest": body.digest, "by": s.actor, "at": stamp(at)}, "restricted", None
    return s.command(OP, body, make, target=account_id)

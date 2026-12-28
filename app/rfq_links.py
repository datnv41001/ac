"""WF-01. Two staff attest a synthetic quote contact, without merging inquiries or extending consent."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from .c3_reviewer import active_approver
from .campaign_operations_contracts import Id, Positive
from .campaign_planner import campaign_store
from .claim_desk import no_cache
from .contact_sequences import Digest
from .database import get_db
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .lead_desk import Desk, Mail, _leads, mail_key, phone_key
from .models import new_id
from .rfq_link_source import sources
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/rfq-links", tags=["Leads"], dependencies=[Depends(no_cache)])
OP = "rfq_lead_link"


class Evidence(Input):
    key: Key
    synthetic: Literal[True]
    phone: Annotated[str, Field(max_length=60)] | None = None
    email: Mail | None = None

    @model_validator(mode="after")
    def observed(self):
        needed = getattr(self, "decision", "approve") == "approve"
        if needed != bool(self.phone or self.email):
            raise ValueError("Provide contact evidence only when proposing or approving")
        if self.phone is not None:
            phone_key(self.phone)
        return self


class Proposal(Evidence):
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    source_id: Ref
    rfq_revision: Positive
    lead_id: Ref
    lead_revision: Positive
    form_id: Ref


class Decision(Evidence):
    expected_revision: Positive
    proposal_id: Ref
    expected_digest: Digest
    decision: Literal["approve", "reject", "revoke"]


def contact_matches(desk, form, body):
    supplied = {kind: desk.keyed(kind, value) for kind, value in (
        ("phone", body.phone and phone_key(body.phone)), ("email", body.email and mail_key(body.email))) if value}
    if supplied != form["match"]:
        conflict("Confirm all contact fields recorded on the selected form")


def eligibility(forward, leads, brand, proposal):
    """Return the form only while the exact placement and the quote grant still hold."""
    if forward["reason"]:
        return None, forward["reason"]
    if forward["source_id"] != proposal["source_id"]:
        return None, "source_changed"
    lead = leads.get(proposal["lead_id"])
    form_id = proposal["form_id"]
    form = next((f for f in lead["forms"] if f["form_id"] == form_id), None) if lead else None
    if not form or form["brand_id"] != brand or form.get("placement", 0) != proposal["placement"]:
        return None, "placement_changed"
    if "quote_request" in form["withdrawn"] or not any(g["purpose"] == "quote_request" for g in form["consents"]):
        return None, "no_quote_permission"
    # A shared phone with conflicting mail, a tie, or a move with no common channel needs human resolution first.
    if any(len({row["match"][k] for row in lead["forms"] if k in row["match"]}) > 1 for k in ("phone", "email")):
        return None, "ambiguous_contact"
    for other in leads.values():
        for row in other["forms"]:
            overlaps = set(row["match"]) & set(form["match"])
            equal = {key for key in overlaps if row["match"][key] == form["match"][key]}
            if other is lead:
                if not equal or equal != overlaps or row["candidates"]:
                    return None, "ambiguous_contact"
            elif equal:
                return None, "ambiguous_contact"
    return form, None


class Links:
    def __init__(self, db, user, tenant_id, campaign_id, write):
        self.cid = campaign_id
        self.store = campaign_store(db, user, tenant_id, campaign_id, write=write)
        if not self.store.approver:
            missing()
        self.brand = self.store.scope["brand_id"]
        # Brand lock, then the client-wide placement lock, in the same order as Lead Desk writes.
        self.desk = Desk(db, user, **self.store.scope, write=write)

    def load(self):
        self.heads = {}
        for record in self.store.db.scalars(self.store.query(KnowledgeCommand).filter_by(operation=OP)):
            event = record.result
            key = (event["campaign_id"], event["rfq_id"])
            if event["revision"] > self.heads.get(key, {}).get("revision", 0):
                self.heads[key] = event
        self.inquiries = sources(self.store, self.cid)
        self.leads, _ = _leads(self.desk)
        return self

    def form_key(self, source_id):
        # The capture key is stored on an internal form. Keep restricted receipt IDs out of that record.
        return self.desk.keyed("rfq-form", self.brand, self.cid, source_id)

    def eligible(self, rfq_id, proposal):
        form, reason = eligibility(self.inquiries[rfq_id], self.leads, self.brand, proposal)
        # A contact recorded against a different receipt cannot be retrofitted to this request.
        if form and form["request_key"] != self.desk.keyed("request", self.form_key(proposal["source_id"])):
            return None, "unbound_form"
        return form, reason

    def status(self, rfq_id):
        inquiry = self.inquiries.get(rfq_id) or missing()
        event = self.heads.get((self.cid, rfq_id), {})
        result = dict(rfq_id=rfq_id, **inquiry, revision=event.get("revision", 0), state=event.get("state", "separate"))
        if not inquiry["reason"]:
            result["form_key"] = self.form_key(inquiry["source_id"])
        if result["state"] not in ("pending", "approved"):
            result["reason"] = result["reason"] or event.get("state", "unverified_identity")
            return result
        proposal = event["proposal"]
        result.update(proposal_id=proposal["id"], digest=event["digest"])
        form, result["reason"] = self.eligible(rfq_id, proposal)
        if result["state"] == "pending":
            result["proposal"] = proposal
            if form and (inquiry["rfq_revision"] != proposal["rfq_revision"] or self.leads[proposal["lead_id"]]["revision"] != proposal["lead_revision"]):
                result["reason"] = "revision_changed"
        elif form:
            result.update(lead_id=proposal["lead_id"], form_id=form["form_id"])
        else:
            result["state"] = "suspended"
        return result

    def review(self, rfq_id):
        """Allow the two administrators to re-enter evidence without copying contact values."""
        result = self.status(rfq_id)
        if "form_key" not in result:
            return result
        key = self.desk.keyed("request", result["form_key"])
        for lead in self.leads.values():
            for form in lead["forms"]:
                if form["request_key"] != key or form["brand_id"] != self.brand:
                    continue
                candidate = {"lead_id": lead["id"], "lead_revision": lead["revision"], "form_id": form["form_id"]}
                _, reason = self.eligible(rfq_id, {**candidate, "source_id": result["source_id"],
                                                   "placement": form.get("placement", 0)})
                result["contact_fields"] = sorted(form["match"])
                if reason:
                    result["blocked"] = reason
                elif result["state"] in {"separate", "rejected", "revoked"}:
                    result["candidate"] = candidate
                return result
        return result

    def submit(self, rfq_id, body):
        def action(at):
            self.load()
            current = self.status(rfq_id)
            if current["revision"] != body.expected_revision:
                conflict("Reload the current RFQ link")
            old = self.heads.get((self.cid, rfq_id), {})
            if isinstance(body, Proposal):
                if current["state"] in ("pending", "approved", "suspended"):
                    conflict("Reject or revoke the previous link first")
                lead = self.leads.get(body.lead_id) or missing()
                form = next((f for f in lead["forms"] if f["form_id"] == body.form_id and f["brand_id"] == self.brand), None) or missing()
                if current["rfq_revision"] != body.rfq_revision or lead["revision"] != body.lead_revision:
                    conflict("Read the current lead and inquiry")
                if any(e["state"] in ("pending", "approved") and e["proposal"]["form_id"] == body.form_id for e in self.heads.values()):
                    conflict("This form is already reserved for an inquiry")
                proposal = dict(id=new_id(), actor=self.store.actor, at=stamp(at), campaign_id=self.cid, rfq_id=rfq_id,
                                placement=form.get("placement", 0), **body.model_dump(include={"source_id", "rfq_revision", "lead_id", "lead_revision", "form_id"}))
                form, reason = self.eligible(rfq_id, proposal)
                if reason:
                    conflict(reason)
                contact_matches(self.desk, form, body)
                state = "pending"
            else:
                proposal = old.get("proposal")
                if not proposal or proposal["id"] != body.proposal_id or old["digest"] != body.expected_digest:
                    conflict("Review the exact proposal")
                if body.decision == "revoke":
                    if old["state"] != "approved":
                        conflict("Only an approved link can be revoked")
                    state = "revoked"
                else:
                    if old["state"] != "pending":
                        conflict("The proposal is no longer pending")
                    if body.decision == "approve":
                        if self.store.actor == proposal["actor"]:
                            raise HTTPException(403, "The proposal requires a different administrator")
                        if not active_approver(self.store.db, self.store.scope["tenant_id"], proposal["actor"], lock=True):
                            conflict("The proposer no longer has authority")
                        if current["reason"]:
                            conflict(current["reason"])
                        form, _ = self.eligible(rfq_id, proposal)
                        contact_matches(self.desk, form, body)
                    state = "approved" if body.decision == "approve" else "rejected"
            return dict(campaign_id=self.cid, rfq_id=rfq_id, revision=body.expected_revision + 1, state=state,
                        proposal=proposal, digest=digest(canonical([self.store.scope, proposal])),
                        actor=self.store.actor, at=stamp(at)), "restricted", None

        # The command journal keeps a keyed fingerprint, never a second copy of the contact.
        fingerprint = self.desk.keyed("rfq-link", body.model_dump(mode="json"))
        request = body.model_copy(update={"key": "rfq-link:" + self.desk.keyed("rfq-link-key", body.key)})
        return self.store.command(OP, request, action, target=[self.cid, rfq_id], fingerprint_input=fingerprint)


def read(tenant_id: str, campaign_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return Links(db, user, tenant_id, campaign_id, False).load()


def write(tenant_id: str, campaign_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    return Links(db, user, tenant_id, campaign_id, True)


@router.get("")
def for_lead(lead_id: Annotated[str, Query(min_length=36, max_length=36)], links=Depends(read)):
    lead = links.leads.get(lead_id)
    if not lead or not any(f["brand_id"] == links.brand for f in lead["forms"]):
        missing()
    rows = [links.status(rfq) for rfq in sorted(links.inquiries) if (links.cid, rfq) in links.heads
            and links.heads[links.cid, rfq]["proposal"]["lead_id"] == lead_id]
    return {"lead_id": lead_id, "rfqs": [r for r in rows if r.get("lead_id") == lead_id]}


@router.get("/{rfq_id}")
def status(rfq_id: Id, links=Depends(read)):
    return links.review(rfq_id)


@router.post("/{rfq_id}/proposals", status_code=201)
def propose(rfq_id: Id, body: Proposal, links=Depends(write)):
    return links.submit(rfq_id, body)


@router.post("/{rfq_id}/decisions", status_code=201)
def decide(rfq_id: Id, body: Decision, links=Depends(write)):
    return links.submit(rfq_id, body)

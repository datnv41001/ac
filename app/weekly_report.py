"""The weekly report a customer reads (WF-18): for one campaign and one ended week in Viet Nam time the orders by the week their buyers
asked, the money given back in the week it happened, what nobody measured and why, exceptions and the next actions.

The figures are derived from the sandbox journal on read. A saved revision is one text: it is kept in the journal and as the working copy of
one document, so the existing approval by revision and digest, the portal and the customer's answer apply. A figure nobody recorded is None."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .action_outlook import people
from .campaign_operations import entries, optimization, optimization_evidence, state_of
from .campaign_planner import campaign_store, history
from .database import get_db
from .delivery import save_working_revision, working_copy
from .handoff_outcome import views
from .input_rules import Stored
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, stamp
from .models import AuditEvent, Brand, Campaign, Client, Deliverable, Membership, User, new_id
from .period_report import ZONE
from .revision_qa import content_digest, evaluate
from .security import current_user, require_tenant
from .weekly_handover import Day, Digest, Monday
from .weekly_report_figures import bounds, derive, span
from .weekly_report_text import render

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/weekly-reports", tags=["Weekly report"])
KIND, STAFF = "weekly_report", ("owner", "admin", "editor")
CLOSED = ("returned_by_qa", "returned_by_customer", "share_cancelled", "customer_deadline_passed")  # the same report may be sent again


def _line(value):
    return " ".join(value.split())  # one line: a typed line break must not pass for a heading of the report


Words = Annotated[str, Stored, AfterValidator(_line)]


class Action(Input):
    what: Annotated[Words, Field(min_length=3, max_length=300)]
    owner_id: Ref
    owner_name: Annotated[Words, Field(min_length=2, max_length=80)]
    due: Day


class Report(Input):
    key: Key
    week: Monday
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    expected_digest: Digest
    actions: Annotated[list[Action], Field(min_length=1, max_length=10)]
    reason: Annotated[Words, Field(max_length=400)] = ""


def clock(s):
    return aware(s.now())


def _saved(s, campaign_id, week):
    rows = s.db.scalars(s.query(Record).where(Record.operation == KIND, Record.result["campaign_id"].as_string() == campaign_id,
                                              Record.result["week"].as_string() == week))
    return sorted((row.result for row in rows), key=lambda r: r["revision"], reverse=True)


def _changes(old, new):
    before, after = ({f["key"]: f for section in side["sections"] for f in section["facts"]} for side in (old, new))
    return [{"key": key, "label": (after.get(key) or before[key])["label"], **{f"{name}{part}": (side.get(key) or {}).get(field)
             for name, side in (("before", before), ("after", after)) for part, field in (("", "value"), ("_said", "said"))}}
            for key in [*before, *(k for k in after if k not in before)] if (before.get(key) or {}).get("said") != (after.get(key) or {}).get("said")]


def _in_force(doc, report):
    """The current revision of the document is approved, and it is this text; a save without a change moves the revision only."""
    return doc.status in ("approved", "shared") and (doc.qa_approved_revision, doc.qa_approved_digest) == (doc.qa_revision, report["content_digest"])


def _intact(doc, report):
    return content_digest(doc.title, doc.content.get("client_preview", "")) == report["content_digest"]


def approved_report(s, campaign_id, week):
    """The approved revision of the week for the next step of the process (optimization); 409 when none is in force."""
    newest = next(iter(_saved(s, campaign_id, week)), None)
    if not newest or not _in_force(s.db.get(Deliverable, newest["deliverable_id"]), newest):
        conflict("No approved weekly report is in force for this week")
    return newest


def check_approval(db, user, doc):
    """Called by the approval of a document: the text of a weekly report is the saved one, and its figures still hold."""
    found = db.scalars(select(Record.result).where(Record.tenant_id == doc.tenant_id, Record.operation == KIND, Record.result["deliverable_id"].as_string() == doc.id))
    if not (report := max(found, key=lambda r: r["revision"], default=None)):
        return
    if not _intact(doc, report):
        conflict("This weekly report was edited by hand. Save a new revision from the records")
    if derive(campaign_store(db, user, doc.tenant_id, doc.campaign_id, write=False), doc.campaign_id, report["week"])["digest"] != report["basis_digest"]:
        conflict("The figures of this week changed after the report was saved. Save a new revision")


def _names(s, campaign_id):
    name, brand, client = s.db.execute(select(Campaign.name, Brand.name, Client.name).join(Brand, Brand.id == Campaign.brand_id).join(
        Client, Client.id == Brand.client_id).where(Campaign.id == campaign_id, Campaign.tenant_id == s.scope["tenant_id"])).one()
    return {"campaign": _line(name), "brand": _line(brand), "client": _line(client)}


def _owners(s):
    """Who may be named for an action: staff who may write, and the readers of this customer."""
    return set(s.db.scalars(select(Membership.user_id).where(Membership.tenant_id == s.scope["tenant_id"], or_(
        Membership.role.in_(STAFF), Membership.client_id == s.scope["client_id"]))))


def _store(db, user, tenant_id, campaign_id, write):
    s = campaign_store(db, user, tenant_id, campaign_id, write=write)
    if not s.approver:  # the journal is restricted to the approvers of the tenant
        missing()
    return s


@router.get("/{week}")
def read(tenant_id: str, campaign_id: str, week: Monday, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _store(db, user, tenant_id, campaign_id, False)
    now, (start, end) = clock(s), bounds(date.fromisoformat(week))
    if start > now:
        conflict("This week has not begun")
    report, saved = derive(s, campaign_id, week), _saved(s, campaign_id, week)
    newest, doc = saved[0] if saved else None, None
    if newest:
        doc = db.get(Deliverable, newest["deliverable_id"])
        answer, = views(db, require_tenant(db, user, tenant_id), [doc])
    plan = next((p for p in history(s, campaign_id) if p["status"] == "approved"), None)
    return {"synthetic": True, **report, "ended": end <= now, "revision": newest["revision"] if newest else 0,
            "text": render(_names(s, campaign_id), report, stamp(now), revision=(newest["revision"] if newest else 0) + 1), "revisions": saved,
            "stale": bool(newest) and newest["basis_digest"] != report["digest"], "changes": _changes(newest, report) if newest else [],
            "edited": bool(newest) and not _intact(doc, newest), "state": answer["state"] if newest else None, "decision": answer["decision"] if newest else None,
            "approved": newest["id"] if newest and _in_force(doc, newest) else None, "people": people(s, _owners(s)),
            "suggestion": optimization(optimization_evidence(state_of(entries(s, campaign_id)), plan, s.now(), s.scope))["recommendation"] if plan else None}


@router.post("", status_code=201)
def save(tenant_id: str, campaign_id: str, body: Report, user: User = Depends(current_user), db: Session = Depends(get_db)):
    before = _saved(_store(db, user, tenant_id, campaign_id, False), campaign_id, body.week)
    if before:  # the document is locked before the brand, as sharing and execution do
        working_copy(db, tenant_id, before[0]["deliverable_id"])
    s = _store(db, user, tenant_id, campaign_id, True)

    def make(at):
        now, monday = clock(s), date.fromisoformat(body.week)
        if bounds(monday)[1] > now:
            conflict("A weekly report is saved once its week has ended")
        report, saved = derive(s, campaign_id, body.week), _saved(s, campaign_id, body.week)
        old = saved[0] if saved else None
        if (body.expected_revision, body.expected_digest) != (old["revision"] if old else 0, report["digest"]):
            conflict("The report or its figures changed; read them again")
        actions, owners = [a.model_dump() for a in body.actions], _owners(s)
        for action in actions:
            if action["owner_id"] not in owners:
                conflict("The owner of an action is a member of staff who may write or a reader of this customer")
            if action["due"] < now.astimezone(ZONE).date().isoformat() and action not in (old["actions"] if old else []):
                conflict("The day of an action cannot lie in the past")
        doc = db.get(Deliverable, old["deliverable_id"]) if old else None
        if old and not body.reason:
            raise HTTPException(422, "Say why this revision is made")
        if old and (report["digest"], actions) == (old["basis_digest"], old["actions"]) and _intact(doc, old) and (
                views(db, require_tenant(db, user, tenant_id), [doc])[0]["state"] not in CLOSED):
            conflict("Nothing changed since the last revision")
        revision, changes = (old["revision"] if old else 0) + 1, _changes(old, report) if old else []
        names = _names(s, campaign_id)
        title = f"Báo cáo tuần {span(monday)} · {names['campaign']}"[:160]
        text = render(names, report, stamp(now), revision=revision, actions=actions, changes=changes, reason=body.reason)
        if len(text) > 30000:
            raise HTTPException(422, "The report is longer than a customer document may be")
        if doc:
            save_working_revision(db, doc, user.id, title, text)
        else:
            doc = Deliverable(tenant_id=tenant_id, campaign_id=campaign_id, title=title, content={"client_preview": text}, created_by=user.id)
            db.add(doc)
            db.flush()
            evaluate(db, doc, user.id)
            db.add(AuditEvent(tenant_id=tenant_id, user_id=user.id, subject_id=doc.id, event="deliverable.created", details={}))
        db.flush()
        made = {"id": new_id(), "campaign_id": campaign_id, "week": body.week, "revision": revision, "period": report["period"], "sections": report["sections"],
                "basis_digest": report["digest"], "actions": actions, "changes": changes, "reason": body.reason, "title": title, "text": text,
                "deliverable_id": doc.id, "qa_revision": doc.qa_revision, "content_digest": content_digest(title, text), "made_by": user.id, "made_at": stamp(at)}
        return {**made, "digest": digest(canonical(made))}, "restricted", None
    return s.command(KIND, body, make, target=campaign_id)

"""Campaign-scoped text proposals. One immutable decision and at most one compensating revision per accepted item."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from . import delivery
from .campaign_planner import approver_store, history
from .input_rules import Stored
from .knowledge_contracts import Command, Ref
from .knowledge_models import KnowledgeCommand
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import Deliverable, new_id
from .workforce_models import WorkforceRun

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/change-sets", tags=["Change sets"])
CREATE, DECIDE, UNDO = "change_set", "change_set_decision", "change_set_undo"
Index = Annotated[int, Field(strict=True, ge=0, le=19)]


class Change(BaseModel):
    # Preserve the original bytes, including leading spaces and newlines, for a subsequent undo.
    model_config = ConfigDict(extra="forbid")
    kind: Literal["document", "plan"]
    target_id: Ref
    revision: Annotated[int, Field(strict=True, ge=1)]  # names the text that was read: every saved text has a number of its own
    after: Annotated[str, Field(min_length=1, max_length=30000), Stored]
    reason: Annotated[str, Field(min_length=1, max_length=400), Stored]

    @model_validator(mode="after")
    def changed(self):
        if not self.reason.strip() or not self.after.strip():
            raise ValueError("Provide a reason and a text")
        if self.kind == "plan" and len(self.after) > 160:
            raise ValueError("The plan outcome is at most 160 characters")
        return self


class Proposal(Command):
    items: Annotated[list[Change], Field(min_length=1, max_length=20)]

    @model_validator(mode="after")
    def once(self):
        if len({(i.kind, i.target_id) for i in self.items}) != len(self.items):
            raise ValueError("Propose one change per target")
        return self


class Decision(Command):
    accepted: Annotated[list[Index], Field(max_length=20)]


def _documents(s, cid):
    # Studio, guides and other worker assets have their own scoped edition protocols.
    produced = select(WorkforceRun.id).where(WorkforceRun.tenant_id == Deliverable.tenant_id,
                                             WorkforceRun.deliverable_id == Deliverable.id).exists()
    return select(Deliverable).filter_by(tenant_id=s.scope["tenant_id"], campaign_id=cid).where(~produced)


def _document(doc):
    preview = doc.content.get("client_preview", "")
    if doc.status == "shared":  # Opening a new customer review is a separate, explicit workflow.
        return None
    if doc.content.get("studio") or not isinstance(preview, str) or not preview.strip() or len(preview) > 30000:
        return None
    return dict(kind="document", target_id=doc.id, revision=doc.qa_revision, before=preview, title=doc.title, status=doc.status)


def _plan(row):
    return dict(kind="plan", target_id=row["id"], revision=row["revision"], before=row["target_outcome"],
                title=row["objective"], status="proposed")


def _targets(s, cid, items=None):
    # Store serializes changes to the brand, including plan approvals. Take document locks in one stable order.
    targets, docs = {}, {}
    query = _documents(s, cid)
    if items is not None:
        ids = sorted({i["target_id"] for i in items if i["kind"] == "document"})
        query = query.where(Deliverable.id.in_(ids))
        for did in s.db.scalars(query.with_only_columns(Deliverable.id).order_by(Deliverable.id)).all():
            delivery.lock_document(s.db, did)
        query = query.with_for_update()
    for doc in s.db.scalars(query.order_by(Deliverable.id)):
        if target := _document(doc):
            targets[("document", doc.id)] = target
            docs[doc.id] = doc
    if items is None or any(i["kind"] == "plan" for i in items):
        rows = history(s, cid)
        if rows and rows[0]["status"] == "proposed":
            targets[("plan", rows[0]["id"])] = _plan(rows[0])
    return targets, docs


def _sets(s, cid, sid=None):
    query = s.query(KnowledgeCommand).where(KnowledgeCommand.operation.in_((CREATE, DECIDE, UNDO)),
                                             KnowledgeCommand.result["campaign_id"].as_string() == cid)
    if sid is not None:
        query = query.where(KnowledgeCommand.result["id"].as_string() == sid)
    grouped = {}
    for record in s.db.scalars(query.order_by(KnowledgeCommand.effective_at.desc(), KnowledgeCommand.id)):
        grouped.setdefault(record.result["id"], {})[record.operation] = record.result
    return grouped


def _current(targets, expected):
    row = targets.get((expected["kind"], expected["target_id"]))
    return row is not None and all(row[key] == expected[key] for key in row)


@router.get("")
def list_sets(campaign_id: str, s=Depends(approver_store(False))):
    targets, _ = _targets(s, campaign_id)
    sets = []
    for sid, group in _sets(s, campaign_id).items():
        proposal, decision = group[CREATE], group.get(DECIDE)
        state = "undone" if UNDO in group else "decided" if decision else "pending"
        changes = []
        for index, item in enumerate(proposal["items"]):
            saved = decision["saved"].get(str(index)) if decision else None
            changes.append({**item, "accepted": bool(saved) if decision else None, "stale": not _current(targets, saved or item)})
        can_undo = state == "decided" and bool(decision["saved"]) and not any(i["stale"] and i["accepted"] for i in changes)
        sets.append({**proposal, "state": state, "items": changes, "can_undo": can_undo,
                     "can_decide": state == "pending" and proposal["by"] != s.actor})
    return {"targets": list(targets.values()), "sets": sets}


@router.post("", status_code=201)
def propose(campaign_id: str, body: Proposal, s=Depends(approver_store(True))):
    def make(at):
        items = [i.model_dump() for i in body.items]
        targets, docs = _targets(s, campaign_id, items)
        if any((i["kind"], i["target_id"]) not in targets for i in items):
            missing()
        for item in items:
            target = targets[item["kind"], item["target_id"]]
            if target["revision"] != item["revision"]:
                conflict("Reload the changed target")
            if target["before"] == item["after"]:
                raise HTTPException(422, "Propose a different text")
            item.update(target)
            if item["kind"] == "document":
                doc = docs[item["target_id"]]
                item["prior_editor"] = doc.last_editor_id or doc.created_by
        return dict(id=new_id(), campaign_id=campaign_id, items=items, by=s.actor, at=stamp(at)), "restricted", None
    return s.command(CREATE, body, make, target=campaign_id)


def _revise_plan(s, cid, expected, value, at):
    # Use the immutable proposal, without the derived approval fields from history(). The regular approval gate still applies.
    row = s.db.scalar(s.query(KnowledgeCommand).where(
        KnowledgeCommand.operation == "campaign_plan", KnowledgeCommand.result["id"].as_string() == expected["target_id"],
        KnowledgeCommand.result["campaign_id"].as_string() == cid))
    plan = {**row.result, "id": new_id(), "revision": expected["revision"] + 1, "target_outcome": value}
    del plan["digest"]
    plan["digest"] = digest(canonical(plan))
    s.insert(KnowledgeCommand, "restricted", key="change:" + plan["id"], operation="campaign_plan", actor=s.actor,
             request_digest=plan["digest"], result=plan, snapshot_id=None, effective_at=at, queued_at=None)
    return _plan(plan)


def _apply(s, cid, sid, body, *, undo):
    def make(at):
        group = _sets(s, cid, sid).get(sid) or missing()
        proposal = group[CREATE]
        if UNDO in group or (DECIDE in group) != undo:
            conflict("This change set is no longer at that step")
        if undo:
            expected = group[DECIDE]["saved"]
            if not expected:
                conflict("There is no accepted change to undo")
        else:
            if proposal["by"] == s.actor:
                conflict("Another person must decide")
            if len(set(body.accepted)) != len(body.accepted) or any(i >= len(proposal["items"]) for i in body.accepted):
                raise HTTPException(422, "Choose each proposed item at most once")
            expected = {str(i): proposal["items"][i] for i in sorted(body.accepted)}
        targets, docs = _targets(s, cid, expected.values())
        for idx, item in expected.items():
            if not _current(targets, item):
                conflict(f"Item {int(idx) + 1} changed. Reload the set")
        saved = {}
        for idx, item in expected.items():
            original = proposal["items"][int(idx)]
            value = original["before" if undo else "after"]
            if item["kind"] == "plan":
                saved[idx] = _revise_plan(s, cid, item, value, at)
            else:
                doc = docs[item["target_id"]]
                delivery.save_working_revision(s.db, doc, s.actor, doc.title, value)
                # The person applying the decision is in the audit log. QA must still exclude the author of the text.
                doc.last_editor_id = original["prior_editor"] if undo else proposal["by"]
                saved[idx] = _document(doc)
        return dict(id=sid, campaign_id=cid, saved=saved, by=s.actor, at=stamp(at)), "restricted", None
    return s.command(UNDO if undo else DECIDE, body, make, target=[cid, sid])


@router.post("/{set_id}/decisions")
def decide(campaign_id: str, set_id: str, body: Decision, s=Depends(approver_store(True))):
    return _apply(s, campaign_id, set_id, body, undo=False)


@router.post("/{set_id}/undo")
def undo_changes(campaign_id: str, set_id: str, body: Command, s=Depends(approver_store(True))):
    return _apply(s, campaign_id, set_id, body, undo=True)

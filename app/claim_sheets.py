"""Claim sheet for Sales (MKT-07): every claim of an approved text, traced to its exact claim revision.

An approver of the tenant hands the approved or shared revision of a Marketing text to the Sales recipient of the campaign. The
sheet is an immutable record of the evidence the approval rests on; the manifest behind it stays with the approvers. The claim
revision pins its source: an approver, or anyone who may read that source, opens it from the claim on the claim desk. On read the
sheet tells whether the text is still the approved revision and whether each claim is still in force."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .c3_boundaries import boundary
from .c3_content_evidence import marketing_run
from .c3_evidence_review import current_report, staff_document
from .campaign_planner import campaign_store
from .campaign_role_desk import has_campaign_role
from .claim_desk import display, visible
from .database import get_db
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand, KnowledgeRevision
from .knowledge_store import conflict, missing, stamp
from .models import Deliverable, User, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/claim-sheets", tags=["Claim sheets for Sales"])
SHEET = "claim_sheet"
PUBLISHED = ("title", "client_preview")
APPROVED = ("approved", "shared")


class Issue(Input):
    key: Key
    deliverable_id: Ref
    expected_qa_revision: Annotated[int, Field(ge=1, strict=True)]
    expected_content_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


def pin(row):
    """The exact revision. As on the claim desk, a restricted row gives staff without approval rights no handle, only its number."""
    named = {"kind": row.kind, "revision": row.revision, "restricted": row.visibility == "restricted"}
    return named if named["restricted"] else {"id": row.id, "digest": row.digest} | named


def trace(store, handle, reference):
    claim = reference["claim_revision"] and {
        **pin(store.get(KnowledgeRevision, reference["claim_revision"])),
        **{"wording": reference["statement"], "qualifiers": reference["qualifiers"], "category": reference["category"]},
    }
    return {"handle": handle, "claim": claim, "source": pin(store.get(KnowledgeRevision, reference["source_revision"]))}


@router.post("", status_code=201)
def issue_claim_sheet(tenant_id: str, campaign_id: str, body: Issue, user: User = Depends(current_user), db: Session = Depends(get_db)):
    # The document is locked before the knowledge scope, in the order of the review and the share.
    doc, run, signature = staff_document(db, user, tenant_id, body.deliverable_id)
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not store.approver or doc.campaign_id != campaign_id or not marketing_run(run):
        missing()

    def make(_):
        if (body.expected_qa_revision, body.expected_content_digest) != (doc.qa_revision, signature):
            raise HTTPException(412, "The text changed. Reload it before handing it to Sales.")
        if doc.status not in APPROVED or (doc.qa_approved_revision, doc.qa_approved_digest) != (doc.qa_revision, signature):
            conflict("Only a text approved by independent QA can be handed to Sales")
        # The approval is checked again as for a share: a source or a reviewer withdrawn since then stops here.
        gated, snap, _ = boundary(db, user, doc, signature, "replay_qa")
        report = current_report(gated, snap, doc, run, signature, include_sources=True)
        rows = [r for r in report["statements"] if r["field"] in PUBLISHED]
        traced = {h: trace(gated, h, report["references"][h]) for h in {h for r in rows for h in r["handles"]}}
        sheet = {
            "id": new_id(),
            "campaign_id": campaign_id,
            "deliverable_id": doc.id,
            "title": doc.title,
            "qa_revision": doc.qa_revision,
            "content_digest": signature,
            "approved_by": doc.reviewed_by,
            "issued_by": store.actor,
            "claims": [
                {**{k: r[k] for k in ("field", "text", "claim_type", "outcome")}, "evidence": [traced[h] for h in r["handles"]]} for r in rows if r["handles"]
            ],
            "other_lines": [r["text"] for r in rows if not r["handles"]],
        }
        return sheet, "internal", None

    sheet = store.command(SHEET, body, make, target=campaign_id)
    return view(store, sheet)


def sales_store(db, user, tenant_id, campaign_id):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver and not has_campaign_role(store, campaign_id, "sales_recipient"):
        missing()
    return store


def sheets(store, campaign_id):
    return store.query(KnowledgeCommand).filter_by(operation=SHEET).where(KnowledgeCommand.result["campaign_id"].as_string() == campaign_id)


def status(store, sheet):
    """`superseded` once the working text is no longer the approved revision of the sheet; the sheet itself does not change."""
    doc = store.db.scalar(select(Deliverable).filter_by(tenant_id=store.scope["tenant_id"], campaign_id=sheet["campaign_id"], id=sheet["deliverable_id"]))
    pinned = (sheet["qa_revision"], sheet["content_digest"])
    return "current" if doc and doc.status in APPROVED and (doc.qa_approved_revision, doc.qa_approved_digest) == pinned else "superseded"


def in_force(store, evidence):
    """Read now, by the rule of the claim desk: an approved claim whose source, dates and conditions still hold."""
    row = visible(store, (evidence["claim"] or evidence["source"])["id"])
    return row is not None and (display(store, row) is not None if row.kind == "claim" else store.summary(row)["state"] == "approved")


def view(store, sheet):
    state = {e["handle"]: e for c in sheet["claims"] for e in c["evidence"]}
    state = {handle: in_force(store, e) for handle, e in state.items()}
    claims = [{**c, "evidence": [{**e, "in_force": state[e["handle"]]} for e in c["evidence"]]} for c in sheet["claims"]]
    return {**sheet, "status": status(store, sheet), "claims": claims}


@router.get("")
def claim_sheets(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = sales_store(db, user, tenant_id, campaign_id)
    known = {}

    def holds(sheet):
        """Every sentence of the sheet still rests on a source in force; each claim is looked up once for the whole list."""
        for evidence in (e for c in sheet["claims"] for e in c["evidence"]):
            ident = (evidence["claim"] or evidence["source"])["id"]
            if ident not in known:
                known[ident] = in_force(store, evidence)
            if not known[ident]:
                return False
        return True

    rows = db.scalars(sheets(store, campaign_id).order_by(KnowledgeCommand.effective_at.desc(), KnowledgeCommand.id)).all()
    return [
        {**{k: r.result[k] for k in ("id", "deliverable_id", "title", "qa_revision", "content_digest")}, "claims": len(r.result["claims"]),
         "issued_at": stamp(r.effective_at), "status": status(store, r.result), "in_force": holds(r.result)}
        for r in rows
    ]


@router.get("/{sheet_id}")
def claim_sheet(tenant_id: str, campaign_id: str, sheet_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = sales_store(db, user, tenant_id, campaign_id)
    row = db.scalar(sheets(store, campaign_id).where(KnowledgeCommand.result["id"].as_string() == sheet_id))
    if row is None:
        missing()
    return view(store, row.result) | {"issued_at": stamp(row.effective_at)}

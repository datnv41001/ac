"""PR & Influence beyond the acceptance signal (AD-60). Part one: the research list and the shortlist of a brief that was
handed over. Staff record prospects of three kinds (a KOL, a KOC, a media outlet) with what is known about them; the contact
of the client approves or rejects a shortlisted prospect by naming the version and the digest of the content read, so an edit
makes every earlier decision stop counting; whether a prospect is approved is computed when it is read, never stored. Staff
then record what happened outside (contacted, then agreed or declined), on a shortlisted prospect the client approved at its
current content. Part two: drafts of the brief with numbered revisions, a check by rule that every quote and every figure of
a draft stands verbatim in the wording the client approved, and the mark «đã kiểm», taken only after a check found the
revision that is current within scope. Part three: the agreement file of a prospect, where each line names the consent
form and its digest and a fee with its currency and unit, is approved by the contact of the client by revision and digest,
and takes its contract drafted, sent_outside, signed, the last step only after that approval. Part four: the event tasks of
a brief (a title, a deadline with its UTC offset, a staff member in charge), finished once, overdue only as computed when
they are read. The product sends nothing, signs nothing and pays nothing."""

import hashlib
import json
import re
from datetime import timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .input_rules import Day, Moment
from .influence import HEX, audit, clock, fetch, stamp
from .influence_execution_models import FINAL, STEPS
from .influence_execution_models import InfluenceDecision as Decision
from .influence_execution_models import InfluenceAgreement as Agreement
from .influence_execution_models import InfluenceAgreementApproval as AgreementApproval
from .influence_execution_models import InfluenceAgreementRevision as AgreementRevision
from .influence_execution_models import InfluenceDraft as Draft
from .influence_execution_models import InfluenceEventTask as EventTask
from .influence_execution_models import InfluenceOutcome as Measure
from .influence_execution_models import InfluenceDraftRevision as DraftRevision
from .influence_execution_models import InfluenceProspect as Prospect
from .influence_execution_models import InfluenceScopeCheck as ScopeCheck
from .influence_models import InfluenceItem as Item
from .influence_models import InfluenceRevision as Revision
from .models import Membership, User, new_id
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/influence/briefs", tags=["PR & Influence"])
POLICY = "prospect-decision/1"
NOT_FOUND = "Resource not found"
FIELDS = ("kind", "name", "outlet", "topic", "region", "language", "audience", "fee", "source_note", "fit_reason")


class Content(BaseModel):
    """What is known about a prospect; in the sandbox all of it is synthetic."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["kol", "koc", "media"]
    name: str = Field(min_length=1, max_length=160)
    outlet: str = Field(min_length=1, max_length=120)
    topic: str = Field(min_length=1, max_length=160)
    region: str = Field(min_length=1, max_length=80)
    language: str = Field(min_length=1, max_length=32)
    audience: str = Field(min_length=1, max_length=80)
    fee: str = Field(min_length=1, max_length=80)
    source_note: str = Field(min_length=1, max_length=400)
    fit_reason: str = Field(min_length=1, max_length=400)


class Add(Content):
    """A new prospect; the request key makes a request sent twice one prospect."""
    request_key: str = Field(min_length=8, max_length=96)


class Edit(Content):
    """The content of a prospect as edited from the version that was read."""
    expected_version: int = Field(ge=1)


class List(BaseModel):
    """A listing step, made from the version that was read."""
    model_config = ConfigDict(extra="forbid")
    status: Literal["researched", "shortlisted"]
    expected_version: int = Field(ge=1)


class Decide(BaseModel):
    """What the contact of the client decides: the version and the digest of the content they read, and why when they reject."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    decision: Literal["approved", "rejected"]
    expected_version: int = Field(ge=1)
    digest: str = Field(pattern=HEX)
    reason: str | None = Field(default=None, max_length=400)


class Outcome(BaseModel):
    """What staff record about a prospect, from the version that was read."""
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["contacted", "agreed", "declined"]
    expected_version: int = Field(ge=1)


def digest_of(brief, content):
    """The same content gives the same digest on every run: the brief and what the prospect says, in a fixed order. A decision
    names this digest, so it counts for this content only."""
    return hashlib.sha256(json.dumps([POLICY, brief.tenant_id, brief.id, *[content[field] for field in FIELDS]], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def prospect_of(db, brief, prospect_id):
    """One prospect of the brief, or 404 as for an id that exists nowhere."""
    row = db.scalar(select(Prospect).where(Prospect.tenant_id == brief.tenant_id, Prospect.brief_id == brief.id, Prospect.id == prospect_id))
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def views(db, rows):
    """The views of prospects with the decision that counts computed now: the newest decision for the content that is current."""
    if not rows:
        return []
    history = {}
    for signed in db.scalars(select(Decision).where(Decision.tenant_id == rows[0].tenant_id, Decision.prospect_id.in_([row.id for row in rows]))
                             .order_by(Decision.prospect_id, Decision.seq)):
        history.setdefault(signed.prospect_id, []).append(signed)
    result = []
    for row in rows:
        decisions = history.get(row.id, [])
        counting = [signed for signed in decisions if signed.digest == row.content_digest]
        result.append({
            "id": row.id, "tenant_id": row.tenant_id, "brief_id": row.brief_id, **{field: getattr(row, field) for field in FIELDS},
            "status": row.status, "version": row.version, "digest": row.content_digest, "outcome": row.outcome,
            "outcome_at": stamp(row.outcome_at), "outcome_by": row.outcome_by, "author_id": row.author_id,
            "created_at": stamp(row.created_at), "updated_at": stamp(row.updated_at),
            "decisions": [{"id": signed.id, "seq": signed.seq, "decision": signed.decision, "version": signed.prospect_version, "digest": signed.digest,
                           "reason": signed.reason, "by": signed.decider_id, "at": stamp(signed.created_at), "counts": bool(counting) and signed.id == counting[-1].id}
                          for signed in decisions],
            "approval": None if not counting else {"state": counting[-1].decision, "by": counting[-1].decider_id, "at": stamp(counting[-1].created_at)},
        })
    return result


def view(db, row):
    return views(db, [row])[0]


@router.get("/{brief_id}/prospects")
def list_prospects(tenant_id: str, brief_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(select(Prospect).where(Prospect.tenant_id == brief.tenant_id, Prospect.brief_id == brief.id)
                      .order_by(Prospect.kind, Prospect.name, Prospect.id)).all()
    return views(db, rows)


@router.get("/{brief_id}/prospects/{prospect_id}")
def read_prospect(tenant_id: str, brief_id: str, prospect_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return view(db, prospect_of(db, fetch(db, membership, brief_id), prospect_id))


@router.post("/{brief_id}/prospects", status_code=201)
def add_prospect(tenant_id: str, brief_id: str, body: Add, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    # The execution phase of a brief starts with its handover: a draft brief takes no prospect.
    if brief.status != "handed_over":
        raise HTTPException(409, "The brief is still a draft; prospects are researched after it is handed over")
    content = body.model_dump(include=set(FIELDS))
    fingerprint = hashlib.sha256(json.dumps([brief.id, *content.values()], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Prospect).where(Prospect.tenant_id == tenant_id, Prospect.author_id == user.id, Prospect.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different prospect")
        return view(db, prior)
    now = clock(db)
    row = Prospect(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, **content, status="researched", version=1, content_digest=digest_of(brief, content),
                   author_id=user.id, request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    try:
        db.add(row)
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first one is the prospect.
        db.rollback()
        raise HTTPException(409, "The prospect was already recorded") from None
    audit(db, membership, user, "influence.prospect_added", brief, prospect_id=row.id, kind=row.kind)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, row)
    db.commit()
    return result


@router.put("/{brief_id}/prospects/{prospect_id}")
def edit_prospect(tenant_id: str, brief_id: str, prospect_id: str, body: Edit, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = prospect_of(db, brief, prospect_id)
    if body.expected_version != row.version:
        raise HTTPException(409, "The prospect changed since it was read; read it again")
    if row.outcome in FINAL:
        raise HTTPException(409, "The prospect ended in an outcome; its content is fixed")
    content = body.model_dump(include=set(FIELDS))
    digest = digest_of(brief, content)
    if digest == row.content_digest:
        raise HTTPException(422, "The edit changes nothing")
    now = clock(db)
    for field, value in content.items():
        setattr(row, field, value)
    row.content_digest, row.version, row.updated_at = digest, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps the step of the version and the digest: the prospect changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "The prospect changed since it was read; read it again") from None
    audit(db, membership, user, "influence.prospect_edited", brief, prospect_id=row.id, version=row.version)
    result = view(db, row)
    db.commit()
    return result


@router.put("/{brief_id}/prospects/{prospect_id}/status")
def set_status(tenant_id: str, brief_id: str, prospect_id: str, body: List, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = prospect_of(db, brief, prospect_id)
    if body.expected_version != row.version:
        raise HTTPException(409, "The prospect changed since it was read; read it again")
    if body.status == row.status:
        raise HTTPException(422, "The prospect is already on that list")
    if row.outcome in FINAL:
        raise HTTPException(409, "The prospect ended in an outcome; its list is fixed")
    now = clock(db)
    row.status, row.version, row.updated_at = body.status, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps the step of the version and the two lists: the prospect changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "The prospect changed since it was read; read it again") from None
    audit(db, membership, user, "influence.prospect_listed", brief, prospect_id=row.id, status=row.status)
    result = view(db, row)
    db.commit()
    return result


@router.post("/{brief_id}/prospects/{prospect_id}/decisions", status_code=201)
def decide(tenant_id: str, brief_id: str, prospect_id: str, body: Decide, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role != "client_viewer":
        # A route outside a role answers 404 here, as for an id that exists nowhere.
        raise HTTPException(404, NOT_FOUND)
    brief = fetch(db, membership, brief_id)
    row = prospect_of(db, brief, prospect_id)
    if row.status != "shortlisted":
        raise HTTPException(409, "The client decides on a shortlisted prospect; this one is still on the research list")
    if body.digest == row.content_digest:
        signed = db.scalar(select(Decision).where(Decision.tenant_id == tenant_id, Decision.prospect_id == row.id, Decision.decider_id == user.id,
                                                 Decision.decision == body.decision, Decision.digest == body.digest).order_by(Decision.seq.desc()).limit(1))
        if signed and (signed.reason or "") == (body.reason or ""):
            # The same decision sent again gives the record that stands and writes nothing.
            return view(db, row)
    if body.expected_version != row.version:
        raise HTTPException(409, "The prospect changed; read it again and decide on the version that is current")
    if body.digest != row.content_digest:
        raise HTTPException(409, "The digest sent is not the one of the content read; read it again and decide on its digest")
    if body.decision == "rejected" and not body.reason:
        raise HTTPException(422, "A rejection says why")
    now = clock(db)
    seq = (db.scalar(select(func.max(Decision.seq)).where(Decision.tenant_id == tenant_id, Decision.prospect_id == row.id)) or 0) + 1
    db.add(Decision(id=new_id(), tenant_id=tenant_id, prospect_id=row.id, seq=seq, decision=body.decision, prospect_version=row.version, digest=body.digest,
                    reason=body.reason if body.decision == "rejected" else None, decider_id=user.id, created_at=now))
    try:
        db.flush()
    except DBAPIError:
        # The database itself requires a shortlisted prospect, the client of this brief and the digest of the current content.
        db.rollback()
        raise HTTPException(409, "The prospect changed between the read and this write; read it again") from None
    result = view(db, row)
    db.commit()
    return result


@router.put("/{brief_id}/prospects/{prospect_id}/outcome")
def record_outcome(tenant_id: str, brief_id: str, prospect_id: str, body: Outcome, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = prospect_of(db, brief, prospect_id)
    if body.expected_version != row.version:
        raise HTTPException(409, "The prospect changed since it was read; read it again")
    if row.outcome in FINAL:
        raise HTTPException(409, "The prospect ended in an outcome; nothing more is recorded on it")
    if row.outcome == body.outcome:
        raise HTTPException(422, "The prospect is already recorded as contacted")
    if (row.outcome, body.outcome) not in STEPS:
        raise HTTPException(409, "An outcome goes from nothing to contacted, then to agreed or declined")
    signed = view(db, row)["approval"]
    if row.status != "shortlisted" or not signed or signed["state"] != "approved":
        raise HTTPException(409, "An outcome is recorded on a shortlisted prospect the client approved at its current content")
    now = clock(db)
    row.outcome, row.outcome_at, row.outcome_by, row.version, row.updated_at = body.outcome, now, user.id, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps the order of the outcomes and the approval they need: the client decided otherwise in between.
        db.rollback()
        raise HTTPException(409, "The prospect changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.prospect_outcome", brief, prospect_id=row.id, outcome=row.outcome)
    result = view(db, row)
    db.commit()
    return result


# --- Part two: drafts with numbered revisions, the rule-based scope check and the mark -----------------------------------------------
DRAFT_POLICY = "draft-scope/1"
QUOTE = re.compile(r"«([^»]+)»")
FIGURE = re.compile(r"[0-9]+(?:[.,][0-9]+)*%?")


class DraftBody(BaseModel):
    """A new draft; in the sandbox its wording is synthetic."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["outreach", "press_release", "statement"]
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=4000)


class AddDraft(DraftBody):
    """A new draft with its first revision; the request key makes a request sent twice one draft."""
    request_key: str = Field(min_length=8, max_length=96)


class ReviseDraft(BaseModel):
    """A new revision, made from the revision the editor read."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    base_revision: int = Field(ge=1)
    digest: str = Field(pattern=HEX)
    content: str = Field(min_length=1, max_length=4000)


class ReadDraft(BaseModel):
    """What a check or a mark names: the number of the revision read and its digest."""
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=1)
    digest: str = Field(pattern=HEX)


def draft_digest(draft, revision, content):
    """The same text gives the same digest on every run: the draft, the revision and what it says, in a fixed order."""
    return hashlib.sha256(json.dumps([DRAFT_POLICY, draft.tenant_id, draft.id, revision, content], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def approved_wording(db, brief):
    """The content of the current revision of every item of the brief: what the client approved before the handover. A run of
    whitespace counts as one space, so a line break of the draft is not a difference of wording."""
    return [" ".join(content.split()) for content in db.scalars(
        select(Revision.content).join(Item, (Item.tenant_id == Revision.tenant_id) & (Item.id == Revision.item_id))
        .where(Item.brief_id == brief.id, Revision.revision == Item.current_revision))]


def scope_findings(text, wording):
    """The rule of the scope check: every quote in « » and every figure of the draft must stand verbatim in the approved
    wording. What does not is listed once, in the order of the draft."""
    flat = " ".join(text.split())
    findings = []
    for found in sorted((*QUOTE.finditer(flat), *FIGURE.finditer(flat)), key=lambda match: match.start()):
        finding = {"kind": "quote" if found.re is QUOTE else "figure", "text": found.group(1) if found.re is QUOTE else found.group(0)}
        if finding["text"] and not any(finding["text"] in source for source in wording) and finding not in findings:
            findings.append(finding)
    return findings


def draft_of(db, brief, draft_id):
    """One draft of the brief, or 404 as for an id that exists nowhere."""
    row = db.scalar(select(Draft).where(Draft.tenant_id == brief.tenant_id, Draft.brief_id == brief.id, Draft.id == draft_id))
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def current_revision(db, row):
    return db.scalar(select(DraftRevision).where(DraftRevision.tenant_id == row.tenant_id, DraftRevision.draft_id == row.id, DraftRevision.revision == row.current_revision))


def read_of(db, row, body, action):
    """A check and a mark name the revision that is current, with its digest."""
    revision = current_revision(db, row)
    if body.revision != row.current_revision:
        raise HTTPException(409, f"The draft changed; read it again and {action} the revision that is current")
    if body.digest != revision.digest:
        raise HTTPException(409, "The digest sent is not the one of the revision read; read it again and name its digest")
    return revision


def draft_views(db, rows):
    """The views of drafts with what counts computed now: the newest check for the revision and digest that are current, and a
    mark that counts only while it names the revision that is current."""
    if not rows:
        return []
    tenant_id, ids = rows[0].tenant_id, [row.id for row in rows]
    history, runs = {}, {}
    for revision in db.scalars(select(DraftRevision).where(DraftRevision.tenant_id == tenant_id, DraftRevision.draft_id.in_(ids))
                               .order_by(DraftRevision.draft_id, DraftRevision.revision)):
        history.setdefault(revision.draft_id, []).append(revision)
    for check in db.scalars(select(ScopeCheck).where(ScopeCheck.tenant_id == tenant_id, ScopeCheck.draft_id.in_(ids))
                            .order_by(ScopeCheck.draft_id, ScopeCheck.seq)):
        runs.setdefault(check.draft_id, []).append(check)
    result = []
    for row in rows:
        revisions, checks = history.get(row.id, []), runs.get(row.id, [])
        digest = next((revision.digest for revision in revisions if revision.revision == row.current_revision), None)
        counting = [check for check in checks if check.revision == row.current_revision and check.digest == digest]
        result.append({
            "id": row.id, "tenant_id": row.tenant_id, "brief_id": row.brief_id, "kind": row.kind, "title": row.title, "author_id": row.author_id,
            "current_revision": row.current_revision, "digest": digest, "created_at": stamp(row.created_at), "updated_at": stamp(row.updated_at),
            "revisions": [{"revision": revision.revision, "content": revision.content, "digest": revision.digest, "author_id": revision.author_id,
                           "created_at": stamp(revision.created_at), "state": "current" if revision.revision == row.current_revision else "superseded"}
                          for revision in revisions],
            "checks": [{"id": check.id, "seq": check.seq, "revision": check.revision, "digest": check.digest, "result": check.result,
                        "findings": json.loads(check.findings), "by": check.checked_by, "created_at": stamp(check.created_at),
                        "counts": bool(counting) and check.id == counting[-1].id} for check in checks],
            "scope": counting[-1].result if counting else None,
            "checked": row.checked_revision == row.current_revision and row.checked_digest == digest,
            "checked_at": stamp(row.checked_at), "checked_by": row.checked_by,
        })
    return result


@router.get("/{brief_id}/drafts")
def list_drafts(tenant_id: str, brief_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(select(Draft).where(Draft.tenant_id == brief.tenant_id, Draft.brief_id == brief.id)
                      .order_by(Draft.kind, Draft.title, Draft.id)).all()
    return draft_views(db, rows)


@router.get("/{brief_id}/drafts/{draft_id}")
def read_draft(tenant_id: str, brief_id: str, draft_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return draft_views(db, [draft_of(db, fetch(db, membership, brief_id), draft_id)])[0]


@router.post("/{brief_id}/drafts", status_code=201)
def add_draft(tenant_id: str, brief_id: str, body: AddDraft, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    if brief.status != "handed_over":
        raise HTTPException(409, "The brief is still a draft; a draft is written after it is handed over")
    fingerprint = hashlib.sha256(json.dumps([brief.id, body.kind, body.title, body.content], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Draft).where(Draft.tenant_id == tenant_id, Draft.author_id == user.id, Draft.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different draft")
        return draft_views(db, [prior])[0]
    now = clock(db)
    row = Draft(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, kind=body.kind, title=body.title, author_id=user.id, current_revision=1,
                request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    db.add(row)
    try:
        # The draft stands first; its first revision follows it, as the database checks.
        db.flush()
        db.add(DraftRevision(id=new_id(), tenant_id=tenant_id, draft_id=row.id, revision=1, content=body.content,
                             digest=draft_digest(row, 1, body.content), author_id=user.id, created_at=now))
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first one is the draft.
        db.rollback()
        raise HTTPException(409, "The draft was already recorded") from None
    audit(db, membership, user, "influence.draft_added", brief, draft_id=row.id, kind=row.kind)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = draft_views(db, [row])[0]
    db.commit()
    return result


@router.post("/{brief_id}/drafts/{draft_id}/revisions", status_code=201)
def revise_draft(tenant_id: str, brief_id: str, draft_id: str, body: ReviseDraft, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = draft_of(db, brief, draft_id)
    revision = current_revision(db, row)
    if body.base_revision != row.current_revision:
        raise HTTPException(409, "The draft changed since it was read; read it again")
    if body.digest != revision.digest:
        raise HTTPException(409, "The digest sent is not the one of the revision read; read it again and revise from its digest")
    if body.content == revision.content:
        raise HTTPException(422, "The revision changes nothing")
    now = clock(db)
    number = row.current_revision + 1
    db.add(DraftRevision(id=new_id(), tenant_id=tenant_id, draft_id=row.id, revision=number, content=body.content,
                         digest=draft_digest(row, number, body.content), author_id=user.id, created_at=now))
    try:
        # The revision is written first; the pointer follows it, one step at a time, as the database checks.
        db.flush()
        row.current_revision, row.updated_at = number, now
        db.flush()
    except IntegrityError:
        # Another editor added the same revision number first; this one has to read again.
        db.rollback()
        raise HTTPException(409, "The draft was already changed") from None
    except DBAPIError:
        # The database itself requires the next number of a handed-over brief, written by this editor: the draft changed in between.
        db.rollback()
        raise HTTPException(409, "The draft changed since it was read; read it again") from None
    audit(db, membership, user, "influence.draft_revised", brief, draft_id=row.id, revision=number, base_revision=body.base_revision)
    result = draft_views(db, [row])[0]
    db.commit()
    return result


@router.post("/{brief_id}/drafts/{draft_id}/scope-checks", status_code=201)
def check_draft(tenant_id: str, brief_id: str, draft_id: str, body: ReadDraft, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The rule-based check of one revision. Its result is written once per request that says something new; the same check sent
    again gives the records that stand."""
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = draft_of(db, brief, draft_id)
    revision = read_of(db, row, body, "check")
    findings = scope_findings(revision.content, approved_wording(db, brief))
    result = "within_scope" if not findings else "outside_scope"
    standing = db.scalar(select(ScopeCheck).where(ScopeCheck.tenant_id == tenant_id, ScopeCheck.draft_id == row.id, ScopeCheck.revision == body.revision,
                                                 ScopeCheck.digest == body.digest).order_by(ScopeCheck.seq.desc()).limit(1))
    if standing and standing.result == result and json.loads(standing.findings) == findings:
        # The same check sent again gives the records that stand and writes nothing.
        return draft_views(db, [row])[0]
    now = clock(db)
    seq = (db.scalar(select(func.max(ScopeCheck.seq)).where(ScopeCheck.tenant_id == tenant_id, ScopeCheck.draft_id == row.id)) or 0) + 1
    db.add(ScopeCheck(id=new_id(), tenant_id=tenant_id, draft_id=row.id, seq=seq, revision=body.revision, digest=body.digest, result=result,
                      findings=json.dumps(findings, ensure_ascii=False), checked_by=user.id, created_at=now))
    try:
        db.flush()
    except IntegrityError:
        # Another check found this revision within scope first: one pass per revision.
        db.rollback()
        raise HTTPException(409, "This revision was already found within scope; read it again") from None
    except DBAPIError:
        # The database itself requires the revision that is current, with its digest: the draft changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "The draft changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.draft_checked", brief, draft_id=row.id, revision=body.revision, result=result)
    result_view = draft_views(db, [row])[0]
    db.commit()
    return result_view


@router.put("/{brief_id}/drafts/{draft_id}/checked")
def mark_draft(tenant_id: str, brief_id: str, draft_id: str, body: ReadDraft, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The mark «đã kiểm»: taken only when a check found the revision that is current within scope, and counting only while it
    names the revision that is current."""
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = draft_of(db, brief, draft_id)
    read_of(db, row, body, "mark")
    if row.checked_revision == body.revision and row.checked_digest == body.digest:
        raise HTTPException(422, "The draft is already marked as checked at this revision")
    passed = db.scalar(select(func.count()).select_from(ScopeCheck).where(
        ScopeCheck.tenant_id == tenant_id, ScopeCheck.draft_id == row.id, ScopeCheck.revision == body.revision,
        ScopeCheck.digest == body.digest, ScopeCheck.result == "within_scope"))
    if not passed:
        raise HTTPException(409, "A draft is marked as checked only when a check found its current revision within scope")
    now = clock(db)
    row.checked_revision, row.checked_digest, row.checked_at, row.checked_by, row.updated_at = body.revision, body.digest, now, user.id, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps what a mark names: the draft changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "The draft changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.draft_marked", brief, draft_id=row.id, revision=body.revision)
    result = draft_views(db, [row])[0]
    db.commit()
    return result


# --- Part three: the agreement file (rights, contract, price and fee) ------------------------------------------------------------
AGREEMENT_POLICY = "agreement-line/1"
LINE_FIELDS = ("consent_form", "consent_digest", "fee_amount", "fee_currency", "fee_unit")
CONTRACT_STEPS = {("drafted", "sent_outside"), ("sent_outside", "signed")}
SIGNED = "The agreement line is signed; it takes no new revision and no new approval"


class LineBody(BaseModel):
    """What a revision of an agreement line says; in the sandbox the consent form and the fee are synthetic. The form itself
    is not stored here: a revision names it and the digest of the copy the client was shown. The fee is written in digits, with
    an optional decimal part and no thousands separators, so it reads the same on every market."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    consent_form: str = Field(min_length=1, max_length=200)
    consent_digest: str = Field(pattern=HEX)
    fee_amount: str = Field(max_length=40, pattern=r"^[0-9]+(\.[0-9]{1,2})?$")
    fee_currency: str = Field(pattern=r"^[A-Z]{3}$")
    fee_unit: str = Field(min_length=1, max_length=80)


class AddLine(LineBody):
    """A new agreement line on a prospect, with its first revision; the request key makes a request sent twice one line."""
    prospect_id: str = Field(min_length=36, max_length=36)
    request_key: str = Field(min_length=8, max_length=96)


class ReviseLine(LineBody):
    """A new revision, made from the revision the editor read."""
    base_revision: int = Field(ge=1)
    digest: str = Field(pattern=HEX)


class StepContract(BaseModel):
    """A step of the contract, made from the revision that was read."""
    model_config = ConfigDict(extra="forbid")
    contract: Literal["sent_outside", "signed"]
    expected_revision: int = Field(ge=1)


def line_digest(row, revision, content):
    """The same content gives the same digest on every run: the line, the revision and what it says, in a fixed order."""
    fields = [content[field] for field in LINE_FIELDS]
    return hashlib.sha256(json.dumps([AGREEMENT_POLICY, row.tenant_id, row.id, revision, *fields], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def agreement_of(db, brief, agreement_id):
    """One agreement line of the brief, or 404 as for an id that exists nowhere."""
    row = db.scalar(select(Agreement).where(Agreement.tenant_id == brief.tenant_id, Agreement.brief_id == brief.id, Agreement.id == agreement_id))
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def line_revision(db, row):
    return db.scalar(select(AgreementRevision).where(AgreementRevision.tenant_id == row.tenant_id, AgreementRevision.agreement_id == row.id,
                                                     AgreementRevision.revision == row.current_revision))


def approval_counting(db, row, revision):
    """The approval that lets the contract be signed: the one for the revision that is current, with its digest."""
    return db.scalar(select(AgreementApproval).where(AgreementApproval.tenant_id == row.tenant_id, AgreementApproval.agreement_id == row.id,
                                                     AgreementApproval.revision == row.current_revision, AgreementApproval.digest == revision.digest))


def agreement_views(db, rows):
    """The views of agreement lines with what counts computed now: the approval for the revision and digest that are current."""
    if not rows:
        return []
    tenant_id, ids = rows[0].tenant_id, [row.id for row in rows]
    history, given = {}, {}
    for revision in db.scalars(select(AgreementRevision).where(AgreementRevision.tenant_id == tenant_id, AgreementRevision.agreement_id.in_(ids))
                               .order_by(AgreementRevision.agreement_id, AgreementRevision.revision)):
        history.setdefault(revision.agreement_id, []).append(revision)
    for approval in db.scalars(select(AgreementApproval).where(AgreementApproval.tenant_id == tenant_id, AgreementApproval.agreement_id.in_(ids))
                               .order_by(AgreementApproval.agreement_id, AgreementApproval.revision)):
        given.setdefault(approval.agreement_id, []).append(approval)
    result = []
    for row in rows:
        revisions, approvals = history.get(row.id, []), given.get(row.id, [])
        digest = next((revision.digest for revision in revisions if revision.revision == row.current_revision), None)
        counting = [approval for approval in approvals if approval.revision == row.current_revision and approval.digest == digest]
        result.append({
            "id": row.id, "tenant_id": row.tenant_id, "brief_id": row.brief_id, "prospect_id": row.prospect_id, "author_id": row.author_id,
            "current_revision": row.current_revision, "digest": digest, "contract": row.contract,
            "created_at": stamp(row.created_at), "updated_at": stamp(row.updated_at),
            "revisions": [{"revision": revision.revision, **{field: getattr(revision, field) for field in LINE_FIELDS}, "digest": revision.digest,
                           "author_id": revision.author_id, "created_at": stamp(revision.created_at),
                           "state": "current" if revision.revision == row.current_revision else "superseded"} for revision in revisions],
            "approvals": [{"id": approval.id, "revision": approval.revision, "digest": approval.digest, "by": approval.approver_id,
                           "at": stamp(approval.created_at), "counts": bool(counting) and approval.id == counting[-1].id} for approval in approvals],
            "approval": None if not counting else {"state": "approved", "by": counting[-1].approver_id, "at": stamp(counting[-1].created_at)},
        })
    return result


@router.get("/{brief_id}/agreements")
def list_agreements(tenant_id: str, brief_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(select(Agreement).where(Agreement.tenant_id == brief.tenant_id, Agreement.brief_id == brief.id)
                      .order_by(Agreement.prospect_id, Agreement.id)).all()
    return agreement_views(db, rows)


@router.get("/{brief_id}/agreements/{agreement_id}")
def read_agreement(tenant_id: str, brief_id: str, agreement_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return agreement_views(db, [agreement_of(db, fetch(db, membership, brief_id), agreement_id)])[0]


@router.post("/{brief_id}/agreements", status_code=201)
def add_agreement(tenant_id: str, brief_id: str, body: AddLine, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    if brief.status != "handed_over":
        raise HTTPException(409, "The brief is still a draft; an agreement line is written after it is handed over")
    # A line stands on a prospect of this brief; a prospect of another brief answers 404, as for an id that exists nowhere.
    prospect = prospect_of(db, brief, body.prospect_id)
    content = body.model_dump(include=set(LINE_FIELDS))
    fingerprint = hashlib.sha256(json.dumps([brief.id, prospect.id, *content.values()], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Agreement).where(Agreement.tenant_id == tenant_id, Agreement.author_id == user.id, Agreement.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different agreement line")
        return agreement_views(db, [prior])[0]
    now = clock(db)
    row = Agreement(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, prospect_id=prospect.id, author_id=user.id, current_revision=1,
                    contract="drafted", request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    db.add(row)
    try:
        # The line stands first; its first revision follows it, as the database checks.
        db.flush()
        db.add(AgreementRevision(id=new_id(), tenant_id=tenant_id, agreement_id=row.id, revision=1, **content,
                                 digest=line_digest(row, 1, content), author_id=user.id, created_at=now))
        db.flush()
    except DBAPIError as error:
        # The same key arrived twice at once; otherwise the database keeps the prospect of a brief that was handed over.
        db.rollback()
        raise HTTPException(409, "The agreement line was already recorded" if isinstance(error, IntegrityError)
                            else "The brief or the prospect changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.agreement_added", brief, agreement_id=row.id, prospect_id=row.prospect_id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = agreement_views(db, [row])[0]
    db.commit()
    return result


@router.post("/{brief_id}/agreements/{agreement_id}/revisions", status_code=201)
def revise_agreement(tenant_id: str, brief_id: str, agreement_id: str, body: ReviseLine, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = agreement_of(db, brief, agreement_id)
    revision = line_revision(db, row)
    if row.contract == "signed":
        raise HTTPException(409, SIGNED)
    if body.base_revision != row.current_revision:
        raise HTTPException(409, "The agreement line changed since it was read; read it again")
    if body.digest != revision.digest:
        raise HTTPException(409, "The digest sent is not the one of the revision read; read it again and revise from its digest")
    content = body.model_dump(include=set(LINE_FIELDS))
    if content == {field: getattr(revision, field) for field in LINE_FIELDS}:
        raise HTTPException(422, "The revision changes nothing")
    now = clock(db)
    number = row.current_revision + 1
    db.add(AgreementRevision(id=new_id(), tenant_id=tenant_id, agreement_id=row.id, revision=number, **content,
                             digest=line_digest(row, number, content), author_id=user.id, created_at=now))
    try:
        # The revision is written first; the pointer follows it, one step at a time, as the database checks.
        db.flush()
        row.current_revision, row.updated_at = number, now
        db.flush()
    except DBAPIError as error:
        # Another editor added the same revision number first; otherwise the database itself requires the next number of a
        # line that is not signed: the line changed in between.
        db.rollback()
        raise HTTPException(409, "The agreement line was already changed" if isinstance(error, IntegrityError)
                            else "The agreement line changed since it was read; read it again") from None
    audit(db, membership, user, "influence.agreement_revised", brief, agreement_id=row.id, revision=number, base_revision=body.base_revision)
    result = agreement_views(db, [row])[0]
    db.commit()
    return result


@router.post("/{brief_id}/agreements/{agreement_id}/approvals", status_code=201)
def approve_agreement(tenant_id: str, brief_id: str, agreement_id: str, body: ReadDraft, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The contact of the client approves a line by the number and the digest of its current revision. The same approval sent
    again gives the record that stands and writes nothing; an approval leaves no audit event."""
    membership = require_tenant(db, user, tenant_id)
    if membership.role != "client_viewer":
        # A route outside a role answers 404 here, as for an id that exists nowhere.
        raise HTTPException(404, NOT_FOUND)
    brief = fetch(db, membership, brief_id)
    row = agreement_of(db, brief, agreement_id)
    revision = line_revision(db, row)
    if row.contract == "signed":
        raise HTTPException(409, SIGNED)
    if body.revision != row.current_revision:
        raise HTTPException(409, "The agreement line changed; read it again and approve the revision that is current")
    if body.digest != revision.digest:
        raise HTTPException(409, "The digest sent is not the one of the revision read; read it again and name its digest")
    standing = db.scalar(select(AgreementApproval).where(AgreementApproval.tenant_id == tenant_id, AgreementApproval.agreement_id == row.id,
                                                         AgreementApproval.revision == body.revision))
    if standing:
        if standing.approver_id != user.id:
            raise HTTPException(409, "Another contact of the client already approved this revision")
        return agreement_views(db, [row])[0]
    now = clock(db)
    db.add(AgreementApproval(id=new_id(), tenant_id=tenant_id, agreement_id=row.id, revision=body.revision, digest=body.digest,
                             approver_id=user.id, created_at=now))
    try:
        db.flush()
    except DBAPIError as error:
        # Another session of the same contact approved this revision first; otherwise the database itself requires the revision
        # that is current, with its digest, on a line that is not signed: the line changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "This revision was already approved; read it again" if isinstance(error, IntegrityError)
                            else "The agreement line changed between the read and this write; read it again") from None
    result = agreement_views(db, [row])[0]
    db.commit()
    return result


@router.put("/{brief_id}/agreements/{agreement_id}/contract")
def record_contract(tenant_id: str, brief_id: str, agreement_id: str, body: StepContract, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The contract of a line goes drafted, then sent_outside, then signed. Signed is recorded only on a line the client approved
    at its current revision; a signed line takes no step back."""
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = agreement_of(db, brief, agreement_id)
    revision = line_revision(db, row)
    if body.expected_revision != row.current_revision:
        raise HTTPException(409, "The agreement line changed since it was read; read it again")
    if body.contract == row.contract:
        raise HTTPException(422, f"The contract of the line is already recorded as {body.contract}")
    if (row.contract, body.contract) not in CONTRACT_STEPS:
        raise HTTPException(409, "A contract goes from drafted to sent outside, then to signed; it never goes back")
    if body.contract == "signed" and not approval_counting(db, row, revision):
        raise HTTPException(409, "A contract is recorded as signed only on a line the client approved at its current revision")
    now = clock(db)
    row.contract, row.updated_at = body.contract, now
    try:
        db.flush()
    except DBAPIError:
        # The database itself requires the step and the approval of the revision that is current: the line changed in between.
        db.rollback()
        raise HTTPException(409, "The agreement line changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.agreement_contract", brief, agreement_id=row.id, contract=row.contract)
    result = agreement_views(db, [row])[0]
    db.commit()
    return result


# --- Part four: event tasks ---------------------------------------------------------------------------------------------------------
STAFF = ("editor", "admin", "owner")


class AddTask(BaseModel):
    """A new event task; in the sandbox its title is synthetic. The deadline carries its UTC offset; the staff member in
    charge is a staff member of the tenant. The request key makes a request sent twice one task."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=160)
    deadline: Moment
    assignee_id: str = Field(min_length=36, max_length=36)
    request_key: str = Field(min_length=8, max_length=96)


class ReassignTask(BaseModel):
    """Another staff member in charge, from the version that was read."""
    model_config = ConfigDict(extra="forbid")
    assignee_id: str = Field(min_length=36, max_length=36)
    expected_version: int = Field(ge=1)


class FinishTask(BaseModel):
    """The finish of a task, from the version that was read."""
    model_config = ConfigDict(extra="forbid")
    expected_version: int = Field(ge=1)


def instant(value):
    """The same instant on both arms: SQLite reads a timestamp without its zone, and that zone is UTC."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def assignee_of(db, tenant_id, assignee_id):
    """A staff member of this tenant, or 404 as for an id that exists nowhere. On PostgreSQL the membership of another
    user is read through a function of the database: the row policy of memberships lets an editor read their own only."""
    if db.get_bind().dialect.name == "postgresql":
        found = db.scalar(text("SELECT amc_acl.influence_staff(:t, :u)"), {"t": tenant_id, "u": assignee_id})
    else:
        membership = db.get(Membership, {"tenant_id": tenant_id, "user_id": assignee_id})
        found = membership is not None and membership.role in STAFF
    if not found:
        raise HTTPException(404, NOT_FOUND)


def task_of(db, brief, task_id):
    """One event task of the brief, or 404 as for an id that exists nowhere."""
    row = db.scalar(select(EventTask).where(EventTask.tenant_id == brief.tenant_id, EventTask.brief_id == brief.id, EventTask.id == task_id))
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def task_view(db, row, now):
    """The view of a task; whether it is overdue is computed now and stored nowhere."""
    return {
        "id": row.id, "tenant_id": row.tenant_id, "brief_id": row.brief_id, "title": row.title, "assignee_id": row.assignee_id,
        "deadline": stamp(row.deadline), "status": row.status, "overdue": row.status == "todo" and instant(row.deadline) < instant(now),
        "done_at": stamp(row.done_at), "done_by": row.done_by, "author_id": row.author_id, "version": row.version,
        "created_at": stamp(row.created_at), "updated_at": stamp(row.updated_at),
    }


def task_views(db, rows):
    now = clock(db)
    return [task_view(db, row, now) for row in rows]


@router.get("/{brief_id}/tasks")
def list_tasks(tenant_id: str, brief_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(select(EventTask).where(EventTask.tenant_id == brief.tenant_id, EventTask.brief_id == brief.id)
                      .order_by(EventTask.deadline, EventTask.id)).all()
    return task_views(db, rows)


@router.get("/{brief_id}/tasks/{task_id}")
def read_task(tenant_id: str, brief_id: str, task_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return task_views(db, [task_of(db, fetch(db, membership, brief_id), task_id)])[0]


@router.post("/{brief_id}/tasks", status_code=201)
def add_task(tenant_id: str, brief_id: str, body: AddTask, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    if brief.status != "handed_over":
        raise HTTPException(409, "The brief is still a draft; event tasks are planned after it is handed over")
    # The staff member in charge belongs to this tenant; an id of another scope answers 404, as for an id that exists nowhere.
    assignee_of(db, tenant_id, body.assignee_id)
    fingerprint = hashlib.sha256(json.dumps([brief.id, body.title, instant(body.deadline).isoformat(), body.assignee_id], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(EventTask).where(EventTask.tenant_id == tenant_id, EventTask.author_id == user.id, EventTask.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different event task")
        return task_views(db, [prior])[0]
    now = clock(db)
    row = EventTask(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, title=body.title, assignee_id=body.assignee_id, deadline=instant(body.deadline),
                    status="todo", author_id=user.id, version=1, request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    db.add(row)
    try:
        db.flush()
    except DBAPIError as error:
        # The same key arrived twice at once; otherwise the database keeps the brief and the staff member in charge.
        db.rollback()
        raise HTTPException(409, "The event task was already recorded" if isinstance(error, IntegrityError)
                            else "The brief or its staff changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.task_added", brief, task_id=row.id, assignee_id=row.assignee_id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = task_view(db, row, now)
    db.commit()
    return result


@router.put("/{brief_id}/tasks/{task_id}/assignee")
def reassign_task(tenant_id: str, brief_id: str, task_id: str, body: ReassignTask, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = task_of(db, brief, task_id)
    if row.status == "done":
        raise HTTPException(409, "The task is finished; it takes no change")
    if body.expected_version != row.version:
        raise HTTPException(409, "The task changed since it was read; read it again")
    assignee_of(db, tenant_id, body.assignee_id)
    if body.assignee_id == row.assignee_id:
        raise HTTPException(422, "The task is already assigned to this staff member")
    now = clock(db)
    row.assignee_id, row.version, row.updated_at = body.assignee_id, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps the step of the version and the staff member in charge: the task changed in between.
        db.rollback()
        raise HTTPException(409, "The task changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.task_reassigned", brief, task_id=row.id, assignee_id=row.assignee_id, version=row.version)
    result = task_view(db, row, now)
    db.commit()
    return result


@router.put("/{brief_id}/tasks/{task_id}/done")
def finish_task(tenant_id: str, brief_id: str, task_id: str, body: FinishTask, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A task is finished once, with the time and the author of the finish; it never goes back."""
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = task_of(db, brief, task_id)
    if row.status == "done":
        raise HTTPException(409, "The task is already finished; it takes no change")
    if body.expected_version != row.version:
        raise HTTPException(409, "The task changed since it was read; read it again")
    now = clock(db)
    row.status, row.done_at, row.done_by, row.version, row.updated_at = "done", now, user.id, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps that a task is finished once and by the staff member who finishes it: the task changed in between.
        db.rollback()
        raise HTTPException(409, "The task changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.task_done", brief, task_id=row.id, version=row.version)
    result = task_view(db, row, now)
    db.commit()
    return result


# --- Part five: outcomes ------------------------------------------------------------------------------------------------------------
COUNTS = ("reach", "views", "interactions", "reposts")


class OutcomeBody(BaseModel):
    """A declared outcome of a brief: where and when a post was published, the declared figures, and the source of the figures
    with its date. The outcome is about one prospect or one draft of the brief. In the sandbox the address and the figures are
    synthetic; the address is text and is never loaded."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prospect_id: str | None = Field(default=None, min_length=36, max_length=36)
    draft_id: str | None = Field(default=None, min_length=36, max_length=36)
    post_address: str = Field(min_length=1, max_length=240)
    posted_on: Day
    reach: int = Field(ge=0, le=1_000_000_000_000)
    views: int = Field(ge=0, le=1_000_000_000_000)
    interactions: int = Field(ge=0, le=1_000_000_000_000)
    reposts: int = Field(ge=0, le=1_000_000_000_000)
    source: str = Field(min_length=1, max_length=160)
    source_date: Day
    request_key: str = Field(min_length=8, max_length=96)

    @model_validator(mode="after")
    def one_subject(self):
        if (self.prospect_id is None) == (self.draft_id is None):
            raise ValueError("An outcome is about one prospect or one draft")
        return self


class ReconcileOutcome(BaseModel):
    """The digest of the receipt that reconciles a declared outcome, from the version that was read."""
    model_config = ConfigDict(extra="forbid")
    receipt_digest: str = Field(pattern=HEX)
    expected_version: int = Field(ge=1)


class WithdrawOutcome(BaseModel):
    """The reason of the withdrawal of a declared outcome that was recorded wrong, from the version that was read. The outcome
    is then declared again; a reason is 1 to 240 characters once trimmed."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reason: str = Field(min_length=1, max_length=240)
    expected_version: int = Field(ge=1)


def subject_of(db, brief, prospect_id, draft_id):
    """The prospect or the draft an outcome is about: it must belong to this brief, or 404 as for an id that exists nowhere.
    A filter that names both is the subject of no outcome."""
    if (prospect_id is None) == (draft_id is None):
        raise HTTPException(422, "An outcome is about one subject: name a prospect or a draft")
    model, wanted = (Prospect, prospect_id) if prospect_id is not None else (Draft, draft_id)
    found = db.scalar(select(model).where(model.tenant_id == brief.tenant_id, model.brief_id == brief.id, model.id == wanted))
    if not found:
        raise HTTPException(404, NOT_FOUND)
    return wanted


def outcomes_of(db, brief, prospect_id, draft_id):
    """The outcomes of a brief, narrowed to one subject when a filter names one."""
    query = select(Measure).where(Measure.tenant_id == brief.tenant_id, Measure.brief_id == brief.id)
    if prospect_id is not None or draft_id is not None:
        column = Measure.prospect_id if prospect_id is not None else Measure.draft_id
        query = query.where(column == subject_of(db, brief, prospect_id, draft_id))
    return query


def outcome_of(db, brief, outcome_id):
    """One outcome of the brief, or 404 as for an id that exists nowhere."""
    row = db.scalar(select(Measure).where(Measure.tenant_id == brief.tenant_id, Measure.brief_id == brief.id, Measure.id == outcome_id))
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def outcome_view(row):
    """The view of one outcome; it holds no total: totals are computed when they are read."""
    return {
        "id": row.id, "tenant_id": row.tenant_id, "brief_id": row.brief_id, "prospect_id": row.prospect_id, "draft_id": row.draft_id,
        "post_address": row.post_address, "posted_on": row.posted_on.isoformat(), "source": row.source, "source_date": row.source_date.isoformat(),
        **{count: getattr(row, count) for count in COUNTS},
        "status": row.status, "receipt_digest": row.receipt_digest, "reconciled_at": stamp(row.reconciled_at), "reconciled_by": row.reconciled_by,
        "withdraw_reason": row.withdraw_reason, "withdrawn_at": stamp(row.withdrawn_at), "withdrawn_by": row.withdrawn_by,
        "author_id": row.author_id, "version": row.version, "created_at": stamp(row.created_at), "updated_at": stamp(row.updated_at),
    }


def totals(rows, status):
    """The figures of the outcomes in one status, added now; nothing of it is stored."""
    chosen = [row for row in rows if row.status == status]
    return {"count": len(chosen)} | {count: sum(getattr(row, count) for row in chosen) for count in COUNTS}


@router.get("/{brief_id}/outcomes")
def list_outcomes(tenant_id: str, brief_id: str, prospect_id: str | None = None, draft_id: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(outcomes_of(db, brief, prospect_id, draft_id).order_by(Measure.posted_on, Measure.id)).all()
    return [outcome_view(row) for row in rows]


@router.get("/{brief_id}/outcomes/summary")
def summarize_outcomes(tenant_id: str, brief_id: str, prospect_id: str | None = None, draft_id: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The totals of the outcomes of a brief, computed at the read and stored nowhere; reconciled figures are told from declared ones."""
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(outcomes_of(db, brief, prospect_id, draft_id)).all()
    return {"computed_at": stamp(clock(db)), "reconciled": totals(rows, "reconciled"), "declared": totals(rows, "declared")}


@router.get("/{brief_id}/outcomes/{outcome_id}")
def read_outcome(tenant_id: str, brief_id: str, outcome_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return outcome_view(outcome_of(db, fetch(db, membership, brief_id), outcome_id))


@router.post("/{brief_id}/outcomes", status_code=201)
def add_outcome(tenant_id: str, brief_id: str, body: OutcomeBody, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    if brief.status != "handed_over":
        raise HTTPException(409, "The brief is still a draft; outcomes are measured after it is handed over")
    # The subject belongs to this brief; an id of another scope answers 404, as for an id that exists nowhere.
    subject_of(db, brief, body.prospect_id, body.draft_id)
    if body.source_date < body.posted_on:
        raise HTTPException(422, "The source of the figures cannot be older than the post it measures")
    fingerprint = hashlib.sha256(json.dumps([brief.id, body.prospect_id, body.draft_id, body.post_address, body.posted_on.isoformat(), body.reach, body.views,
                                             body.interactions, body.reposts, body.source, body.source_date.isoformat()], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Measure).where(Measure.tenant_id == tenant_id, Measure.author_id == user.id, Measure.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different outcome")
        return outcome_view(prior)
    now = clock(db)
    row = Measure(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, prospect_id=body.prospect_id, draft_id=body.draft_id, post_address=body.post_address,
                  posted_on=body.posted_on, reach=body.reach, views=body.views, interactions=body.interactions, reposts=body.reposts,
                  source=body.source, source_date=body.source_date, status="declared", author_id=user.id, version=1,
                  request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    db.add(row)
    try:
        db.flush()
    except DBAPIError as error:
        # The same key arrived twice at once; otherwise the database keeps the brief and the subject of the outcome.
        db.rollback()
        raise HTTPException(409, "The outcome was already recorded" if isinstance(error, IntegrityError)
                            else "The brief or its subject changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.outcome_added", brief, outcome_id=row.id, status=row.status)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = outcome_view(row)
    db.commit()
    return result


@router.put("/{brief_id}/outcomes/{outcome_id}/receipt")
def reconcile_outcome(tenant_id: str, brief_id: str, outcome_id: str, body: ReconcileOutcome, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """An outcome is reconciled once, with the digest of its receipt; it never goes back to declared."""
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = outcome_of(db, brief, outcome_id)
    if row.status == "reconciled":
        raise HTTPException(409, "The outcome is already reconciled; it takes no change")
    if row.status == "withdrawn":
        raise HTTPException(409, "A withdrawn outcome takes no change; declare the outcome again")
    if body.expected_version != row.version:
        raise HTTPException(409, "The outcome changed since it was read; read it again")
    now = clock(db)
    row.status, row.receipt_digest, row.reconciled_at, row.reconciled_by, row.version, row.updated_at = "reconciled", body.receipt_digest, now, user.id, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps that an outcome is reconciled once and by the staff member who reconciles it: the outcome changed in between.
        db.rollback()
        raise HTTPException(409, "The outcome changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.outcome_reconciled", brief, outcome_id=row.id, version=row.version)
    result = outcome_view(row)
    db.commit()
    return result


@router.put("/{brief_id}/outcomes/{outcome_id}/withdraw")
def withdraw_outcome(tenant_id: str, brief_id: str, outcome_id: str, body: WithdrawOutcome, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A declared outcome is withdrawn once, by staff, with a reason (decision of run 106: a wrong outcome is never edited, it is
    withdrawn and declared again). It stays readable, counts in no total and takes no change; a reconciled outcome is not withdrawn."""
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id)
    row = outcome_of(db, brief, outcome_id)
    if row.status == "withdrawn":
        raise HTTPException(409, "The outcome is already withdrawn; it takes no change")
    if row.status == "reconciled":
        raise HTTPException(409, "A reconciled outcome is not withdrawn; it keeps its receipt")
    if body.expected_version != row.version:
        raise HTTPException(409, "The outcome changed since it was read; read it again")
    now = clock(db)
    row.status, row.withdraw_reason, row.withdrawn_at, row.withdrawn_by, row.version, row.updated_at = "withdrawn", body.reason, now, user.id, row.version + 1, now
    try:
        db.flush()
    except DBAPIError:
        # The database keeps that an outcome is withdrawn once and by the staff member who withdraws it: the outcome changed in between.
        db.rollback()
        raise HTTPException(409, "The outcome changed between the read and this write; read it again") from None
    audit(db, membership, user, "influence.outcome_withdrawn", brief, outcome_id=row.id, version=row.version)
    result = outcome_view(row)
    db.commit()
    return result

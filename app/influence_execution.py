"""PR & Influence beyond the acceptance signal (AD-60). Part one: the research list and the shortlist of a brief that was
handed over. Staff record prospects of three kinds (a KOL, a KOC, a media outlet) with what is known about them; the contact
of the client approves or rejects a shortlisted prospect by naming the version and the digest of the content read, so an edit
makes every earlier decision stop counting; whether a prospect is approved is computed when it is read, never stored. Staff
then record what happened outside (contacted, then agreed or declined), on a shortlisted prospect the client approved at its
current content. Part two: drafts of the brief with numbered revisions, a check by rule that every quote and every figure of
a draft stands verbatim in the wording the client approved, and the mark «đã kiểm», taken only after a check found the
revision that is current within scope. The product sends nothing and pays nothing."""

import hashlib
import json
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .influence import HEX, audit, clock, fetch, stamp
from .influence_execution_models import FINAL, STEPS
from .influence_execution_models import InfluenceDecision as Decision
from .influence_execution_models import InfluenceDraft as Draft
from .influence_execution_models import InfluenceDraftRevision as DraftRevision
from .influence_execution_models import InfluenceProspect as Prospect
from .influence_execution_models import InfluenceScopeCheck as ScopeCheck
from .influence_models import InfluenceItem as Item
from .influence_models import InfluenceRevision as Revision
from .models import User, new_id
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

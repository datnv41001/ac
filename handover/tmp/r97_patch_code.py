"""Run 97: the code of AD-60 part five (outcomes): the model and its SQLite guards, the routes, the migration wiring.
Every anchor is asserted to match exactly once. Usage: r97_patch_code.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def patch(path, swaps):
    s = path.read_text(encoding="utf-8")
    for old, new in swaps:
        assert s.count(old) == 1, (path.name, old[:70], s.count(old))
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8", newline="")
    print("patched", path.name)


MODEL = '''    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceOutcome(Base):
    """One declared outcome of a brief that was handed over (part five): about a prospect or a draft, with the source of its
    figures; reconciled with the digest of a receipt. Totals are computed when they are read."""

    __tablename__ = "influence_outcomes"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        ForeignKeyConstraint(["tenant_id", "prospect_id"], ["influence_prospects.tenant_id", "influence_prospects.id"]),
        ForeignKeyConstraint(["tenant_id", "draft_id"], ["influence_drafts.tenant_id", "influence_drafts.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("(prospect_id IS NULL) <> (draft_id IS NULL)", name="influence_outcomes_subject"),
        CheckConstraint("length(trim(post_address)) > 0 AND length(trim(source)) > 0", name="influence_outcomes_text"),
        CheckConstraint("reach >= 0 AND views >= 0 AND interactions >= 0 AND reposts >= 0", name="influence_outcomes_figures"),
        CheckConstraint("source_date >= posted_on", name="influence_outcomes_dates"),
        CheckConstraint("status IN ('declared','reconciled')", name="influence_outcomes_status"),
        CheckConstraint("(status = 'reconciled' AND receipt_digest IS NOT NULL AND reconciled_at IS NOT NULL AND reconciled_by IS NOT NULL)"
                        " OR (status = 'declared' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL)",
                        name="influence_outcomes_receipt"),
        CheckConstraint("version > 0", name="influence_outcomes_version"),
        CheckConstraint("length(request_digest) = 64", name="influence_outcomes_request"),
        Index("ix_influence_outcomes_brief", "tenant_id", "brief_id", "posted_on"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    prospect_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    draft_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    post_address: Mapped[str] = mapped_column(String(240))
    posted_on: Mapped[date] = mapped_column(Date)
    reach: Mapped[int] = mapped_column(BigInteger)
    views: Mapped[int] = mapped_column(BigInteger)
    interactions: Mapped[int] = mapped_column(BigInteger)
    reposts: Mapped[int] = mapped_column(BigInteger)
    source: Mapped[str] = mapped_column(String(160))
    source_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10))
    receipt_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reconciled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reconciled_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    version: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


CONTENT = ("name", "outlet",'''
END_TASK = '''    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


CONTENT = ("name", "outlet",'''

GUARDS = '''    """CREATE TRIGGER IF NOT EXISTS influence_event_task_kept BEFORE DELETE ON influence_event_tasks
       BEGIN SELECT RAISE(ABORT,'An event task is never removed'); END""",
)

# Outcomes (part five). Mirrored in the order PostgreSQL fires its triggers (by name): the rules that need no actor; who
# declares or reconciles an outcome (staff) and the author of a reconcile are kept by the application on this branch.
OUTCOME_GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_first BEFORE INSERT ON influence_outcomes
       WHEN NEW.version <> 1 OR NEW.status <> 'declared' OR NEW.receipt_digest IS NOT NULL OR NEW.reconciled_at IS NOT NULL OR NEW.reconciled_by IS NOT NULL
         OR NEW.reach < 0 OR NEW.views < 0 OR NEW.interactions < 0 OR NEW.reposts < 0
         OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='handed_over')
         OR NOT ((NEW.prospect_id IS NOT NULL AND NEW.draft_id IS NULL
                  AND EXISTS (SELECT 1 FROM influence_prospects p WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.prospect_id AND p.brief_id=NEW.brief_id))
             OR (NEW.draft_id IS NOT NULL AND NEW.prospect_id IS NULL
                 AND EXISTS (SELECT 1 FROM influence_drafts d WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.draft_id AND d.brief_id=NEW.brief_id)))
       BEGIN SELECT RAISE(ABORT,'An outcome starts declared, at its first version, on a brief that was handed over, about a prospect or a draft of that brief'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_fixed BEFORE UPDATE ON influence_outcomes
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id
         OR NEW.prospect_id IS NOT OLD.prospect_id OR NEW.draft_id IS NOT OLD.draft_id
         OR NEW.post_address IS NOT OLD.post_address OR NEW.posted_on IS NOT OLD.posted_on
         OR NEW.reach IS NOT OLD.reach OR NEW.views IS NOT OLD.views OR NEW.interactions IS NOT OLD.interactions OR NEW.reposts IS NOT OLD.reposts
         OR NEW.source IS NOT OLD.source OR NEW.source_date IS NOT OLD.source_date OR NEW.author_id IS NOT OLD.author_id
         OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An outcome keeps its post, its figures, its source, its author and its request'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_changed BEFORE UPDATE ON influence_outcomes
       WHEN NEW.status IS OLD.status AND NEW.receipt_digest IS OLD.receipt_digest AND NEW.reconciled_at IS OLD.reconciled_at AND NEW.reconciled_by IS OLD.reconciled_by
       BEGIN SELECT RAISE(ABORT,'A change of an outcome changes something'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_version BEFORE UPDATE ON influence_outcomes
       WHEN NEW.version IS NOT OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Every change of an outcome moves its version by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_open BEFORE UPDATE ON influence_outcomes
       WHEN (NEW.status IS NOT OLD.status OR NEW.receipt_digest IS NOT OLD.receipt_digest OR NEW.reconciled_at IS NOT OLD.reconciled_at
             OR NEW.reconciled_by IS NOT OLD.reconciled_by)
         AND OLD.status = 'reconciled'
       BEGIN SELECT RAISE(ABORT,'A reconciled outcome takes no change'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_together BEFORE UPDATE ON influence_outcomes
       WHEN NEW.status IS OLD.status AND (NEW.receipt_digest IS NOT OLD.receipt_digest OR NEW.reconciled_at IS NOT OLD.reconciled_at
                                          OR NEW.reconciled_by IS NOT OLD.reconciled_by)
       BEGIN SELECT RAISE(ABORT,'The receipt of an outcome is written with its reconcile'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_reconcile BEFORE UPDATE ON influence_outcomes
       WHEN NEW.status IS NOT OLD.status
         AND NOT (OLD.status = 'declared' AND NEW.status = 'reconciled' AND NEW.receipt_digest IS NOT NULL
                  AND NEW.reconciled_at IS NOT NULL AND NEW.reconciled_by IS NOT NULL)
       BEGIN SELECT RAISE(ABORT,'An outcome is reconciled once, with the digest of its receipt; it never goes back to declared'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_digest BEFORE UPDATE ON influence_outcomes
       WHEN NEW.receipt_digest IS NOT OLD.receipt_digest
         AND NOT (length(NEW.receipt_digest) = 64 AND NEW.receipt_digest NOT GLOB '*[^0-9a-f]*')
       BEGIN SELECT RAISE(ABORT,'The digest of a receipt is 64 lowercase hex digits'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_kept BEFORE DELETE ON influence_outcomes
       BEGIN SELECT RAISE(ABORT,'An outcome is never removed'); END""",
)
'''
END_GUARDS = '''    """CREATE TRIGGER IF NOT EXISTS influence_event_task_kept BEFORE DELETE ON influence_event_tasks
       BEGIN SELECT RAISE(ABORT,'An event task is never removed'); END""",
)
'''

patch(repo / "app" / "influence_execution_models.py", [
    ('Part four: the event tasks of a brief, finished once, overdue only as read."""',
     'Part four: the event tasks of a brief, finished once, overdue only as read; part five: the outcomes of a brief, reconciled once with the\n digest of a receipt and summed only as read."""'),
    ("from datetime import datetime\n\nfrom sqlalchemy import (CheckConstraint, DateTime, ForeignKey,",
     "from datetime import date, datetime\n\nfrom sqlalchemy import (BigInteger, CheckConstraint, Date, DateTime, ForeignKey,"),
    (END_TASK, MODEL),
    (END_GUARDS, GUARDS),
    ("        for guard in GUARDS + DRAFT_GUARDS + AGREEMENT_GUARDS + TASK_GUARDS:", "        for guard in GUARDS + DRAFT_GUARDS + AGREEMENT_GUARDS + TASK_GUARDS + OUTCOME_GUARDS:"),
    ('           "InfluenceAgreement", "InfluenceAgreementRevision", "InfluenceAgreementApproval", "InfluenceEventTask"]',
     '           "InfluenceAgreement", "InfluenceAgreementRevision", "InfluenceAgreementApproval", "InfluenceEventTask", "InfluenceOutcome"]'),
])

ROUTES = '''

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
    posted_on: date
    reach: int = Field(ge=0, le=1_000_000_000_000)
    views: int = Field(ge=0, le=1_000_000_000_000)
    interactions: int = Field(ge=0, le=1_000_000_000_000)
    reposts: int = Field(ge=0, le=1_000_000_000_000)
    source: str = Field(min_length=1, max_length=160)
    source_date: date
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
    query = select(Outcome).where(Outcome.tenant_id == brief.tenant_id, Outcome.brief_id == brief.id)
    if prospect_id is not None or draft_id is not None:
        column = Outcome.prospect_id if prospect_id is not None else Outcome.draft_id
        query = query.where(column == subject_of(db, brief, prospect_id, draft_id))
    return query


def outcome_of(db, brief, outcome_id):
    """One outcome of the brief, or 404 as for an id that exists nowhere."""
    row = db.scalar(select(Outcome).where(Outcome.tenant_id == brief.tenant_id, Outcome.brief_id == brief.id, Outcome.id == outcome_id))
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
    rows = db.scalars(outcomes_of(db, brief, prospect_id, draft_id).order_by(Outcome.posted_on, Outcome.id)).all()
    return [outcome_view(row) for row in rows]


@router.get("/{brief_id}/outcomes/summary")
def summarize_outcomes(tenant_id: str, brief_id: str, prospect_id: str | None = None, draft_id: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The totals of the outcomes of a brief, computed at the read and stored nowhere; reconciled figures are told from declared ones."""
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    rows = db.scalars(outcomes_of(db, brief, prospect_id, draft_id)).all()
    return {"computed_at": stamp(clock(db)), "reconciled": totals(rows, "reconciled"), "declared": totals(rows, "declared")}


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
    prior = db.scalar(select(Outcome).where(Outcome.tenant_id == tenant_id, Outcome.author_id == user.id, Outcome.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different outcome")
        return outcome_view(prior)
    now = clock(db)
    row = Outcome(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, prospect_id=body.prospect_id, draft_id=body.draft_id, post_address=body.post_address,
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
'''
ROUTES_END = '''    audit(db, membership, user, "influence.task_done", brief, task_id=row.id, version=row.version)
    result = task_view(db, row, now)
    db.commit()
    return result
'''
assert ROUTES_END in (repo / "app" / "influence_execution.py").read_text(encoding="utf-8")
patch(repo / "app" / "influence_execution.py", [
    ("from datetime import timezone\n", "from datetime import date, timezone\n"),
    ("from pydantic import AwareDatetime, BaseModel, ConfigDict, Field\n", "from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator\n"),
    ("from .influence_execution_models import InfluenceEventTask as EventTask\n",
     "from .influence_execution_models import InfluenceEventTask as EventTask\nfrom .influence_execution_models import InfluenceOutcome as Outcome\n"),
    (ROUTES_END, ROUTES_END + ROUTES),
])

patch(repo / "migrations" / "apply.py", [
    ('''        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,)]:
            conn.execute((HERE / "influence" / "005_event_tasks.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,), (5,)]:
''', '''        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,)]:
            conn.execute((HERE / "influence" / "005_event_tasks.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,), (5,)]:
            conn.execute((HERE / "influence" / "006_outcomes.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,), (5,), (6,)]:
'''),
])
patch(repo / "migrations" / "influence_contract.py", [
    ('"""The influence line is installed whole when its own version table exists and holds versions 1, 2, 3, 4 and 5."""',
     '"""The influence line is installed whole when its own version table exists and holds versions 1, 2, 3, 4, 5 and 6."""'),
    ("== [1, 2, 3, 4, 5]", "== [1, 2, 3, 4, 5, 6]"),
])

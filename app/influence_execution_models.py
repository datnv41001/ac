"""PR & Influence beyond the acceptance signal (AD-60): prospects, the decisions of the client on them and their outcomes (part one),
and drafts with numbered revisions and the scope checks of the client-approved wording (part two). Every change of a prospect or
of a draft moves its revision by one; the decision or the check that counts is the newest one for the content that is current, so
an edit makes every earlier one stop counting. Decisions, revisions and checks take inserts only; the steps of the list, of the
outcome, of the pointer and of the mark move one at a time."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, event, text)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id

KINDS = ("kol", "koc", "media")
FINAL = ("agreed", "declined")
# The steps an outcome takes: nothing to contacted, then contacted to agreed or to declined.
STEPS = {(None, "contacted"), ("contacted", "agreed"), ("contacted", "declined")}


class InfluenceProspect(Base):
    __tablename__ = "influence_prospects"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("kind IN ('kol','koc','media')", name="influence_prospects_kind"),
        CheckConstraint("status IN ('researched','shortlisted')", name="influence_prospects_status"),
        CheckConstraint("version > 0", name="influence_prospects_version"),
        CheckConstraint("outcome IS NULL OR outcome IN ('contacted','agreed','declined')", name="influence_prospects_outcome"),
        CheckConstraint("(outcome IS NULL AND outcome_at IS NULL AND outcome_by IS NULL) OR (outcome IS NOT NULL AND outcome_at IS NOT NULL AND outcome_by IS NOT NULL)",
                        name="influence_prospects_outcome_named"),
        CheckConstraint("length(trim(name)) > 0 AND length(trim(outlet)) > 0 AND length(trim(topic)) > 0 AND length(trim(region)) > 0"
                        " AND length(trim(language)) > 0 AND length(trim(audience)) > 0 AND length(trim(fee)) > 0"
                        " AND length(trim(source_note)) > 0 AND length(trim(fit_reason)) > 0", name="influence_prospects_content"),
        CheckConstraint("length(request_digest) = 64 AND length(content_digest) = 64", name="influence_prospects_digest"),
        Index("ix_influence_prospects_brief", "tenant_id", "brief_id", "status"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(8))
    name: Mapped[str] = mapped_column(String(160))
    outlet: Mapped[str] = mapped_column(String(120))
    topic: Mapped[str] = mapped_column(String(160))
    region: Mapped[str] = mapped_column(String(80))
    language: Mapped[str] = mapped_column(String(32))
    audience: Mapped[str] = mapped_column(String(80))
    fee: Mapped[str] = mapped_column(String(80))
    source_note: Mapped[str] = mapped_column(String(400))
    fit_reason: Mapped[str] = mapped_column(String(400))
    status: Mapped[str] = mapped_column(String(12))
    version: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String(12), nullable=True)
    outcome_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    outcome_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    content_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceDecision(Base):
    __tablename__ = "influence_prospect_decisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "prospect_id"], ["influence_prospects.tenant_id", "influence_prospects.id"]),
        UniqueConstraint("tenant_id", "prospect_id", "seq"),
        CheckConstraint("seq > 0", name="influence_prospect_decisions_seq"),
        CheckConstraint("decision IN ('approved','rejected')", name="influence_prospect_decisions_name"),
        CheckConstraint("prospect_version > 0", name="influence_prospect_decisions_version"),
        CheckConstraint("decision <> 'rejected' OR coalesce(length(trim(reason)), 0) > 0", name="influence_prospect_decisions_reason"),
        CheckConstraint("length(digest) = 64", name="influence_prospect_decisions_digest"),
        Index("ix_influence_prospect_decisions_prospect", "tenant_id", "prospect_id", "seq"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    prospect_id: Mapped[str] = mapped_column(String(36))
    seq: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(12))
    prospect_version: Mapped[int] = mapped_column(Integer)
    digest: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str | None] = mapped_column(String(400), nullable=True)
    decider_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceDraft(Base):
    """A draft of a brief that was handed over; the pointer names the revision that is current and the mark the revision a
    check found within scope. Whether the mark counts is computed when the draft is read."""

    __tablename__ = "influence_drafts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("kind IN ('outreach','press_release','statement')", name="influence_drafts_kind"),
        CheckConstraint("current_revision > 0", name="influence_drafts_revision"),
        CheckConstraint("(checked_revision IS NULL AND checked_digest IS NULL AND checked_at IS NULL AND checked_by IS NULL)"
                        " OR (checked_revision IS NOT NULL AND checked_revision > 0 AND checked_digest IS NOT NULL"
                        " AND checked_at IS NOT NULL AND checked_by IS NOT NULL)", name="influence_drafts_mark"),
        CheckConstraint("length(request_digest) = 64 AND length(coalesce(checked_digest, request_digest)) = 64", name="influence_drafts_digest"),
        Index("ix_influence_drafts_brief", "tenant_id", "brief_id", "kind"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(160))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    current_revision: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    checked_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checked_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceDraftRevision(Base):
    __tablename__ = "influence_draft_revisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "draft_id"], ["influence_drafts.tenant_id", "influence_drafts.id"]),
        UniqueConstraint("tenant_id", "draft_id", "revision"),
        CheckConstraint("revision > 0", name="influence_draft_revisions_number"),
        CheckConstraint("length(trim(content)) > 0", name="influence_draft_revisions_content"),
        CheckConstraint("length(digest) = 64", name="influence_draft_revisions_digest"),
        Index("ix_influence_draft_revisions_draft", "tenant_id", "draft_id", "revision"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    draft_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceScopeCheck(Base):
    """One run of the rule on one revision of a draft; whether it counts for the draft is computed when the draft is read."""

    __tablename__ = "influence_scope_checks"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "draft_id"], ["influence_drafts.tenant_id", "influence_drafts.id"]),
        UniqueConstraint("tenant_id", "draft_id", "seq"),
        CheckConstraint("seq > 0 AND revision > 0", name="influence_scope_checks_number"),
        CheckConstraint("result IN ('within_scope','outside_scope')", name="influence_scope_checks_result"),
        CheckConstraint("length(digest) = 64", name="influence_scope_checks_digest"),
        CheckConstraint("CASE WHEN result = 'within_scope' THEN findings = '[]' ELSE findings <> '[]' END", name="influence_scope_checks_findings"),
        Index("ix_influence_scope_checks_draft", "tenant_id", "draft_id", "seq"),
        Index("uq_influence_scope_checks_pass", "tenant_id", "draft_id", "revision", unique=True,
              postgresql_where=text("result = 'within_scope'"), sqlite_where=text("result = 'within_scope'")),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    draft_id: Mapped[str] = mapped_column(String(36))
    seq: Mapped[int] = mapped_column(Integer)
    revision: Mapped[int] = mapped_column(Integer)
    digest: Mapped[str] = mapped_column(String(64))
    result: Mapped[str] = mapped_column(String(16))
    findings: Mapped[str] = mapped_column(Text)
    checked_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


CONTENT = ("name", "outlet", "topic", "region", "language", "audience", "fee", "source_note", "fit_reason")
_CHANGED = " OR ".join(f"NEW.{field} IS NOT OLD.{field}" for field in CONTENT)

# SQLite has no row policies, grants or triggers written in PL/pgSQL: these guards repeat the rules of the PostgreSQL migration
# that need no actor (the actor is checked by the application on this branch). The digest itself is set by the application on
# both branches. They read other tables, so they are installed once every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_prospect_first BEFORE INSERT ON influence_prospects
       WHEN NEW.version <> 1 OR NEW.status <> 'researched' OR NEW.outcome IS NOT NULL OR NEW.outcome_at IS NOT NULL OR NEW.outcome_by IS NOT NULL
         OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='handed_over')
       BEGIN SELECT RAISE(ABORT,'A prospect starts as researched, at its first version, in a brief that was handed over'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_prospect_fixed BEFORE UPDATE ON influence_prospects
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id OR NEW.kind IS NOT OLD.kind
         OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
         OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A prospect keeps its brief, its kind, its author and its request'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_prospect_version BEFORE UPDATE ON influence_prospects
       WHEN NEW.version IS NOT OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Every change of a prospect moves its version by one'); END""",
    f"""CREATE TRIGGER IF NOT EXISTS influence_prospect_digest BEFORE UPDATE ON influence_prospects
       WHEN ({_CHANGED}) <> (NEW.content_digest IS NOT OLD.content_digest)
       BEGIN SELECT RAISE(ABORT,'The digest of a prospect moves with its content'); END""",
    f"""CREATE TRIGGER IF NOT EXISTS influence_prospect_changed BEFORE UPDATE ON influence_prospects
       WHEN NOT ({_CHANGED}) AND NEW.status IS OLD.status AND NEW.outcome IS OLD.outcome
       BEGIN SELECT RAISE(ABORT,'A change of a prospect changes something'); END""",
    f"""CREATE TRIGGER IF NOT EXISTS influence_prospect_final BEFORE UPDATE ON influence_prospects
       WHEN OLD.outcome IN ('agreed','declined') AND (({_CHANGED}) OR NEW.status IS NOT OLD.status)
       BEGIN SELECT RAISE(ABORT,'A prospect that ended in an outcome keeps its content and its list'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_prospect_listed BEFORE UPDATE ON influence_prospects
       WHEN NEW.status IS NOT OLD.status
        AND NOT ((OLD.status='researched' AND NEW.status='shortlisted') OR (OLD.status='shortlisted' AND NEW.status='researched'))
       BEGIN SELECT RAISE(ABORT,'A prospect moves between the research list and the shortlist'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_prospect_outcome BEFORE UPDATE ON influence_prospects
       WHEN (NEW.outcome IS NOT OLD.outcome
             AND (NOT (CASE WHEN OLD.outcome IS NULL THEN NEW.outcome='contacted'
                            WHEN OLD.outcome='contacted' THEN NEW.outcome IN ('agreed','declined') ELSE 0 END)
                  OR NEW.outcome_at IS NULL OR NEW.outcome_by IS NULL OR NEW.status <> 'shortlisted'
                  OR NOT EXISTS (SELECT 1 FROM influence_prospect_decisions d
                                 WHERE d.tenant_id=NEW.tenant_id AND d.prospect_id=NEW.id AND d.decision='approved' AND d.digest=NEW.content_digest
                                   AND d.seq=(SELECT max(x.seq) FROM influence_prospect_decisions x
                                              WHERE x.tenant_id=NEW.tenant_id AND x.prospect_id=NEW.id))))
         OR (NEW.outcome IS OLD.outcome AND (NEW.outcome_at IS NOT OLD.outcome_at OR NEW.outcome_by IS NOT OLD.outcome_by))
       BEGIN SELECT RAISE(ABORT,'An outcome goes from nothing to contacted, then to agreed or declined, on a shortlisted prospect the client approved at its current content'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_prospect_kept BEFORE DELETE ON influence_prospects
       BEGIN SELECT RAISE(ABORT,'A prospect is never removed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_decision_first BEFORE INSERT ON influence_prospect_decisions
       WHEN NEW.decision NOT IN ('approved','rejected') OR (NEW.decision='rejected' AND length(trim(coalesce(NEW.reason,''))) = 0)
         OR NOT EXISTS (SELECT 1 FROM influence_prospects p JOIN influence_briefs b ON b.tenant_id=p.tenant_id AND b.id=p.brief_id
                        WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.prospect_id AND b.status='handed_over' AND p.status='shortlisted'
                          AND p.content_digest=NEW.digest)
       BEGIN SELECT RAISE(ABORT,'A decision names the content of a shortlisted prospect of a handed-over brief, and a rejection says why'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_decision_fixed BEFORE UPDATE ON influence_prospect_decisions
       BEGIN SELECT RAISE(ABORT,'The decisions of the client on a prospect are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_decision_kept BEFORE DELETE ON influence_prospect_decisions
       BEGIN SELECT RAISE(ABORT,'The decisions of the client on a prospect are append-only'); END""",
)

# Drafts (part two). Mirrored: the rules that need no actor. Not mirrored, as on PostgreSQL an application rule: the digest of a
# revision and the findings of a check are set by the application; the author of a revision, of a pointer move, of a mark and of
# a check must be the actor, which SQLite cannot read. A mark is read with `IS NOT NULL` and `CASE` on purpose: `NOT (A OR B)`
# with a NULL operand does not fire a `WHEN`.
DRAFT_GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_draft_first BEFORE INSERT ON influence_drafts
       WHEN NEW.current_revision <> 1 OR NEW.checked_revision IS NOT NULL
         OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='handed_over')
       BEGIN SELECT RAISE(ABORT,'A draft starts at its first revision, without a mark, in a brief that was handed over'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_fixed BEFORE UPDATE ON influence_drafts
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id OR NEW.kind IS NOT OLD.kind
         OR NEW.title IS NOT OLD.title OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key
         OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A draft keeps its brief, its kind, its title, its author and its request'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_changed BEFORE UPDATE ON influence_drafts
       WHEN NEW.current_revision IS OLD.current_revision AND NEW.checked_revision IS OLD.checked_revision AND NEW.checked_digest IS OLD.checked_digest
         AND NEW.checked_at IS OLD.checked_at AND NEW.checked_by IS OLD.checked_by
       BEGIN SELECT RAISE(ABORT,'A change of a draft changes something'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_revision_step BEFORE UPDATE ON influence_drafts
       WHEN NEW.current_revision IS NOT OLD.current_revision AND NEW.current_revision IS NOT OLD.current_revision + 1
       BEGIN SELECT RAISE(ABORT,'Every change of a draft moves its revision by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_pointer BEFORE UPDATE ON influence_drafts
       WHEN NEW.current_revision IS NOT OLD.current_revision
         AND (NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='handed_over')
              OR NOT EXISTS (SELECT 1 FROM influence_draft_revisions r WHERE r.tenant_id=NEW.tenant_id AND r.draft_id=NEW.id AND r.revision=NEW.current_revision))
       BEGIN SELECT RAISE(ABORT,'The current revision of a draft moves to the next revision, written on record, in a brief that was handed over'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_mark_together BEFORE UPDATE ON influence_drafts
       WHEN NEW.checked_revision IS OLD.checked_revision AND NEW.checked_digest IS OLD.checked_digest
         AND (NEW.checked_at IS NOT OLD.checked_at OR NEW.checked_by IS NOT OLD.checked_by)
       BEGIN SELECT RAISE(ABORT,'The time and the author of a mark are written with the mark'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_mark BEFORE UPDATE ON influence_drafts
       WHEN (NEW.checked_revision IS NOT OLD.checked_revision OR NEW.checked_digest IS NOT OLD.checked_digest
             OR NEW.checked_at IS NOT OLD.checked_at OR NEW.checked_by IS NOT OLD.checked_by)
         AND (NEW.checked_revision IS NULL OR NEW.checked_revision <> NEW.current_revision
              OR (OLD.checked_revision IS NOT NULL AND NEW.checked_revision <= OLD.checked_revision)
              OR NEW.checked_digest IS NULL OR NEW.checked_at IS NULL OR NEW.checked_by IS NULL
              OR NEW.checked_digest IS NOT (SELECT r.digest FROM influence_draft_revisions r
                                            WHERE r.tenant_id=NEW.tenant_id AND r.draft_id=NEW.id AND r.revision=NEW.checked_revision)
              OR NOT EXISTS (SELECT 1 FROM influence_scope_checks c WHERE c.tenant_id=NEW.tenant_id AND c.draft_id=NEW.id
                               AND c.revision=NEW.checked_revision AND c.digest=NEW.checked_digest AND c.result='within_scope'))
       BEGIN SELECT RAISE(ABORT,'A draft is marked as checked for its current revision, with the digest a check found within scope; a mark only moves forward'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_kept BEFORE DELETE ON influence_drafts
       BEGIN SELECT RAISE(ABORT,'A draft is never removed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_revision_first BEFORE INSERT ON influence_draft_revisions
       WHEN NOT ((NEW.revision = 1 AND EXISTS (SELECT 1 FROM influence_drafts d WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.draft_id AND d.current_revision=1))
                 OR EXISTS (SELECT 1 FROM influence_drafts d WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.draft_id AND d.current_revision + 1 = NEW.revision))
         OR NOT EXISTS (SELECT 1 FROM influence_drafts d JOIN influence_briefs b ON b.tenant_id=d.tenant_id AND b.id=d.brief_id
                        WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.draft_id AND b.status='handed_over')
       BEGIN SELECT RAISE(ABORT,'A revision of a draft is its first one or the next number, in a brief that was handed over'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_revision_fixed BEFORE UPDATE ON influence_draft_revisions
       BEGIN SELECT RAISE(ABORT,'The revisions of a draft are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_draft_revision_kept BEFORE DELETE ON influence_draft_revisions
       BEGIN SELECT RAISE(ABORT,'The revisions of a draft are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_scope_check_first BEFORE INSERT ON influence_scope_checks
       WHEN NEW.result NOT IN ('within_scope','outside_scope')
         OR (CASE WHEN NEW.result = 'within_scope' THEN NEW.findings = '[]' ELSE NEW.findings <> '[]' END) = 0
         OR NOT EXISTS (SELECT 1 FROM influence_drafts d JOIN influence_briefs b ON b.tenant_id=d.tenant_id AND b.id=d.brief_id
                        JOIN influence_draft_revisions r ON r.tenant_id=d.tenant_id AND r.draft_id=d.id AND r.revision=d.current_revision
                        WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.draft_id AND b.status='handed_over'
                          AND NEW.revision=d.current_revision AND NEW.digest=r.digest)
         OR (NEW.result = 'within_scope' AND EXISTS (SELECT 1 FROM influence_scope_checks c WHERE c.tenant_id=NEW.tenant_id AND c.draft_id=NEW.draft_id
                                                        AND c.revision=NEW.revision AND c.result='within_scope'))
       BEGIN SELECT RAISE(ABORT,'A scope check names the revision that is current of a draft in a handed-over brief, with its digest; a pass has nothing to report and comes once per revision'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_scope_check_fixed BEFORE UPDATE ON influence_scope_checks
       BEGIN SELECT RAISE(ABORT,'The scope checks of a draft are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_scope_check_kept BEFORE DELETE ON influence_scope_checks
       BEGIN SELECT RAISE(ABORT,'The scope checks of a draft are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS + DRAFT_GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["InfluenceProspect", "InfluenceDecision", "InfluenceDraft", "InfluenceDraftRevision", "InfluenceScopeCheck"]

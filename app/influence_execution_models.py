"""PR & Influence beyond the acceptance signal (AD-60, part one): prospects of a brief that was handed over, and the decisions
the contact of the client takes on them. Every change of a prospect moves its version by one; the decision that counts is the
newest one for the content that is current, so an edit makes every earlier decision stop counting. Decisions take inserts
only; the steps of the list and of the outcome move one at a time."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, UniqueConstraint, event)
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


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["InfluenceProspect", "InfluenceDecision"]

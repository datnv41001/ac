"""PR & Influence beyond the acceptance signal (AD-60): prospects, the decisions of the client on them and their outcomes (part one),
and drafts with numbered revisions and the scope checks of the client-approved wording (part two), and the agreement file of a
prospect with the approvals of the client and the contract (part three). Every change of a prospect, of a draft or of an agreement
line moves its revision by one; the decision, the check or the approval that counts is the newest one for the content that is current, so
an edit makes every earlier one stop counting. Decisions, revisions and checks take inserts only; the steps of the list, of the
outcome, of the pointer and of the mark move one at a time. Part four: the event tasks of a brief, finished once, overdue only as read; part five: the outcomes of a brief, reconciled once with the
 digest of a receipt and summed only as read."""

from datetime import date, datetime

from sqlalchemy import (BigInteger, CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, event, text)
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


class InfluenceAgreement(Base):
    """One line of the agreement file of a prospect (part three): numbered revisions, the contract, and approvals of the client."""

    __tablename__ = "influence_agreements"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        ForeignKeyConstraint(["tenant_id", "prospect_id"], ["influence_prospects.tenant_id", "influence_prospects.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("current_revision > 0", name="influence_agreements_number"),
        CheckConstraint("contract IN ('drafted','sent_outside','signed')", name="influence_agreements_contract"),
        CheckConstraint("length(request_digest) = 64", name="influence_agreements_digest"),
        Index("ix_influence_agreements_brief", "tenant_id", "brief_id", "prospect_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    prospect_id: Mapped[str] = mapped_column(String(36))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    current_revision: Mapped[int] = mapped_column(Integer)
    contract: Mapped[str] = mapped_column(String(12))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceAgreementRevision(Base):
    """One revision of an agreement line: the consent form and its digest, the fee with its currency and its unit."""

    __tablename__ = "influence_agreement_revisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "agreement_id"], ["influence_agreements.tenant_id", "influence_agreements.id"]),
        UniqueConstraint("tenant_id", "agreement_id", "revision"),
        CheckConstraint("revision > 0", name="influence_agreement_revisions_number"),
        CheckConstraint("length(trim(consent_form)) > 0 AND length(trim(fee_unit)) > 0", name="influence_agreement_revisions_content"),
        CheckConstraint("length(consent_digest) = 64 AND length(digest) = 64", name="influence_agreement_revisions_digest"),
        Index("ix_influence_agreement_revisions_agreement", "tenant_id", "agreement_id", "revision"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    agreement_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    consent_form: Mapped[str] = mapped_column(String(200))
    consent_digest: Mapped[str] = mapped_column(String(64))
    fee_amount: Mapped[str] = mapped_column(String(40))
    fee_currency: Mapped[str] = mapped_column(String(3))
    fee_unit: Mapped[str] = mapped_column(String(80))
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceAgreementApproval(Base):
    """One approval of the contact of the client for one revision of a line; whether it counts is computed when the line is read."""

    __tablename__ = "influence_agreement_approvals"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "agreement_id"], ["influence_agreements.tenant_id", "influence_agreements.id"]),
        UniqueConstraint("tenant_id", "agreement_id", "revision"),
        CheckConstraint("revision > 0", name="influence_agreement_approvals_number"),
        CheckConstraint("length(digest) = 64", name="influence_agreement_approvals_digest"),
        Index("ix_influence_agreement_approvals_agreement", "tenant_id", "agreement_id", "revision"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    agreement_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    digest: Mapped[str] = mapped_column(String(64))
    approver_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceEventTask(Base):
    """One event task of a brief that was handed over (part four); whether it is overdue is computed when it is read."""

    __tablename__ = "influence_event_tasks"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("length(trim(title)) > 0", name="influence_event_tasks_title"),
        CheckConstraint("status IN ('todo','done')", name="influence_event_tasks_status"),
        CheckConstraint("(status = 'done' AND done_at IS NOT NULL AND done_by IS NOT NULL)"
                        " OR (status = 'todo' AND done_at IS NULL AND done_by IS NULL)", name="influence_event_tasks_finished"),
        CheckConstraint("version > 0", name="influence_event_tasks_version"),
        CheckConstraint("length(request_digest) = 64", name="influence_event_tasks_digest"),
        Index("ix_influence_event_tasks_brief", "tenant_id", "brief_id", "deadline"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(String(160))
    assignee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(8))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    done_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    version: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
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
        CheckConstraint("status IN ('declared','reconciled','withdrawn')", name="influence_outcomes_status"),
        CheckConstraint("(status = 'reconciled' AND receipt_digest IS NOT NULL AND reconciled_at IS NOT NULL AND reconciled_by IS NOT NULL"
                        " AND withdraw_reason IS NULL AND withdrawn_at IS NULL AND withdrawn_by IS NULL)"
                        " OR (status = 'declared' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL"
                        " AND withdraw_reason IS NULL AND withdrawn_at IS NULL AND withdrawn_by IS NULL)"
                        " OR (status = 'withdrawn' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL"
                        " AND withdraw_reason IS NOT NULL AND withdrawn_at IS NOT NULL AND withdrawn_by IS NOT NULL)",
                        name="influence_outcomes_receipt"),
        CheckConstraint("withdraw_reason IS NULL OR length(trim(withdraw_reason)) BETWEEN 1 AND 240", name="influence_outcomes_withdraw_reason"),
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
    withdraw_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    version: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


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

# Agreement lines (part three). Mirrored: the rules that need no actor, as for drafts. Who approves (the contact of the
# client of the brief) and who steps a contract (staff) is kept by the application on this branch.
AGREEMENT_GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_first BEFORE INSERT ON influence_agreements
       WHEN NEW.current_revision <> 1 OR NEW.contract <> 'drafted'
         OR NOT EXISTS (SELECT 1 FROM influence_prospects p JOIN influence_briefs b ON b.tenant_id=p.tenant_id AND b.id=p.brief_id
                        WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.prospect_id AND p.brief_id=NEW.brief_id AND b.status='handed_over')
       BEGIN SELECT RAISE(ABORT,'An agreement line starts at its first revision, drafted, on a prospect of a brief that was handed over'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_fixed BEFORE UPDATE ON influence_agreements
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id
         OR NEW.prospect_id IS NOT OLD.prospect_id OR NEW.author_id IS NOT OLD.author_id
         OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
         OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An agreement line keeps its brief, its prospect, its author and its request'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_changed BEFORE UPDATE ON influence_agreements
       WHEN NEW.current_revision IS OLD.current_revision AND NEW.contract IS OLD.contract
       BEGIN SELECT RAISE(ABORT,'A change of an agreement line changes something'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_revision_step BEFORE UPDATE ON influence_agreements
       WHEN NEW.current_revision IS NOT OLD.current_revision AND NEW.current_revision IS NOT OLD.current_revision + 1
       BEGIN SELECT RAISE(ABORT,'Every change of an agreement line moves its revision by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_pointer BEFORE UPDATE ON influence_agreements
       WHEN NEW.current_revision IS NOT OLD.current_revision
         AND (OLD.contract = 'signed'
              OR NOT EXISTS (SELECT 1 FROM influence_prospects p JOIN influence_briefs b ON b.tenant_id=p.tenant_id AND b.id=p.brief_id
                             WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.prospect_id AND p.brief_id=NEW.brief_id AND b.status='handed_over')
              OR NOT EXISTS (SELECT 1 FROM influence_agreement_revisions r WHERE r.tenant_id=NEW.tenant_id AND r.agreement_id=NEW.id AND r.revision=NEW.current_revision))
       BEGIN SELECT RAISE(ABORT,'The current revision of an agreement line moves to the next revision, on record, before the contract is signed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_contract BEFORE UPDATE ON influence_agreements
       WHEN NEW.contract IS NOT OLD.contract
         AND NOT ((OLD.contract='drafted' AND NEW.contract='sent_outside') OR (OLD.contract='sent_outside' AND NEW.contract='signed'))
       BEGIN SELECT RAISE(ABORT,'A contract goes from drafted to sent outside, then to signed; it never goes back'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_signed BEFORE UPDATE ON influence_agreements
       WHEN NEW.contract IS NOT OLD.contract AND NEW.contract = 'signed'
         AND NOT EXISTS (SELECT 1 FROM influence_agreement_approvals a
                         JOIN influence_agreement_revisions r ON r.tenant_id=a.tenant_id AND r.agreement_id=a.agreement_id AND r.revision=a.revision
                         WHERE a.tenant_id=NEW.tenant_id AND a.agreement_id=NEW.id AND a.revision=NEW.current_revision AND r.digest=a.digest)
       BEGIN SELECT RAISE(ABORT,'A contract is recorded as signed only on a line the client approved at its current revision'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_kept BEFORE DELETE ON influence_agreements
       BEGIN SELECT RAISE(ABORT,'An agreement line is never removed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_revision_first BEFORE INSERT ON influence_agreement_revisions
       WHEN NOT ((NEW.revision = 1 AND EXISTS (SELECT 1 FROM influence_agreements a WHERE a.tenant_id=NEW.tenant_id AND a.id=NEW.agreement_id AND a.current_revision=1))
                 OR EXISTS (SELECT 1 FROM influence_agreements a WHERE a.tenant_id=NEW.tenant_id AND a.id=NEW.agreement_id AND a.current_revision + 1 = NEW.revision))
         OR NOT EXISTS (SELECT 1 FROM influence_agreements a JOIN influence_prospects p ON p.tenant_id=a.tenant_id AND p.id=a.prospect_id
                        JOIN influence_briefs b ON b.tenant_id=p.tenant_id AND b.id=p.brief_id
                        WHERE a.tenant_id=NEW.tenant_id AND a.id=NEW.agreement_id AND b.status='handed_over' AND a.contract <> 'signed')
       BEGIN SELECT RAISE(ABORT,'A revision of an agreement line is its first one or the next number, on a prospect of a handed-over brief, before the contract is signed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_revision_fixed BEFORE UPDATE ON influence_agreement_revisions
       BEGIN SELECT RAISE(ABORT,'The revisions of an agreement line are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_revision_kept BEFORE DELETE ON influence_agreement_revisions
       BEGIN SELECT RAISE(ABORT,'The revisions of an agreement line are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_approval_first BEFORE INSERT ON influence_agreement_approvals
       WHEN NOT EXISTS (SELECT 1 FROM influence_agreements a JOIN influence_briefs b ON b.tenant_id=a.tenant_id AND b.id=a.brief_id
                        JOIN influence_agreement_revisions r ON r.tenant_id=a.tenant_id AND r.agreement_id=a.id AND r.revision=a.current_revision
                        WHERE a.tenant_id=NEW.tenant_id AND a.id=NEW.agreement_id AND b.status='handed_over' AND a.contract <> 'signed'
                          AND NEW.revision=a.current_revision AND NEW.digest=r.digest)
       BEGIN SELECT RAISE(ABORT,'An approval names the revision that is current, with its digest, on a line of a handed-over brief that is not signed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_approval_fixed BEFORE UPDATE ON influence_agreement_approvals
       BEGIN SELECT RAISE(ABORT,'The approvals of the client on an agreement line are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_agreement_approval_kept BEFORE DELETE ON influence_agreement_approvals
       BEGIN SELECT RAISE(ABORT,'The approvals of the client on an agreement line are append-only'); END""",
)
# Event tasks (part four). Mirrored: the rules that need no actor; who changes a task (staff) is kept by the application on
# this branch. A finish is read with `IS NOT NULL` and the born state with `<>` or `IS NOT NULL` on purpose.
TASK_GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_first BEFORE INSERT ON influence_event_tasks
       WHEN NEW.version <> 1 OR NEW.status <> 'todo' OR NEW.done_at IS NOT NULL OR NEW.done_by IS NOT NULL
         OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='handed_over')
         OR NOT EXISTS (SELECT 1 FROM memberships m WHERE m.tenant_id=NEW.tenant_id AND m.user_id=NEW.assignee_id
                        AND m.role IN ('editor','admin','owner'))
       BEGIN SELECT RAISE(ABORT,'An event task starts at its first version, still to do, on a brief that was handed over, with a staff member in charge'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_fixed BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id OR NEW.title IS NOT OLD.title
         OR NEW.deadline IS NOT OLD.deadline OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key
         OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An event task keeps its brief, its title, its deadline, its author and its request'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_changed BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.assignee_id IS OLD.assignee_id AND NEW.status IS OLD.status AND NEW.done_at IS OLD.done_at AND NEW.done_by IS OLD.done_by
       BEGIN SELECT RAISE(ABORT,'A change of an event task changes something'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_version BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.version IS NOT OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Every change of an event task moves its version by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_open BEFORE UPDATE ON influence_event_tasks
       WHEN (NEW.assignee_id IS NOT OLD.assignee_id OR NEW.status IS NOT OLD.status OR NEW.done_at IS NOT OLD.done_at OR NEW.done_by IS NOT OLD.done_by)
         AND OLD.status = 'done'
       BEGIN SELECT RAISE(ABORT,'A finished event task takes no change'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_assignee BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.assignee_id IS NOT OLD.assignee_id
         AND (OLD.status = 'done'
              OR NOT EXISTS (SELECT 1 FROM memberships m WHERE m.tenant_id=NEW.tenant_id AND m.user_id=NEW.assignee_id
                             AND m.role IN ('editor','admin','owner')))
       BEGIN SELECT RAISE(ABORT,'The staff member in charge of an event task is a staff member of the tenant, and changes before the task is finished'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_done BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.status IS NOT OLD.status
         AND NOT (OLD.status = 'todo' AND NEW.status = 'done' AND NEW.done_at IS NOT NULL AND NEW.done_by IS NOT NULL)
       BEGIN SELECT RAISE(ABORT,'An event task is finished once, with the time and the author of the finish; it never goes back'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_done_together BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.status IS OLD.status AND (NEW.done_at IS NOT OLD.done_at OR NEW.done_by IS NOT OLD.done_by)
       BEGIN SELECT RAISE(ABORT,'The time and the author of the finish are written with the finish'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_kept BEFORE DELETE ON influence_event_tasks
       BEGIN SELECT RAISE(ABORT,'An event task is never removed'); END""",
)

# Outcomes (part five). Mirrored in the order PostgreSQL fires its triggers (by name): the rules that need no actor; who
# declares or reconciles an outcome (staff) and the author of a reconcile are kept by the application on this branch.
OUTCOME_GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_first BEFORE INSERT ON influence_outcomes
       WHEN NEW.version <> 1 OR NEW.status <> 'declared' OR NEW.receipt_digest IS NOT NULL OR NEW.reconciled_at IS NOT NULL OR NEW.reconciled_by IS NOT NULL
         OR NEW.withdraw_reason IS NOT NULL OR NEW.withdrawn_at IS NOT NULL OR NEW.withdrawn_by IS NOT NULL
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
         AND NEW.withdraw_reason IS OLD.withdraw_reason AND NEW.withdrawn_at IS OLD.withdrawn_at AND NEW.withdrawn_by IS OLD.withdrawn_by
       BEGIN SELECT RAISE(ABORT,'A change of an outcome changes something'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_version BEFORE UPDATE ON influence_outcomes
       WHEN NEW.version IS NOT OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Every change of an outcome moves its version by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_open BEFORE UPDATE ON influence_outcomes
       WHEN (NEW.status IS NOT OLD.status OR NEW.receipt_digest IS NOT OLD.receipt_digest OR NEW.reconciled_at IS NOT OLD.reconciled_at
             OR NEW.reconciled_by IS NOT OLD.reconciled_by OR NEW.withdraw_reason IS NOT OLD.withdraw_reason
             OR NEW.withdrawn_at IS NOT OLD.withdrawn_at OR NEW.withdrawn_by IS NOT OLD.withdrawn_by)
         AND OLD.status = 'reconciled'
       BEGIN SELECT RAISE(ABORT,'A reconciled outcome takes no change'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_closed BEFORE UPDATE ON influence_outcomes
       WHEN (NEW.status IS NOT OLD.status OR NEW.receipt_digest IS NOT OLD.receipt_digest OR NEW.reconciled_at IS NOT OLD.reconciled_at
             OR NEW.reconciled_by IS NOT OLD.reconciled_by OR NEW.withdraw_reason IS NOT OLD.withdraw_reason
             OR NEW.withdrawn_at IS NOT OLD.withdrawn_at OR NEW.withdrawn_by IS NOT OLD.withdrawn_by)
         AND OLD.status = 'withdrawn'
       BEGIN SELECT RAISE(ABORT,'A withdrawn outcome takes no change'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_together BEFORE UPDATE ON influence_outcomes
       WHEN NEW.status IS OLD.status AND (NEW.receipt_digest IS NOT OLD.receipt_digest OR NEW.reconciled_at IS NOT OLD.reconciled_at
                                          OR NEW.reconciled_by IS NOT OLD.reconciled_by)
       BEGIN SELECT RAISE(ABORT,'The receipt of an outcome is written with its reconcile'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_withdraw_together BEFORE UPDATE ON influence_outcomes
       WHEN NEW.status IS OLD.status AND (NEW.withdraw_reason IS NOT OLD.withdraw_reason OR NEW.withdrawn_at IS NOT OLD.withdrawn_at
                                          OR NEW.withdrawn_by IS NOT OLD.withdrawn_by)
       BEGIN SELECT RAISE(ABORT,'The withdrawal of an outcome is written with its withdraw'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_reconcile BEFORE UPDATE ON influence_outcomes
       WHEN NEW.status IS NOT OLD.status
         AND NOT ((OLD.status = 'declared' AND NEW.status = 'reconciled' AND NEW.receipt_digest IS NOT NULL
                   AND NEW.reconciled_at IS NOT NULL AND NEW.reconciled_by IS NOT NULL)
              OR (OLD.status = 'declared' AND NEW.status = 'withdrawn' AND NEW.withdraw_reason IS NOT NULL
                  AND NEW.withdrawn_at IS NOT NULL AND NEW.withdrawn_by IS NOT NULL))
       BEGIN SELECT RAISE(ABORT,'An outcome leaves its status declared once: reconciled with the digest of its receipt, or withdrawn with a reason, the time and the author of the withdrawal; it never goes back'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_digest BEFORE UPDATE ON influence_outcomes
       WHEN NEW.receipt_digest IS NOT OLD.receipt_digest
         AND NOT (length(NEW.receipt_digest) = 64 AND NEW.receipt_digest NOT GLOB '*[^0-9a-f]*')
       BEGIN SELECT RAISE(ABORT,'The digest of a receipt is 64 lowercase hex digits'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_outcome_kept BEFORE DELETE ON influence_outcomes
       BEGIN SELECT RAISE(ABORT,'An outcome is never removed'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS + DRAFT_GUARDS + AGREEMENT_GUARDS + TASK_GUARDS + OUTCOME_GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["InfluenceProspect", "InfluenceDecision", "InfluenceDraft", "InfluenceDraftRevision", "InfluenceScopeCheck",
           "InfluenceAgreement", "InfluenceAgreementRevision", "InfluenceAgreementApproval", "InfluenceEventTask", "InfluenceOutcome"]

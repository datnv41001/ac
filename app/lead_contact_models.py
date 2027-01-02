"""The contacts of the lead desk (B9): the full copy for administrators, the masked copy for the staff, and the requests to erase them.

They stand outside the append-only journal so that they can be erased. PostgreSQL keeps the rules in migrations/lead_contacts; the
triggers below repeat them for SQLite, where no function runs as somebody else."""

from datetime import date, datetime

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, ForeignKeyConstraint, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base, sqlite_guards

CLIENT = ("tenant_id", "client_id")


class LeadContact(Base):
    __tablename__ = "lead_contacts"
    __table_args__ = (
        ForeignKeyConstraint([*CLIENT, "brand_id"], ["brands.tenant_id", "brands.client_id", "brands.id"]),
        ForeignKeyConstraint(["recorded_by"], ["users.id"]),
        UniqueConstraint(*CLIENT, "form_id", name="uq_lead_contacts_scope"),
        CheckConstraint("phone IS NOT NULL OR email IS NOT NULL", name="lead_contact_channel"),
    )
    form_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    brand_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(60))
    email: Mapped[str | None] = mapped_column(String(320))
    need: Mapped[str] = mapped_column(String(1000))
    recorded_by: Mapped[str] = mapped_column(String(36))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LeadContactMask(Base):
    __tablename__ = "lead_contact_masks"
    __table_args__ = (
        ForeignKeyConstraint([*CLIENT, "form_id"], ["lead_contacts.tenant_id", "lead_contacts.client_id", "lead_contacts.form_id"], name="lead_mask_contact"),
        Index("ix_lead_contact_masks_keep", *CLIENT, "keep_until"),
    )
    form_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    need: Mapped[str] = mapped_column(Text)
    keep_until: Mapped[date | None] = mapped_column(Date)


class LeadErasureRequest(Base):
    __tablename__ = "lead_erasure_requests"
    __table_args__ = (
        ForeignKeyConstraint(CLIENT, ["clients.tenant_id", "clients.id"]),
        ForeignKeyConstraint(["asked_by"], ["users.id"]),
        UniqueConstraint(*CLIENT, "asked_by", "request_key", name="uq_lead_erasure_requests_key"),
        UniqueConstraint(*CLIENT, "id", "asked_by", name="uq_lead_erasure_requests_asker"),
        CheckConstraint("scope IN ('forms','person')", name="lead_erasure_scope"),
        CheckConstraint("length(trim(reason)) > 0", name="lead_erasure_reason"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    lead_id: Mapped[str] = mapped_column(String(36))
    scope: Mapped[str] = mapped_column(String(8))
    form_ids: Mapped[list] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    reason: Mapped[str] = mapped_column(String(200))
    request_key: Mapped[str] = mapped_column(String(96))
    asked_by: Mapped[str] = mapped_column(String(36))
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LeadErasureDecision(Base):
    __tablename__ = "lead_erasure_decisions"
    __table_args__ = (
        ForeignKeyConstraint([*CLIENT, "request_id", "asked_by"], [f"lead_erasure_requests.{name}" for name in (*CLIENT, "id", "asked_by")],
                             name="lead_erasure_asked"),
        ForeignKeyConstraint(["decided_by"], ["users.id"]),
        CheckConstraint("decision IN ('approved','rejected','withdrawn')", name="lead_erasure_decision"),
        CheckConstraint("(decision = 'withdrawn') = (asked_by = decided_by)", name="lead_erasure_two_people"),
    )
    request_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    asked_by: Mapped[str] = mapped_column(String(36))
    decision: Mapped[str] = mapped_column(String(9))
    decided_by: Mapped[str] = mapped_column(String(36))
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def _agreed(row):
    return f"""EXISTS (SELECT 1 FROM lead_erasure_requests q JOIN lead_erasure_decisions d ON d.request_id = q.id, json_each(q.form_ids) f
       WHERE q.tenant_id = {row}.tenant_id AND q.client_id = {row}.client_id AND f.value = {row}.form_id
         AND d.decision = 'approved' AND d.decided_by <> q.asked_by)"""


def _administrator(person):
    return f"EXISTS (SELECT 1 FROM memberships m WHERE m.tenant_id = NEW.tenant_id AND m.user_id = NEW.{person} AND m.role IN ('admin','owner'))"


def _refuse(name, verb, table, words, when=""):
    return f"CREATE TRIGGER IF NOT EXISTS {name} BEFORE {verb} ON {table} {when and f'WHEN {when}'} BEGIN SELECT RAISE(ABORT,'{words}'); END"


GUARDS = (
    *(guard for table in ("lead_contacts", "lead_contact_masks") for guard in (
        _refuse(f"{table}_change", "UPDATE", table, "A recorded contact is not changed"),
        _refuse(f"{table}_erase", "DELETE", table, "A contact is erased only after two administrators agreed", f"NOT {_agreed('OLD')}"),
        _refuse(f"{table}_return", "INSERT", table, "The contact of this form was erased", _agreed("NEW")))),
    *(_refuse(f"{table}_{verb.lower()}", verb, table, "The history of erasures is append-only")
      for table in ("lead_erasure_requests", "lead_erasure_decisions") for verb in ("UPDATE", "DELETE")),
    _refuse("lead_erasure_asked", "INSERT", "lead_erasure_requests", "Name each form once, and only forms whose contact is kept", f"""NOT {_administrator('asked_by')}
       OR json_array_length(NEW.form_ids) = 0 OR json_array_length(NEW.form_ids) <> (SELECT count(*) FROM lead_contacts k
          WHERE k.tenant_id = NEW.tenant_id AND k.client_id = NEW.client_id AND k.form_id IN (SELECT value FROM json_each(NEW.form_ids)))"""),
    _refuse("lead_erasure_waiting", "INSERT", "lead_erasure_requests", "A request for this form is already waiting", """EXISTS (
       SELECT 1 FROM lead_erasure_requests q, json_each(q.form_ids) f WHERE q.tenant_id = NEW.tenant_id AND q.client_id = NEW.client_id
          AND f.value IN (SELECT value FROM json_each(NEW.form_ids)) AND NOT EXISTS (SELECT 1 FROM lead_erasure_decisions d WHERE d.request_id = q.id))"""),
    _refuse("lead_erasure_two_administrators", "INSERT", "lead_erasure_decisions", "Two administrators decide about an erasure",
            f"NOT {_administrator('decided_by')} OR NEW.decision = 'approved' AND NOT {_administrator('asked_by')}"),
)
sqlite_guards(GUARDS)

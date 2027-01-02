"""Colleagues of a workspace (C14): a person is chosen by name instead of by an identifier.

The list holds id, display name and role of the staff, never an e-mail address, and only the staff reads it: for the contact of a
customer it does not exist. On PostgreSQL the row policy of memberships shows an editor their own row only, so the list comes from
`amc_acl.staff_directory`, which answers for the workspace of the transaction. Being in the list is no permission: the route that
records an assignment asks `can_take_work` again, and then its own rule."""

import unicodedata
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .database import get_db
from .knowledge_store import missing
from .models import AuditEvent, Membership, User, utcnow
from .security import current_user, require_tenant
from .staff_directory_models import StaffName

router = APIRouter(prefix="/api/tenants/{tenant_id}/staff", tags=["Staff directory"])
STAFF = ("viewer", "editor", "admin", "owner")
WORKERS = ("editor", "admin", "owner")


class DisplayName(BaseModel):
    """A name of one line, or nothing to go back to the role. An address is not a name: the list must never carry one."""
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def one_line(cls, value):
        if value is None:
            return None
        if any(unicodedata.category(mark)[0] == "C" for mark in value):
            raise ValueError("A name holds no control or hidden character")
        value = " ".join(unicodedata.normalize("NFC", value).split())
        if not value or len(value) > 60 or "@" in value:
            raise ValueError("A name has 1 to 60 characters and is not an e-mail address")
        return value


def _postgres(db):
    return db.get_bind().dialect.name == "postgresql"


def staff(db, tenant_id):
    """The staff of the workspace of this request, by name; people without a name come last."""
    if _postgres(db):
        rows = db.execute(text("SELECT id, name, role FROM amc_acl.staff_directory(:t)"), {"t": tenant_id}).all()
    else:
        rows = db.execute(select(Membership.user_id, StaffName.name, Membership.role).outerjoin(
            StaffName, (StaffName.tenant_id == Membership.tenant_id) & (StaffName.user_id == Membership.user_id)).where(
            Membership.tenant_id == tenant_id, Membership.role.in_(STAFF))).all()
    return sorted(({"id": person, "name": name, "role": role} for person, name, role in rows),
                  key=lambda row: (row["name"] is None, (row["name"] or "").casefold(), row["id"]))


def can_take_work(db, tenant_id, person, roles=WORKERS):
    """Whether this person is staff of the workspace now and may be given work. Asked at the moment of writing."""
    return any(row["id"] == person and row["role"] in roles for row in staff(db, tenant_id))


def _reader(db, user, tenant_id):
    if require_tenant(db, user, tenant_id, "viewer").role not in STAFF:
        missing()


@router.get("")
def directory(tenant_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    _reader(db, user, tenant_id)
    return {"you": user.id, "members": staff(db, tenant_id)}


@router.put("/me")
def name_myself(tenant_id: str, body: DisplayName, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    _reader(db, user, tenant_id)
    row = db.get(StaffName, {"tenant_id": tenant_id, "user_id": user.id})
    before = row.name if row else None
    if before != body.name:
        if body.name is None:
            db.delete(row)
        elif row:
            row.name, row.updated_at = body.name, utcnow()
        else:
            db.add(StaffName(tenant_id=tenant_id, user_id=user.id, name=body.name, updated_at=utcnow()))
        # The trail tells that the name changed, not what it was: a personal name stays in one place.
        db.add(AuditEvent(tenant_id=tenant_id, user_id=user.id, event="staff_name_changed", subject_id=user.id, details={"cleared": body.name is None}))
    db.commit()
    return {"id": user.id, "name": body.name}

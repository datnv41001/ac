"""Support feature flags (module SAA-09, AD-57 part two): tenant-scoped sandbox feature flags with mandatory reason,
optimistic versioning and append-only history. Admin/owner create and toggle; viewer/editor read; client_viewer gets 404."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .database import children, get_db
from .models import AuditEvent, User, new_id
from .security import current_user, require_tenant
from .support_desk import clock, stamp
from .support_flags_models import SupportFeatureFlag as Flag
from .support_flags_models import SupportFeatureFlagEvent as FlagEvent

router = APIRouter(prefix="/api/tenants/{tenant_id}/support/feature-flags", tags=["Support feature flags"])
NOT_FOUND = "Resource not found"
KEY_PATTERN = r"^[a-z][a-z0-9_.-]{1,63}$"


class NewFlag(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    flag_key: str = Field(min_length=2, max_length=64, pattern=KEY_PATTERN)
    description: str = Field(min_length=1, max_length=240)
    enabled: bool = False
    reason: str = Field(min_length=1, max_length=400)


class UpdateFlag(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    description: str = Field(min_length=1, max_length=240)
    enabled: bool
    reason: str = Field(min_length=1, max_length=400)
    expected_version: int = Field(ge=1)


def require_staff_reader(db: Session, user: User, tenant_id: str):
    membership = require_tenant(db, user, tenant_id, "viewer")
    if membership.role == "client_viewer":
        raise HTTPException(404, NOT_FOUND)
    return membership


def flag_view(db: Session, f: Flag):
    return flag_views(db, [f])[0]


def flag_views(db: Session, flags):
    events = children(db, FlagEvent.flag_id, flags, FlagEvent.seq)
    return [_view(f, events[f.id]) for f in flags]


def _view(f: Flag, events):
    return {
        "id": f.id, "tenant_id": f.tenant_id, "flag_key": f.flag_key, "description": f.description,
        "enabled": f.enabled, "version": f.version, "created_by": f.created_by, "updated_by": f.updated_by,
        "created_at": stamp(f.created_at), "updated_at": stamp(f.updated_at),
        "events": [
            {"id": e.id, "seq": e.seq, "enabled": e.enabled, "reason": e.reason, "actor_id": e.actor_id, "created_at": stamp(e.created_at)}
            for e in events
        ],
    }


@router.get("")
def list_flags(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_staff_reader(db, user, tenant_id)
    rows = db.scalars(select(Flag).where(Flag.tenant_id == tenant_id).order_by(Flag.flag_key)).all()
    return flag_views(db, rows)


@router.post("", status_code=201)
def create_flag(tenant_id: str, body: NewFlag, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "admin")
    now = clock(db)
    flag = Flag(
        id=new_id(), tenant_id=tenant_id, flag_key=body.flag_key, description=body.description,
        enabled=body.enabled, version=1, created_by=user.id, updated_by=user.id, created_at=now, updated_at=now,
    )
    try:
        db.add(flag)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A feature flag with this key already exists") from None
    db.add(FlagEvent(id=new_id(), tenant_id=tenant_id, flag_id=flag.id, seq=1, enabled=flag.enabled,
                     reason=body.reason, actor_id=user.id, created_at=now))
    db.flush()
    db.add(AuditEvent(tenant_id=tenant_id, user_id=user.id, event="support.feature_flag_created",
                      subject_id=flag.id, details={"flag_key": flag.flag_key, "enabled": flag.enabled, "reason": body.reason}))
    result = flag_view(db, flag)
    db.commit()
    return result


@router.get("/{flag_id}")
def read_flag(tenant_id: str, flag_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_staff_reader(db, user, tenant_id)
    flag = db.scalar(select(Flag).where(Flag.tenant_id == tenant_id, Flag.id == flag_id))
    if not flag:
        raise HTTPException(404, NOT_FOUND)
    return flag_view(db, flag)


@router.put("/{flag_id}")
def update_flag(tenant_id: str, flag_id: str, body: UpdateFlag, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "admin")
    flag = db.scalar(select(Flag).where(Flag.tenant_id == tenant_id, Flag.id == flag_id))
    if not flag:
        raise HTTPException(404, NOT_FOUND)
    if body.expected_version != flag.version:
        raise HTTPException(409, "The feature flag changed since it was read; read it again")
    now = clock(db)
    flag.description = body.description
    flag.enabled = body.enabled
    flag.version += 1
    flag.updated_by = user.id
    flag.updated_at = now
    try:
        db.flush()
        db.add(FlagEvent(id=new_id(), tenant_id=tenant_id, flag_id=flag.id, seq=flag.version, enabled=flag.enabled,
                         reason=body.reason, actor_id=user.id, created_at=now))
        db.flush()
    except (IntegrityError, DBAPIError):
        db.rollback()
        raise HTTPException(409, "The feature flag changed concurrently; read it again") from None
    db.add(AuditEvent(tenant_id=tenant_id, user_id=user.id, event="support.feature_flag_updated",
                      subject_id=flag.id, details={"flag_key": flag.flag_key, "enabled": flag.enabled, "version": flag.version, "reason": body.reason}))
    result = flag_view(db, flag)
    db.commit()
    return result

"""What changed in a shared version since the version last decided on (AIO-07), for the person who decides on it. Both sides are immutable
snapshots, so the comparison is derived on read and is the same at every read."""
from difflib import SequenceMatcher
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .database import get_db
from .delivery import PLAN_FIELDS, capabilities, find_review, not_found, scope_query
from .delivery_models import ClientReview, ReviewEntry
from .models import User
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/reviews/{rid}", tags=["Client delivery"])
# A version that was cancelled, replaced or left to expire was decided on by nobody: its changes stay in the next comparison.
DECIDED = ("approved", "changes_requested", "rejected")
ALIGN_LINES = 300


def compare(before, after):
    """The changed line blocks of two texts (None = absent). Nothing is cut: a middle part of more than ALIGN_LINES lines on one side is
    returned as one block, because aligning it costs time that grows with the square of its length."""
    # split("\n") and not splitlines(): a changed line ending is a change too.
    old, new = ([] if text is None else text.split("\n") for text in (before, after))
    head, shortest = 0, min(len(old), len(new))
    while head < shortest and old[head] == new[head]:
        head += 1
    tail = 0
    while tail < shortest - head and old[-1 - tail] == new[-1 - tail]:
        tail += 1
    a, b = old[head:len(old) - tail], new[head:len(new) - tail]
    if max(len(a), len(b)) > ALIGN_LINES:
        spans = [(0, len(a), 0, len(b))]
    else:
        spans = [span for tag, *span in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tag != "equal"]
    return [{"before_line": head + i + 1, "before": a[i:i2], "after_line": head + j + 1, "after": b[j:j2]} for i, i2, j, j2 in spans]


def snapshot_fields(review):
    """The fields of a version its reviewer reads, as text. The public part of the campaign plan is one of them."""
    plan = review.plan or {}
    return {"title": review.title, "preview": review.preview,
            **{"plan." + name: None if plan.get(name) is None else str(plan[name]) for name in PLAN_FIELDS if name != "id"}}


def field_changes(before, after):
    old, new = snapshot_fields(before), snapshot_fields(after)
    return [{"field": name, "changes": compare(old[name], new[name])} for name in new if old[name] != new[name]]


@router.get("/changes")
def changes(tenant_id: str, rid: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    member = require_tenant(db, user, tenant_id)
    review = find_review(db, member, rid)
    if not capabilities(db, member)[1] and member.role not in ("editor", "admin", "owner"):
        raise not_found()
    earlier = scope_query(db, member).where(ClientReview.deliverable_id == review.deliverable_id, ClientReview.version < review.version)
    row = db.execute(earlier.join(ReviewEntry, ReviewEntry.review_id == ClientReview.id).where(ReviewEntry.kind.in_(DECIDED))
                     .add_columns(ReviewEntry).order_by(ClientReview.version.desc()).limit(1)).one_or_none()
    fields, decided = [], None
    if row:
        base, entry = row
        fields = field_changes(base, review)
        decided = {"review_id": base.id, "version": base.version, "digest": base.digest, "decision": entry.kind, "note": entry.note}
    return {"review_id": review.id, "version": review.version, "digest": review.digest, "decided": decided, "fields": fields}

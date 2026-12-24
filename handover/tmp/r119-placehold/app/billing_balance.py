"""PLACEHOLDER of the records rehearsal of run 119: the shape of part two of AD-59, not its final code.

The real code of part two is written by the code agent in its own clone; this file only gives the rehearsal the
module the ledger names, the pure proration arithmetic with the hand numbers of the design brief, and the three
routes with the request model the identifier inventory pins (`POST /credits` carries `invoice_id`, `credit_id`).
Nothing here writes: the preview route answers a constant body and the credits routes answer the refusal shapes.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/api/tenants/{tenant_id}/billing", tags=["Billing balance"])

US = 1_000_000  # microseconds of one second, the unit the proration arithmetic works in


def prorated(price_from: int, price_to: int, remaining: timedelta, length: timedelta) -> int:
    """The line «phần thời gian còn lại của kỳ hiện tại» of the preview: the remaining fraction of the period times the
    assumed-price difference, in integer arithmetic, rounded half up on the line and away from zero when the difference
    is negative (money the tenant gets back is never rounded down). The remaining time is clamped to 0..length."""
    diff = price_to - price_from
    if diff == 0:
        return 0
    length_us = int(length.total_seconds() * US)
    remaining_us = min(max(int(remaining.total_seconds() * US), 0), length_us)
    line = (abs(diff) * remaining_us * 2 + length_us) // (2 * length_us)
    return line if diff > 0 else -line


class ChangePreview(BaseModel):
    """The body of a plan change, read only: the preview writes nothing (decision 15/12/2026, archive part B)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    plan_code: str
    version: int


class CreditEntry(BaseModel):
    """One append-only entry of the credits ledger; `use` needs `invoice_id`, `expire` needs `credit_id`."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    kind: str = Field(pattern="^(grant|use|expire)$")
    amount_minor: int = Field(gt=0)
    invoice_id: str | None = None
    credit_id: str | None = None
    expires_at: datetime | None = None
    note: str = ""
    request_key: str


@router.post("/subscription/change/preview")
def preview_change(tenant_id: str, body: ChangePreview):
    """The preview answers the line shapes and writes nothing; the real route of part two computes from the period in force."""
    return {"tenant_id": tenant_id, "plan_code": body.plan_code, "version": body.version, "written": False,
            "applies": "next_period", "lines": [], "total_minor": 0}


@router.post("/credits")
def add_credit(tenant_id: str, body: CreditEntry):
    """The append-only entry; the placeholder refuses every write so the rehearsal can never record a credit."""
    raise HTTPException(409, f"placeholder của bản tập dượt, không ghi tín dụng cho {tenant_id}")


@router.get("/credits")
def list_credits(tenant_id: str):
    """The ledger read: entries newest first, the balance and the open invoices with their credited and due parts."""
    return {"tenant_id": tenant_id, "entries": [], "balance_minor": 0, "expired_minor": 0, "invoices": []}

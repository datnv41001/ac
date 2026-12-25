"""The money of one campaign over calendar months (MKT-18). A receipt counts in the month in which it happened, so a refund is money
of its own month and never rewrites the month of the sale; that month names what changed later. Derived from the journal on read."""
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .campaign_operations import entries
from .campaign_planner import campaign_store
from .database import get_db
from .knowledge_store import aware, missing, parse_time
from .models import User
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}", tags=["Period report"])
# Viet Nam keeps one offset all year, so the boundary needs no time zone database.
ZONE = timezone(timedelta(hours=7))
ZONE_NOTE = {"name": "Asia/Ho_Chi_Minh", "utc_offset": "+07:00", "boundary": "A month starts at 00:00 local time and ends before the next one starts"}
MAX_MONTHS = 24
Month = Annotated[str, Query(pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$")]
FIELDS = {"sale": "sales_vnd", "correction": "corrections_vnd", "refund": "refunds_vnd", "cancellation": "cancellations_vnd"}
TAKEN = ("refund", "cancellation")  # reported as the positive amount given back
LIMITS = ["Synthetic sandbox receipts; they are not matched with a bank, a payment gateway or an ERP.",
          "A receipt counts in the month of its stated occurrence time, not of its recording.",
          "The amounts do not show what marketing caused; attribution is reported in the sandbox view."]


def month_of(moment):
    return aware(moment).astimezone(ZONE).strftime("%Y-%m")


def _number(month):
    return int(month[:4]) * 12 + int(month[5:]) - 1


def _start(number):
    return datetime(number // 12, number % 12 + 1, 1, tzinfo=ZONE)


def ledger(rows):
    """Signed VND entries, one for each receipt that moved money: the difference between two versions of the same order."""
    seen, sale_month, found = {}, {}, []
    for event in sorted((row.result for row in rows if row.result["entity"] == "leads"), key=lambda e: e["sequence"]):
        ident, value = event["entity_id"], event["value"]
        gross, refunded = seen.get(ident, (0, 0))
        cancelled = value["state"] == "cancelled"
        now = (0, 0) if cancelled else (value["gross_vnd"], value["refunded_vnd"])
        seen[ident] = now
        amount = (now[0] - now[1]) - (gross - refunded)
        if not amount:
            continue
        kind = "cancellation" if cancelled else "refund" if now[1] != refunded else "correction" if ident in sale_month else "sale"
        month = month_of(parse_time(value["last_event_at"]))
        found.append({"kind": kind, "amount_vnd": amount, "rfq_id": ident, "occurred_at": value["last_event_at"], "month": month,
                      "sale_month": sale_month.setdefault(ident, month), "recorded_at": event["recorded_at"], "receipt_id": event["id"]})
    return found


def _sum(rows, kind):
    total = sum(row["amount_vnd"] for row in rows if row["kind"] == kind)
    return -total if kind in TAKEN else total


def _figures(rows):
    if not rows:  # no receipt is not a measured zero
        return dict.fromkeys((*FIELDS.values(), "net_vnd"))
    return {**{field: _sum(rows, kind) for kind, field in FIELDS.items()}, "net_vnd": sum(row["amount_vnd"] for row in rows)}


def _finding(metric, value, statement, limit, rows):
    return {"metric": metric, "value_vnd": value, "statement": statement, "limit": limit, "receipts": [row["receipt_id"] for row in rows]}


def _late(rows, end):
    return sum(parse_time(row["recorded_at"]) >= end for row in rows)


def _findings(month, end, rows, later, figures, running):
    """Each sentence with its figure, the receipts it was added up from and what it does not say."""
    open_end = "The month is not over; its figures can still change. " if running else ""

    def so_far(mine):
        late = _late(mine, end)
        return open_end + (f"Receipts recorded after the month had ended: {late}. " if late else "")

    if not rows:
        found = [_finding("net_vnd", None, f"No money receipt happened in {month}.",
                          open_end + "Nothing recorded is not proof that nothing was sold.", [])]
    else:
        found = [_finding("net_vnd", figures["net_vnd"], f"Net revenue of {month} is {figures['net_vnd']:,} VND.",
                          so_far(rows) + "Later refunds, corrections and cancellations are not taken off this month.", rows)]
    notes = {"sale": ("Confirmed sales of {m} are {v:,} VND.", "The amount as confirmed in this month, before anything given back."),
             "correction": ("Corrections of {m} change confirmed amounts by {v:,} VND.", "Counted when corrected, not when sold."),
             "refund": ("Refunds of {m} are {v:,} VND; {e:,} VND of them belong to sales of earlier months.",
                        "Counted when refunded; the month of the sale keeps its figures."),
             "cancellation": ("Cancelled orders of {m} take back {v:,} VND.", "What was still confirmed after earlier refunds.")}
    for kind, (statement, limit) in notes.items():
        if mine := [row for row in rows if row["kind"] == kind]:
            value, earlier = figures[FIELDS[kind]], _sum([row for row in mine if row["sale_month"] < month], kind)
            found.append(_finding(FIELDS[kind], value, statement.format(m=month, v=value, e=earlier), so_far(mine) + limit, mine))
    for kind in ("refund", "correction", "cancellation"):
        if after := [row for row in later if row["kind"] == kind]:
            value, months = _sum(after, kind), ", ".join(sorted({row["month"] for row in after}))
            found.append(_finding("later_" + FIELDS[kind], value, f"A later {kind} exists: {value:,} VND of the sales of {month} in {months}.",
                                  f"Known at the time of this report; counted in {months} and not in {month}.", after))
    return found


def _period(number, book, current):
    start, end = _start(number), _start(number + 1)
    month = start.strftime("%Y-%m")
    rows = [row for row in book if row["month"] == month]
    later = [row for row in book if row["sale_month"] == month and row["month"] > month]
    figures, running = _figures(rows), number == current
    return {"month": month, "starts_at": start.isoformat(), "ends_before": end.isoformat(), "status": "running" if running else "ended",
            "figures": figures, "recorded_late": _late(rows, end), "entries": rows,
            "later_changes": {**{FIELDS[kind]: _sum(later, kind) for kind in ("refund", "correction", "cancellation")},
                              "months": sorted({row["month"] for row in later}), "receipts": [row["receipt_id"] for row in later]} if later else None,
            "findings": _findings(month, end, rows, later, figures, running)}


@router.get("/period-report")
def period_report(tenant_id: str, campaign_id: str, from_month: Month, to_month: Month,
                  user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    if not store.approver:  # the journal is restricted to the approvers of the tenant
        missing()
    as_of = aware(store.now())
    first, last, current = _number(from_month), _number(to_month), _number(month_of(as_of))
    if not first <= last <= current or last - first >= MAX_MONTHS:
        raise HTTPException(422, f"Choose 1 to {MAX_MONTHS} months in order, none of them after the current month")
    book = ledger(entries(store, campaign_id))
    periods = [_period(number, book, current) for number in range(first, last + 1)]
    measured = [period["figures"]["net_vnd"] for period in periods if period["entries"]]
    return {"synthetic": True, "campaign_id": campaign_id, "currency": "VND", "time_zone": ZONE_NOTE, "as_of": as_of.isoformat(),
            "net_vnd": sum(measured) if measured else None, "limits": LIMITS, "periods": periods}

"""The service produced for one customer, reconciled per customer (AGY-07): the priced labor with rework apart, the amounts the
signed cost meter verified and the part that is still unmeasured, per campaign and in total. Sales amounts are not part of it."""
from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .campaign_operations import enrich_units, journals, state_of
from .campaign_operations_cost import summarize
from .campaign_planner import campaign_store
from .database import get_db
from .knowledge_store import missing
from .models import Brand, Campaign, Client, User
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}", tags=["Service finance"])


def _amount(values):
    """The sum of the priced entries, or None when none of them is priced: an absent reading is not the integer zero."""
    priced = [value for value in values if value is not None]
    return sum(priced) if priced else None


def _campaign(units, campaign_id):
    coverage = summarize(units)
    labor = [(unit, entry) for unit in units for entry in unit["labor"]]
    rework = [(unit, entry) for unit, entry in labor if entry["phase"] == "rework"]
    verified = [unit["cost_coverage"]["verified_vnd"] for unit in units]
    return {"campaign_id": campaign_id, "work_units": len(units),
            "allocated_vnd": _amount([entry["allocated_cost_vnd"] for _, entry in labor]),
            "production_vnd": _amount([entry["allocated_cost_vnd"] for _, entry in labor if entry["phase"] != "rework"]),
            "unpriced_labor_entries": sum(entry["allocated_cost_vnd"] is None for _, entry in labor),
            "rework": {"entries": len(rework), "seconds": sum(entry["seconds"] for _, entry in rework),
                       "allocated_vnd": _amount([entry["allocated_cost_vnd"] for _, entry in rework]),
                       "packages": list(dict.fromkeys(unit["package_id"] for unit, _ in rework))},
            "closed_statements": sum(bool(unit.get("cost_statement")) for unit in units),
            "verified_units": sum(value is not None for value in verified), "verified_vnd": _amount(verified),
            "unmeasured": {"units": sum(bool(unit["cost_coverage"]["missing"]) for unit in units),
                           "token_attempts": coverage["unmeasured_token_attempts"], "cost_status": coverage["cost_status"]}}


def _total(rows):
    def kept(*path):
        values = [row[path[0]] if len(path) == 1 else row[path[0]][path[1]] for row in rows]
        return _amount(values)

    return {"campaigns": len(rows), "work_units": sum(row["work_units"] for row in rows),
            "allocated_vnd": kept("allocated_vnd"), "production_vnd": kept("production_vnd"),
            "rework_vnd": kept("rework", "allocated_vnd"), "rework_entries": sum(row["rework"]["entries"] for row in rows),
            "rework_seconds": sum(row["rework"]["seconds"] for row in rows),
            "unpriced_labor_entries": sum(row["unpriced_labor_entries"] for row in rows),
            "verified_vnd": kept("verified_vnd"), "unmeasured_units": sum(row["unmeasured"]["units"] for row in rows)}


@router.get("/service-finance")
def service_finance(tenant_id: str, client_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    # The journal of a campaign is restricted to the approvers of its tenant; the statement is read with the same authority.
    if require_tenant(db, user, tenant_id, "viewer").role not in ("admin", "owner"):
        missing()
    if not db.scalar(select(Client.id).filter_by(tenant_id=tenant_id, id=client_id)):
        missing()
    campaigns = dict(db.execute(select(Campaign.id, Campaign.brand_id).join(Brand, Brand.id == Campaign.brand_id)
                                .where(Campaign.tenant_id == tenant_id, Brand.tenant_id == tenant_id, Brand.client_id == client_id)
                                .order_by(Campaign.id)).all())
    journal, stores, rows = journals(db, tenant_id, client_id, list(campaigns)), {}, []
    for campaign_id, brand_id in campaigns.items():
        units = list(state_of(journal[campaign_id])["work_units"].values())
        if units:  # the scope is checked once per brand; a campaign without commissioned work has nothing to look up
            if brand_id not in stores:
                stores[brand_id] = campaign_store(db, user, tenant_id, campaign_id, write=False)
            enrich_units(stores[brand_id], campaign_id, units)
        rows.append(_campaign(units, campaign_id))
    return {"synthetic": True, "tenant_id": tenant_id, "client_id": client_id, "money": "simulated_vnd", "campaigns": rows, "total": _total(rows)}

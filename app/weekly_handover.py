"""The weekly handover of one campaign (WF-23): late work and rework, who takes each unit and its new day.

The list is derived from the sandbox journal of the approved plan, so nobody can leave a late unit out. An approver hands it over on
the digest that was read; the person named accepts. The work itself, its days and its cost are not changed here, and amounts are not
part of a handover, because every member of staff reads it."""
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, Field
from sqlalchemy.orm import Session

from .campaign_operations import enrich_units, entries, state_of
from .campaign_operations_contracts import Id
from .campaign_planner import active_plan, campaign_store
from .campaign_schedule import plan_day
from .database import get_db
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import aware, canonical, conflict, digest, missing, parse_time, stamp
from .models import User, new_id
from .period_report import ZONE
from .security import current_user
from .staff_directory import can_take_work
from .work_order_delay import schedule

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/weekly-handovers", tags=["Weekly handover"])
HAND, ACCEPT = "weekly_handover", "weekly_handover_accept"
DONE = ("fixture_accepted", "business_accepted")


def _day(value):
    date.fromisoformat(value)
    return value


def _monday(value):
    if date.fromisoformat(value).weekday():
        raise ValueError("A week is named by its Monday")
    return value


ISO = r"^20\d\d-\d\d-\d\d$"
Day = Annotated[str, Field(pattern=ISO), AfterValidator(_day)]
Monday = Annotated[str, Field(pattern=ISO), AfterValidator(_monday)]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Line(Input):
    package_id: Id
    receiver_id: Ref
    new_due: Day
    note: Annotated[str, Field(min_length=1, max_length=400)]


class Handover(Input):
    key: Key
    week: Monday
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    expected_digest: Digest
    lines: Annotated[list[Line], Field(max_length=20)]


class Acceptance(Input):
    key: Key
    digest: Digest


def items_of(units, rows, approved_on, monday, today):
    """The units of a plan that are past their day and not accepted, sent back by the customer, slipped in this week, or were reworked in it."""
    def within(moment):
        return monday <= parse_time(moment).astimezone(ZONE).date() < monday + timedelta(days=7)

    by_package, found = {u["package_id"]: u for u in units}, []
    for row in rows:
        if not (unit := by_package.get(row["package_id"])):
            continue
        due, is_open = approved_on + timedelta(days=row["effective_due_day"]), unit["status"] not in DONE
        slips = [h for p in row["delayed_by"] for h in (by_package.get(p, {}).get("delay") or {}).get("history", []) if within(h["at"])]
        rework = [entry for entry in unit["labor"] if entry["phase"] == "rework" and within(entry["at"])]
        if rework or is_open and (due < today or slips or unit["status"] == "rejected"):
            found.append({"package_id": row["package_id"], "unit_id": unit["id"], "status": unit["status"], "open": is_open,
                          "planned_due": (approved_on + timedelta(days=row["due_day"])).isoformat(), "due": due.isoformat(),
                          "delayed_by": row["delayed_by"], "reasons": [h["reason"] for h in slips],
                          "rework": {"entries": len(rework), "seconds": sum(entry["seconds"] for entry in rework)}})
    return found


def handovers(s, campaign_id):
    """Every handover of the campaign, the newest first, with the acceptance of each line. `moved_to` is the newer week whose handover in
    force names the same work: it is taken there, and nobody accepts it here any more."""
    accepted, rows, newest, named = {}, [], {}, {}
    for row in s.db.scalars(s.query(Record).where(Record.operation.in_((HAND, ACCEPT)), Record.result["campaign_id"].as_string() == campaign_id)):
        if row.operation == HAND:
            rows.append(row.result)
        else:
            accepted.update({(row.result["handover_id"], row.result["receiver_id"], package): row.result["accepted_at"] for package in row.result["packages"]})
    for row in rows:
        newest[row["week"]] = max(row["revision"], newest.get(row["week"], 0))
    found = []
    for row in sorted(rows, key=lambda r: (r["week"], r["revision"]), reverse=True):
        current = row["revision"] == newest[row["week"]]
        found.append({**row, "state": "current" if current else "replaced", "lines": [
            {**line, "accepted_at": accepted.get((row["id"], line["receiver_id"], line["package_id"])),
             "moved_to": week if (week := named.get(line["package_id"])) and week > row["week"] else None} for line in row["lines"]]})
        if current:
            named = {line["package_id"]: row["week"] for line in row["lines"]} | named
    return found


def open_week(week, now):
    """This week or the one before: only their handovers are made and shown on the screen."""
    return 0 <= (aware(now).astimezone(ZONE).date() - date.fromisoformat(week)).days < 14


def work_of(s, campaign_id, week):
    today, monday = aware(s.now()).astimezone(ZONE).date(), date.fromisoformat(week)
    if not open_week(week, s.now()):
        conflict("A handover is made for this week or the one before")
    plan = active_plan(s, campaign_id, revalidate=False)
    state = state_of(entries(s, campaign_id))
    units = [u for u in state["work_units"].values() if u["plan_id"] == plan["id"]]
    enrich_units(s, campaign_id, units)
    items = items_of(units, schedule(state, plan)[0], plan_day(parse_time(plan["approval"]["at"])), monday, today)
    basis = {"week": week, "plan_id": plan["id"], "plan_digest": plan["digest"], "items": items}
    revision = max((h["revision"] for h in handovers(s, campaign_id) if h["week"] == week), default=0)
    return {**basis, "revision": revision, "digest": digest(canonical(basis))}, today


def _store(write, approvers):
    def store(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        s = campaign_store(db, user, tenant_id, campaign_id, write=write)
        if approvers and not s.approver:  # the journal is restricted to the approvers of the tenant
            missing()
        return s
    return store


@router.get("")
def listed(campaign_id: str, s=Depends(_store(False, False))):
    return handovers(s, campaign_id)


@router.get("/{week}/work")
def work(campaign_id: str, week: Monday, s=Depends(_store(False, True))):
    return work_of(s, campaign_id, week)[0]


@router.post("", status_code=201)
def hand_over(campaign_id: str, body: Handover, s=Depends(_store(True, True))):
    def make(at):
        read, today = work_of(s, campaign_id, body.week)
        if (body.expected_revision, body.expected_digest) != (read["revision"], read["digest"]):
            conflict("The work of the week changed; read it again")
        named, needed = [line.package_id for line in body.lines], [item["package_id"] for item in read["items"] if item["open"]]
        if sorted(named) != sorted(needed):
            conflict("Name every open unit of the week exactly once: " + ", ".join(needed))
        for line in body.lines:
            if not can_take_work(s.db, s.scope["tenant_id"], line.receiver_id):
                conflict("The receiver is a member of staff who may write")
            if date.fromisoformat(line.new_due) < today:
                conflict("The new day cannot lie in the past")
        made = {"id": new_id(), "campaign_id": campaign_id, "week": body.week, "revision": read["revision"] + 1, "plan_id": read["plan_id"],
                "work_digest": read["digest"], "items": read["items"], "lines": [line.model_dump() for line in body.lines],
                "handed_by": s.actor, "handed_at": stamp(at)}
        return {**made, "digest": digest(canonical(made))}, "internal", None
    return s.command(HAND, body, make, target=campaign_id)


@router.post("/{handover_id}/accept")
def accept(campaign_id: str, handover_id: str, body: Acceptance, s=Depends(_store(True, False))):
    def make(at):
        found = next((h for h in handovers(s, campaign_id) if h["id"] == handover_id), None)
        mine = [line for line in found["lines"] if line["receiver_id"] == s.actor] if found else []
        if not mine:
            missing()
        if found["state"] != "current" or found["digest"] != body.digest:
            conflict("The handover changed; read it again")
        mine = [line for line in mine if not line["moved_to"]]
        if not mine:
            conflict("This work was handed over again in a newer week")
        if mine[0]["accepted_at"]:
            conflict("You already accepted this handover")
        return {"campaign_id": campaign_id, "handover_id": handover_id, "digest": body.digest, "receiver_id": s.actor,
                "packages": [line["package_id"] for line in mine], "accepted_at": stamp(at)}, "internal", None
    return s.command(ACCEPT, body, make, target=[campaign_id, handover_id])

"""The stop condition of every task of a goal (AIO-01). A task is a work package of a campaign plan: it has an owner, inputs, an output
and a condition that ends it. It is done when the client accepts it; it stops, and the approver is asked, when its due day passes its last
day or its recorded effort uses up its cap. The planner may set both limits. Without them the last day of the plan applies and the plan
carries no new key, so the digest of every earlier plan stays as it is. Nothing here starts, ends or blocks work: progress is derived on read."""
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from .c3_customer_assets import labels
from .campaign_schedule import plan_day
from .database import get_db
from .knowledge_contracts import Input
from .knowledge_store import canonical, conflict, digest, missing, parse_time, stamp
from .models import User
from .security import current_user
from .work_order_delay import horizon, inputs, schedule

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/engine", tags=["Campaign planner"])


class Stop(Input):
    # no fixed ceiling: attach() holds it to the last day of the plan, which a far time of use may put years ahead
    last_day: Annotated[int, Field(strict=True, ge=1)] | None = None
    max_effort_minutes: Annotated[int, Field(strict=True, ge=1, le=100_000)] | None = None

    @model_validator(mode="after")
    def names_a_limit(self):
        if self.last_day is None and self.max_effort_minutes is None:
            raise ValueError("Name a last day or an effort cap")
        return self


Stops = Annotated[dict[Annotated[str, Field(min_length=1, max_length=40)], Stop], Field(min_length=1, max_length=8)]


def plan_last_day(plan):
    """The last day a task of the plan may name; day 1 is the day of approval."""
    latest = horizon(plan)
    return plan["duration_days"] if latest is None else latest


def attach(plan, stops):
    """The proposed plan with the limits the planner set, under its digest; the same plan when none was set."""
    if not stops:
        return plan
    due, latest = {p["id"]: p["due_day"] for p in plan["work_packages"]}, plan_last_day(plan)
    if unknown := sorted(set(stops) - set(due)):
        conflict("This plan has no task named " + ", ".join(unknown))
    for package, stop in stops.items():
        if stop.last_day is not None and not due[package] <= stop.last_day <= latest:
            conflict(f"The last day of {package} must be from its due day {due[package]} to the last day of the plan {latest}")
    body = {k: v for k, v in plan.items() if k != "digest"}
    body["stop_conditions"] = {package: stop.model_dump(exclude_none=True) for package, stop in stops.items()}
    return {**body, "digest": digest(canonical(body))}


def condition(plan, package):
    """The stop condition of one task, as limits and as sentences in the language of the plan."""
    own = plan.get("stop_conditions", {}).get(package, {})
    day, cap = own.get("last_day", plan_last_day(plan)), own.get("max_effort_minutes")
    if plan["locale"].lower().startswith("vi"):
        done = "Khách hàng duyệt bản giao của việc này."
        stop = f"Việc kéo quá ngày {day} (ngày 1 là ngày duyệt)" + (f", hoặc công đã ghi đạt {cap} phút" if cap else "") + ": dừng và hỏi người duyệt kế hoạch."
    else:
        done = "The client accepts the output of this task."
        stop = f"The task runs past day {day} of the plan (day 1 is the day of approval)" + (f", or its recorded effort reaches {cap} minutes" if cap else "") + ": stop and ask the plan approver."
    return {"done_when": done, "stop_when": stop, "last_day": day, "max_effort_minutes": cap}


def tasks(plan, state, now):
    """Every task of the plan with owner, inputs, output, stop condition and, once the plan is approved, whether the stop is reached."""
    from .campaign_operations import GROUP

    names = labels(plan["locale"])
    units = {u["package_id"]: u for u in state["work_units"].values() if u["plan_id"] == plan["id"]}
    effective = {row["package_id"]: row["effective_due_day"] for row in schedule(state, plan)[0]}
    today = (plan_day(now) - plan_day(parse_time(plan["approval"]["at"]))).days + 1 if plan["approval"] else None
    rows = []
    for package in plan["work_packages"]:
        name, unit = package["id"], units.get(package["id"], {})
        stop, accepted = condition(plan, name), unit.get("acceptance") or {}
        effort = sum(entry["seconds"] for entry in unit.get("labor", []))
        reached = []
        if accepted.get("plan_id") == plan["id"] and accepted["status"] != "rejected":
            status = "done"
        elif plan["status"] != "approved":
            status = plan["status"]
        else:
            if max(effective[name], today) > stop["last_day"]:
                reached.append("last_day")
            if stop["max_effort_minutes"] and effort >= stop["max_effort_minutes"] * 60:
                reached.append("max_effort_minutes")
            status = "stop" if reached else "open"
        kind = "strategy" if name in ("strategy", "measurement") else "landing"
        rows.append({"id": name, "owner": package["role"], "output": names[GROUP[name]], "criteria": package["criteria"],
                     "inputs": {"tasks": [k for k in inputs(name) if k in effective],
                                "manifest": plan["manifests"].get(kind) or plan["manifests"].get("strategy")},
                     "due_day": package["due_day"], "effective_due_day": effective[name], "effort_seconds": effort,
                     "stop": stop, "status": status, "reached": reached})
    return rows


def check_approval(store, campaign_id, plan):
    """Called inside the approval, once its work is commissioned: work that is already past its stop is not started again."""
    from .campaign_operations import entries, state_of

    now = store.now()
    accepted = {**plan, "status": "approved", "approval": {"at": stamp(now)}}
    if over := [t["id"] for t in tasks(accepted, state_of(entries(store, campaign_id)), now) if t["status"] == "stop"]:
        conflict("The stop condition is already reached for " + ", ".join(over) + ". Propose a revision with another limit")


@router.get("/plans/{plan_id}/tasks")
def read_tasks(tenant_id: str, campaign_id: str, plan_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    from .campaign_operations import entries, state_of
    from .campaign_planner import campaign_store, history

    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    plan = next((p for p in history(store, campaign_id) if p["id"] == plan_id), None) if store.approver else None
    if not plan:
        missing()
    rows = tasks(plan, state_of(entries(store, campaign_id)), store.now())
    return {"plan_id": plan_id, "plan_digest": plan["digest"], "revision": plan["revision"], "goal": plan["objective"],
            "target_outcome": plan["target_outcome"], "tasks": rows, "reached": [t["id"] for t in rows if t["status"] == "stop"]}

"""A late input moves the work that depends on it (AGY-05). Which package of a plan waits for which other is the product's own
map: it is read from what each package produces and is not stored in the plan, so no plan digest and no commission fingerprint
changes. A delay is one sandbox receipt on the late unit; the days of the units that depend on it are derived when read."""
from datetime import date

from .campaign_planner_pack import PACKAGES
from .knowledge_store import conflict, missing, stamp

# The strategy decides segments and channels; the measurement names the KPI and the reconciliation method; the search copy
# matches the page; the calendar lists every package with its recipient and QA milestone.
FEEDS = {"strategy": ("social", "ad", "calendar"), "measurement": ("calendar",), "landing": ("seo", "calendar"),
         "seo": ("calendar",), "social": ("calendar",), "ad": ("calendar",), "creative_brief": ("calendar",), "calendar": ()}
IN_PRODUCTION = ("requested", "generated", "qa_passed")


def _reach(start, follows):
    """Every package reached from the start over the map, in the order met; the start itself is not among them."""
    found, frontier = [], [start]
    while frontier:
        for other in follows(frontier.pop()):
            if other not in found:
                found.append(other)
                frontier.append(other)
    return found


def inputs(package):
    """Every package this one waits for, directly or through another, in the order of the package table."""
    found = _reach(package, lambda k: [earlier for earlier in FEEDS if k in FEEDS[earlier]])
    return tuple(k for k in PACKAGES if k in found)


def dependents(package):
    """Every package that waits for this one, directly or through another."""
    return tuple(_reach(package, lambda k: FEEDS[k]))


def horizon(plan):
    """The last day a due day may name, or None when the plan promised no time of use."""
    if plan.get("schedule") != "backward_from_usage":
        return None
    return (date.fromisoformat(plan["usage_date"]) - date.fromisoformat(plan["scheduled_from"])).days


def schedule(state, plan):
    """The due days of one plan's packages as they stand now, and whether a backward schedule still fits its time of use."""
    due = {p["id"]: p["due_day"] for p in plan["work_packages"]}
    late = {u["package_id"]: u["delay"]["total_days"] for u in state["work_units"].values()
            if u["plan_id"] == plan["id"] and u.get("delay") and u["package_id"] in due}
    slip = {}

    def moved(package):
        if package not in slip:
            slip[package] = max([late.get(package, 0), *(moved(earlier) for earlier in inputs(package))])
        return slip[package]

    rows = [{"package_id": package, "due_day": day, "effective_due_day": day + moved(package), "depends_on": list(inputs(package)),
             "delayed_by": [earlier for earlier in inputs(package) + (package,) if late.get(earlier)]} for package, day in due.items()]
    latest = horizon(plan)
    return rows, None if latest is None else all(row["effective_due_day"] <= latest for row in rows)


def delay(cmd, state, plan, store):
    """One receipt on the late unit: the days it has slipped so far and the work that moved with it."""
    unit = next((u for u in state["work_units"].values() if u["plan_id"] == plan["id"] and cmd.package_id in (u["id"], u["package_id"])), None)
    if not unit or cmd.package_id not in {p["id"] for p in plan["work_packages"]}:
        missing()
    if unit["status"] not in IN_PRODUCTION:
        conflict("Only work still in production can be delayed")
    prior = unit.get("delay") or {}
    days = {p["id"]: p["due_day"] for p in plan["work_packages"]}
    total = prior.get("total_days", 0) + cmd.slip_days
    row = {**unit, "delay": {"total_days": total, "history": [*prior.get("history", []), {
        "days": cmd.slip_days, "reason": cmd.reason, "at": stamp(store.now()), "by": store.actor}], "shifted": [
        {"package_id": later, "from": days[later], "to": days[later] + total} for later in dependents(cmd.package_id) if later in days]}}
    row["delay"]["schedule_fits"] = schedule({**state, "work_units": {**state["work_units"], unit["id"]: row}}, plan)[1]
    return "work_units", unit["id"], row

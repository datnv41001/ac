"""Burn of an approved plan's simulated budget: what was spent against the approved cap, and what is not measured yet.

Simulated VND of that one plan. Production cost is a separate pool: it is summed once every unit's meter is verified; an
unverified unit is reported as unmeasured, never estimated (a manual estimate does not certify an invoice). Micro-USD of AI
runs are not mixed in.
"""


def summarize_burn(plan, actions, units):
    """plan: an approved plan (a mapping) or None; actions: sandbox action rows; units: work units already enriched by costs.summarize."""
    if not plan:
        return None
    mine = [a for a in actions if a["plan_id"] == plan["id"]]
    spent = sum(a["cost_vnd"] for a in mine if a["state"] == "executed")
    # Booked but not yet executed spend still counts against what is left, as it does when an action is authorized.
    committed = spent + sum(a["cost_vnd"] for a in mine if a["state"] in ("authorized", "failed"))
    # What other plans of the campaign executed stays spent after a replan, by the rule that refuses an action.
    others = sum(a["cost_vnd"] for a in actions if a["plan_id"] != plan["id"] and a["state"] == "executed")
    cap = plan["budget_vnd"]
    own = [u for u in units if u["plan_id"] == plan["id"]]
    verified = [(u.get("cost_coverage") or {}).get("verified_vnd") for u in own]
    unmeasured = sum(value is None for value in verified)
    return {
        "plan_id": plan["id"],
        "plan_digest": plan["digest"],
        "period": "plan_lifetime",
        "money": "simulated_vnd",
        "cap_vnd": cap,
        "spent_vnd": spent,
        "committed_vnd": committed,
        "other_plans_spent_vnd": others,
        "remaining_vnd": cap - committed - others,
        "burn_ratio": spent / cap if cap else None,
        "units": len(own),
        "unmeasured_units": unmeasured,
        "production_cost_vnd": sum(verified) if own and not unmeasured else None,
        "status": "unmeasured_production_cost" if unmeasured else "all_measured" if own else "no_work_units",
    }

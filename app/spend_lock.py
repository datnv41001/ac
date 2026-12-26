"""The spend lock (MKT-10): the forecast, the cap and the owner of an approved plan, locked together before anything can spend.

One digest covers every term and the plan it belongs to. An approver proposes the terms and a different one approves that digest; a
change of any term is a new revision that needs its own approval. An action that could spend is authorized and executed only under
the lock in force, and one authorized under earlier terms never runs. All money is simulated and a forecast is an estimate; the cap
counts spend the way the plan budget does, with everything the campaign has already executed. The same gate asks for the ad account."""

from . import ad_accounts
from .c3_reviewer import active_approver
from .campaign_operations_contracts import ProposeSpendLock
from .knowledge_store import canonical, conflict, digest, stamp

TERMS = ("campaign_id", "plan_id", "plan_digest", "revision", "money", "forecast", "cap_vnd", "owner_id")


def current(state, plan):
    """The last approved lock of this plan. A newer proposal changes nothing until it is approved."""
    held = [row for row in state["spend_locks"].values() if row["status"] == "approved" and row["plan_id"] == plan["id"]]
    return max(held, key=lambda row: row["revision"], default=None)


def _in_force(lock, store, *, hold=False):
    """The owner and the approver of a lock are still approvers of this agency; `hold` keeps that true until the commit."""
    people = sorted({lock["owner_id"], lock["approved_by"]})
    return all([active_approver(store.db, store.scope["tenant_id"], person, lock=hold) for person in people])


def view(state, plan, store):
    lock = current(state, plan) if plan else None
    return {**lock, "in_force": _in_force(lock, store)} if lock else None


def command(cmd, state, plan, store):
    rows = state["spend_locks"]
    latest = max(rows.values(), key=lambda row: row["revision"], default=None)
    if isinstance(cmd, ProposeSpendLock):
        if cmd.expected_revision != (latest["revision"] if latest else 0):
            conflict("The spend lock has a newer revision; reload it")
        if cmd.cap_vnd > plan["budget_vnd"]:
            conflict("The cap is above the approved plan budget")
        if cmd.forecast.spend_high_vnd > cmd.cap_vnd:
            conflict("The forecast spend is above the cap")
        if not active_approver(store.db, store.scope["tenant_id"], cmd.owner_id, lock=True):
            conflict("The owner of the spend must be a current approver of this agency")
        row = {"campaign_id": plan["campaign_id"], "plan_id": plan["id"], "plan_digest": plan["digest"],
               "revision": cmd.expected_revision + 1, "money": "simulated_vnd", "cap_vnd": cmd.cap_vnd, "owner_id": cmd.owner_id,
               "forecast": {**cmd.forecast.model_dump(mode="json"), "label": "estimate"}}
        row.update(id=f"spend-lock-{row['revision']}", digest=digest(canonical({name: row[name] for name in TERMS})), status="proposed",
                   proposed_by=store.actor, proposed_at=stamp(store.now()), approved_by=None, approved_at=None)
        return "spend_locks", row["id"], row
    if not latest or latest["status"] != "proposed" or latest["plan_id"] != plan["id"] or latest["digest"] != cmd.expected_digest:
        conflict("Approve the current proposed spend lock and its digest")
    if latest["proposed_by"] == store.actor:
        conflict("A different approver must approve the spend lock")
    row = {**latest, "status": "approved", "approved_by": store.actor, "approved_at": stamp(store.now())}
    if not _in_force(row, store, hold=True):
        conflict("The owner of this spend lock is no longer an approver; propose a new one")
    return "spend_locks", row["id"], row


def could_spend(action):
    # A paid placement is a spending action even when it was booked without a cost.
    return action["cost_vnd"] > 0 or (action.get("target") or {}).get("channel") == "paid_media"


def require(cmd, state, plan, store, *, inspect=None):
    """Refuse to authorize or execute an action that could spend outside the lock in force; else what its receipt records."""
    action = state["actions"].get(cmd.action_id)
    if cmd.kind not in ("authorize", "execute") or not action or action["plan_id"] != plan["id"] or not could_spend(action):
        return {}
    lock = current(state, plan)
    if not lock:
        conflict("Approve a spend lock (forecast, cap and owner) before an action that could spend")
    if cmd.kind == "execute" and action.get("spend_lock_digest") != lock["digest"]:
        conflict("The spend lock changed after this action was authorized; cancel it and schedule it again")
    if not _in_force(lock, store, hold=not inspect):
        conflict("The owner or the approver of the spend lock is no longer an approver; approve a new spend lock")
    ad_accounts.require(store, action, inspect)
    committed = sum(a["cost_vnd"] for a in state["actions"].values() if a["id"] != action["id"] and (
        a["state"] == "executed" or (a["plan_id"] == plan["id"] and a["state"] in ("authorized", "failed"))))
    if committed + action["cost_vnd"] > lock["cap_vnd"]:
        conflict("This action would exceed the cap of the spend lock")
    return {"spend_lock_digest": lock["digest"]}

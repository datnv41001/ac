"""What a person may be offered on the campaign screen: the refusal the next click would get now, and names instead of ids.

A refusal is asked from the code that decides on the click itself, without its row locks and without storing the result, so the screen
and the list of the local dispatcher cannot promise more than the server keeps. It is advice only: every command is checked again."""
from fastapi import HTTPException
from sqlalchemy import select

from . import ad_accounts, campaign_operations as operations, spend_lock
from .campaign_operations_contracts import DecideAction, Execute, PreviewAction
from .campaign_planner import active_plan
from .delivery_models import PortalInvitation
from .models import Membership, User


class Inspection:
    """Marks a question without locks. What depends on the document alone is asked once for all its actions, a refusal included."""

    def __init__(self):
        self.answers = {}

    def once(self, key, ask):
        if key not in self.answers:
            try:
                self.answers[key] = ask(), None
            except HTTPException as refused:
                self.answers[key] = None, refused
        value, refused = self.answers[key]
        if refused:
            raise HTTPException(refused.status_code, refused.detail)
        return value


def outlook(store, user, campaign_id, state):
    """A function (command kind, action) -> the reason of the refusal, or None. The plan is checked once for all actions."""
    try:
        plan, stopped = active_plan(store, campaign_id, lock_targets=False), None
    except HTTPException as refused:
        plan, stopped = None, refused.detail

    inspect = Inspection()

    def refusal(kind, row):
        """The plain click does not name the account that was named later. When nothing else stands in the way, that is the answer."""
        why = asked(kind, row, (row.get("ad_account") or {}).get("digest") if kind == "authorize" else None)
        return why or (ad_accounts.UNREAD if kind == "authorize" and row.get("account_named_by") and row.get("ad_account") else None)

    def asked(kind, row, account):
        if stopped:
            return stopped
        if row["plan_id"] != plan["id"]:
            return "Campaign revision is no longer active"
        if not row.get("deliverable_id"):  # one incomplete old record must not take the whole screen away
            return "Document does not belong to a commissioned workflow of this plan"
        dispatched = row.get("execution_mode") == "scheduled"
        named = {"request_id": "outlook", "plan_id": row["plan_id"], "action_id": row["id"], "kind": kind}
        read, target = row.get("preview"), row.get("target")
        try:
            if kind == "retarget_action":  # whatever the new target is, the document has to stand
                operations.current_asset(store, user, campaign_id, plan, row["deliverable_id"], row["asset_revision"], row["asset_digest"],
                                         gate=True, inspect=inspect)
                return None
            if kind == "execute":
                cmd = Execute(**named, preview_id=read["id"] if read and not dispatched else None)
            else:
                cmd = (PreviewAction if kind == "preview_action" else DecideAction)(**named, target_digest=target["capability_digest"] if target else None, account_digest=account)
            spend_lock.require(cmd, state, plan, store, inspect=inspect)
            operations.action_command(cmd, state, plan, store, user, campaign_id, dispatched=dispatched and kind == "execute", inspect=inspect)
        except HTTPException as refused:
            return refused.detail
        return None
    return refusal


def refusals(store, user, campaign_id, state):
    """{action id: {command kind: reason}} for the pending actions of the active plan; an action without an entry is not refused."""
    pending = [row for row in state["actions"].values() if row["state"] in ("scheduled", "authorized", "failed")]
    if not pending:
        return {}
    ask, found = outlook(store, user, campaign_id, state), {}
    for row in pending:
        kinds = ["authorize"] if row["state"] == "scheduled" else ["execute", *(["preview_action"] if row.get("target") else [])]
        if said := {kind: why for kind in [*kinds, "retarget_action"] if (why := ask(kind, row))}:
            found[row["id"]] = said
    return found


def people(store, ids):
    """{id: {email, role}} for an approver. Row security shows the account of the reader only, so the address of a colleague comes from
    the invitation they accepted; the founder never had one and is named by the role, which one person of a workspace holds."""
    tenant, ids = store.scope["tenant_id"], sorted({person for person in ids if person})
    if not ids or not store.approver:
        return {}
    invited = store.db.execute(select(PortalInvitation.user_id, PortalInvitation.email).where(
        PortalInvitation.tenant_id == tenant, PortalInvitation.state == "accepted", PortalInvitation.user_id.in_(ids)))
    emails = dict(invited.all()) | dict(store.db.execute(select(User.id, User.email).where(User.id == store.actor)).all())
    roles = dict(store.db.execute(select(Membership.user_id, Membership.role).where(Membership.tenant_id == tenant, Membership.user_id.in_(ids))).all())
    return {person: {"email": emails.get(person), "role": roles.get(person)} for person in ids}


def named(state):
    """The ids of the people whose part in this campaign the screen tells."""
    fields = {"actions": ("scheduled_by", "authorized_by", "retargeted_by", "account_named_by"), "spend_locks": ("owner_id", "proposed_by", "approved_by"),
              "appointments": ("assignee_id",), "leads": ("assignee_id",)}
    return {row.get(field) for bucket, names in fields.items() for row in state[bucket].values() for field in names}

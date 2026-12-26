"""The preview of an outgoing effect (AIO-05): what an authorized sandbox action would do, before it does it.

A preview holds the effect itself (destination, public fields, content digest) and the right it uses: the authorization, the
membership epoch of the authorizer and the approval of the content group. Execution derives both again under the campaign lock
and stops before the effect when either differs, so an authorizer who lost the role and got it back needs a new preview too. Nothing
here sends: the targets are the fixed local destinations of the sandbox and every effect reports `external_writes` 0."""
from . import ad_accounts, campaign_operations_capabilities as capabilities
from .c3_reviewer import active_approver
from .knowledge_store import conflict, stamp
from .models import new_id
from .spend_lock import could_spend

AGAIN = "; preview the outgoing effect again"


def _right(store, campaign_id, row, inspect=None):
    from .campaign_role_desk import member_epoch

    if not active_approver(store.db, store.scope["tenant_id"], row["authorized_by"], lock=not inspect):
        conflict("Execution authority was withdrawn" + AGAIN)
    # The epoch moves with every change of the membership; the role only names the signed read and grants nothing.
    epoch = member_epoch(store, campaign_id, row["authorized_by"], "marketing_operator")
    return {"authorized_by": row["authorized_by"], "authorization": row.get("authorization"), "membership_epoch": epoch,
            "approval_receipt": row["target"]["approval_receipt"]}


def effect(store, doc, row, *, inspect=None):
    """What the action does, and for a paid one the ad account it pays from."""
    done = capabilities.perform(store, doc, row["target"], inspect=inspect)
    return {**done, "ad_account": ad_accounts.require(store, row, inspect)} if could_spend(row) else done


def preview(store, campaign_id, doc, row, *, inspect=None):
    if row["state"] not in {"authorized", "failed"}:
        conflict("Only an authorized action that did not run yet has an outgoing effect to preview")
    if not row.get("target"):
        conflict("This action names no target; retarget it first")
    return {**row, "preview": {"id": new_id(), "by": store.actor, "at": stamp(store.now()),
                               "effect": effect(store, doc, row, inspect=inspect),
                               "right": _right(store, campaign_id, row, inspect)}}


def retarget(store, doc, row, target):
    """The same approved document goes to another target; the authorization of the old target does not carry over."""
    if row["state"] not in {"scheduled", "authorized", "failed"}:
        conflict("Only pending sandbox work can change its target")
    bound = capabilities.bind(store, doc, target)
    kept = {k: v for k, v in row.items() if k != "spend_lock_digest"}  # the lock belonged to the withdrawn authorization
    return {**kept, "target": bound, "execution_mode": bound["mode"], "state": "scheduled",
            "authorized_by": None, "authorization": None, "retargeted_by": store.actor}


def require_read(cmd, row):
    """A target can move between the reading and the click: a decision that names one, and any authorization of a moved one, must match."""
    named, held = getattr(cmd, "target_digest", None), (row.get("target") or {}).get("capability_digest")
    if named != held and (named or (cmd.kind == "authorize" and row.get("retargeted_by"))):
        conflict("The target is not the one you read; reload the action and name its target digest")


def require_current(store, campaign_id, doc, row, preview_id, *, dispatched, inspect=None):
    """Refuse an execution whose preview no longer tells the truth. An action that was never previewed nor moved has none to check."""
    seen = row.get("preview")
    if not seen:
        if row.get("retargeted_by"):
            conflict("The target changed" + AGAIN)
        if preview_id:
            conflict("This action has no current preview with that ID")
        return
    now = effect(store, doc, row, inspect=inspect)
    if seen["effect"] != now:
        if {**seen["effect"], "ad_account": None} == {**now, "ad_account": None}:
            conflict("The ad account changed after the preview" + AGAIN)
        conflict("The target changed after the preview" + AGAIN)
    if seen["right"] != _right(store, campaign_id, row, inspect):
        conflict("The right changed after the preview" + AGAIN)
    # The local dispatcher saw no preview and names none; whoever executes by hand names the one that was read.
    if preview_id != seen["id"] and not (dispatched and preview_id is None):
        conflict("Name the current preview of this action")

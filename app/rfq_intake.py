"""A11: whoever answers the telephone writes the request down. Sales and the coordinator of a campaign record it at revision 1, unassigned.

The person says only what the customer said. The product and its selling unit come from the plan in force, the state is computed, and the
consent is kept the way the first quotation keeps it, so nobody asks for it again. What is missing never stops the record; without consent
the request is counted, keeps no free text and goes no further. There is no field for a name or a telephone number: those belong to the lead desk."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, model_validator
from sqlalchemy import select

from . import campaign_operations_crm as crm, intake_places, rfq_advice
from .campaign_operations_contracts import RFQ, ManualConsent, Note, Observation
from .campaign_planner import revisions
from .input_rules import Day
from .knowledge_contracts import Amount, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .lead_desk import Open, _open_text
from .models import new_id

ROLES = ("sales_recipient", "marketing_operator")
OPERATION = "campaign_sandbox_v2"
# What the recording of a request reads of a plan. The budget and the rest stay with the approvers.
READ = ("id", "product_id", "product", "selling_unit", "buyer_action", "secondary_conversions")
REFUSED = {
    "no_plan": "Chiến dịch chưa có kế hoạch được duyệt nên chưa ghi được phiếu. Hãy báo điều phối.",
    "busy": "Hồ sơ doanh nghiệp đang được cập nhật. Thử lại sau ít phút.",
    "stale": "Căn cứ của kế hoạch đã thay đổi hoặc hết hạn. Điều phối cần cập nhật kế hoạch trước khi ghi phiếu.",
    "no_quotes": "Kế hoạch đang chạy không nhận yêu cầu báo giá. Hãy hỏi điều phối nơi ghi yêu cầu này.",
    "no_unit": "Kế hoạch chưa có đơn vị bán nên chưa ghi được phiếu. Hãy báo điều phối.",
}


class SpokenConsent(ManualConsent):
    evidence: Annotated[Note, AfterValidator(_open_text)]


class NewRequest(Observation):
    kind: Literal["rfq"]
    quantity: Annotated[Amount, AfterValidator(Decimal.normalize)] | None = None  # one spelling: 5.0000 is 5
    location: Open | None = None
    required_date: Day | None = None
    channel: intake_places.Contact
    place_id: Ref | None = None
    manual_consent: SpokenConsent | None = None  # None: the customer said no, or nobody asked

    @model_validator(mode="after")
    def no_words_without_consent(self):
        if self.location is not None and self.manual_consent is None:
            raise ValueError("Khách chưa đồng ý nhận báo giá thì không ghi nơi nhận.")
        return self


def _plan(desk, rfq_id=""):
    """{"state", "plan", "taken"} of the plan in force. A viewer reads no plan by themselves: PostgreSQL answers through the signed desk."""
    if desk.store.postgres:
        return desk.procedure("intake", rfq_id=rfq_id) or missing()
    store = desk.store
    rows = store.db.scalars(select(Record).filter_by(**store.scope, visibility="restricted").where(
        Record.result["campaign_id"].as_string() == desk.cid,
        Record.operation.in_(("campaign_plan", "campaign_plan_approve", "campaign_sandbox_v1", OPERATION)))).all()
    plan = next((p for p in revisions(r for r in rows if r.operation.startswith("campaign_plan")) if p["status"] == "approved"), None)
    if not plan:
        return {"state": "no_plan"}
    fresh = rfq_advice.sqlite_plan(store, desk.cid)
    if not fresh or fresh["plan_id"] != plan["id"]:
        return {"state": "stale"}
    kept = {name: plan[name] for name in READ if plan.get(name) is not None}
    if contract := plan.get("intake_contract"):
        kept["intake_contract"] = {"action": contract["action"],
                                   "qualification": {"minimum_order_quantities": contract["qualification"].get("minimum_order_quantities", [])}}
    return {"state": "ready", "plan": kept,
            "taken": any(r.result.get("entity") == "leads" and r.result["entity_id"] == rfq_id for r in rows)}


def _refusal(found):
    if found["state"] != "ready":
        return found["state"]
    plan = found["plan"]
    if plan["buyer_action"] != "rfq" and "rfq" not in plan.get("secondary_conversions", []):
        return "no_quotes"
    return None if plan.get("selling_unit") else "no_unit"


def form(desk):
    found = _plan(desk)
    if why := _refusal(found):
        return {"open": False, "reason": why, "message": REFUSED[why]}
    now, places = desk.store.now(), intake_places.book(desk.store)["places"].values()
    return {"open": True, "plan": {"id": found["plan"]["id"], "product": found["plan"]["product"], "unit": found["plan"]["selling_unit"]},
            "places": [{"id": p["id"], "code": p["code"], "name": p["name"]} for p in sorted(places, key=lambda p: p["code"])
                       if not intake_places.refusal(p, now)]}


def record(desk, body, state, key, fingerprint):
    """Called after the role was checked and the lock of the brand taken. A second click finds the receipt of the first."""
    if old := state["replay"]:
        if old["digest"] != fingerprint:
            conflict("Request already used for another business decision")
        return old["result"]
    rfq_id = "yc-" + digest(canonical([desk.actor, desk.cid, body.request_id]))[:12]
    found = _plan(desk, rfq_id)
    if why := _refusal(found):
        conflict(REFUSED[why])
    plan = found["plan"]
    if body.plan_id != plan["id"]:
        conflict("Kế hoạch vừa đổi. Mở lại phiếu để ghi theo kế hoạch đang chạy.")
    if found["taken"]:
        conflict("Mã phiếu đã dùng. Mở lại phiếu và ghi lần nữa.")
    command = RFQ(**body.model_dump(), rfq_id=rfq_id, product_id=plan["product_id"], unit=plan["selling_unit"],
                  contact_purpose="quote_request" if body.manual_consent else "none")
    _, _, value = crm.observation(command, {"leads": {}}, plan, desk.store)
    event = {"id": new_id(), "actor": desk.actor, "campaign_id": desk.cid, "plan_id": plan["id"], "entity": "leads", "entity_id": rfq_id,
             "recorded_at": stamp(desk.store.now()), "kind": "rfq", "desk_role": desk.role, "step": "record", "sequence": state["sequence"],
             "value": value, "intake_writer": "business-intake/1", "origin": "manual"}
    desk.append(0, OPERATION, event, key, fingerprint)
    return event

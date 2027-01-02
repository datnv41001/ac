"""Sales discovery on assigned landing RFQs. No outbound effects or inferred buyer facts."""
import json

from fastapi import HTTPException
from sqlalchemy import select

from . import knowledge_models as m, rfq_alternatives, rfq_permission, rfq_solution
from .business_intake import words
from .company_objectives import check_company_reference
from .knowledge_contracts import Target
from .knowledge_store import canonical, conflict, digest, in_window
from .redaction import mask
from .knowledge_target import describe
from .workspace_records import WorkspaceRecord

QUESTIONS = {
    "quantity": "Anh/chị muốn đặt bao nhiêu theo đơn vị bán?",
    "commercial_moq": "Anh/chị có thể điều chỉnh số lượng để đáp ứng mức đặt tối thiểu không?",
    "budget": "Anh/chị muốn cân nhắc trong khoảng ngân sách nào?",
    "decision_maker": "Ai sẽ cùng xem xét và phê duyệt phương án?",
}


def bound_plan(desk, value):
    """Bind a single visible RFQ to the current approved plan and its evidence."""
    rid = value["id"]
    src = value.get("landing_source")
    intake = value.get("intake") or {}
    plan = desk.procedure("advice", rfq_id=rid) if desk.store.postgres else sqlite_plan(desk.store, desk.cid)
    if not plan:
        return None
    if (plan["plan_id"], plan["product_id"], plan["selling_unit"]) != (value["plan_id"], value["product_id"], value["unit"]):
        return None
    if not src:
        # A manual inquiry is scoped by the immutable plan id, never a fabricated web package.
        if (value.get("quote_source", "manual") == "manual" and value.get("sales_accepted") is True
                and value.get("contact_purpose") == "quote_request" and value.get("state") in {"accepted", "quoted"}
                and not any(k in value for k in ("landing_source", "landing_digest", "intake")) and plan.get("plan_digest")):
            return plan
        return None
    expected = {**desk.store.scope, "campaign_id": desk.cid, "plan_id": value["plan_id"],
                "plan_digest": plan["plan_digest"], "intake_contract_digest": plan["intake_contract_digest"]}
    if (any(v is None or src.get(k) != v for k, v in expected.items())
            or intake.get("contract_digest") != plan["intake_contract_digest"]
            or src.get("package_digest") != value["landing_digest"]):
        return None
    return plan


def advice(desk, user, value, sources, *, writing=False):
    rid = value["id"]
    result = dict(rfq_id=rid, revision=value["revision"], state="blocked", questions=[], offer=None)
    src = value.get("landing_source")
    intake = value.get("intake") or {}
    consent = intake.get("consent")
    allowed = (isinstance(consent, dict) and consent == {"granted": True, "purpose": "quote_request"}
               and consent["granted"] is True)
    if (value["state"] not in {"consulting", "assigned", "accepted", "quoted"}
            or value["assignee_id"] != user.id or value.get("contact_purpose") != "quote_request"
            or (src and (rid not in sources or not allowed
                         or (not writing and rfq_permission.stopped(desk.store, user, desk.cid, {rid: sources[rid]}))))):
        return result
    grant = desk.active_grant(user.id, "sales_recipient")
    if not grant:
        return result
    # A new command already checked consent under the client lock. Never trust the browser's copy.
    keys = [*value["missing"], "budget", "decision_maker"]
    asked = QUESTIONS | {k: words(value["unit"], value.get("details"))[k] for k in ("location", "required_date")}
    result.update(state="source_unavailable", questions=[{"key": k, "text": asked[k], "required": k in value["missing"]} for k in keys if k in asked])
    if not src:
        return result
    plan = bound_plan(desk, value)
    if not plan:
        return result

    unit = next((f["unit_label"] for f in intake["fields"] if f["maps_to"] == "quantity"
                 and f.get("unit") == value["unit"] and f.get("unit_label")), value["unit"])
    draft = rfq_solution.draft(desk.store, plan, value, unit)
    if not draft:
        return result
    if draft["candidate_quantity"]:
        text = (f"Khách cần {value['quantity']} {unit}. Chỉ xem xét mức {draft['candidate_quantity']} {unit} "
                "khi khách đồng ý thay đổi.")
    elif value["missing"]:
        text = "Xác nhận các thông tin còn thiếu trước khi chuyển lại cho điều phối xét báo giá."
    else:
        text = f"Kiểm tra điều kiện bán theo nhu cầu {value['quantity']} {unit}."
    result.update(state="ready", draft=draft, offer={"text": text + " Chưa cam kết giá, tồn kho hay ngày giao.",
                                                    "source_digest": src["package_digest"], "plan_digest": plan["plan_digest"]})
    if draft["mode"] == "adjust_quantity":
        choices = rfq_alternatives.alternatives(desk.store, plan, draft)
        if choices:
            result["alternatives"] = choices
    result["digest"] = digest(canonical(["rfq-advice/2", desk.store.scope, desk.cid, user.id, grant, result]))
    return result


def verify(desk, user, body, prior, state, event):
    step = getattr(body, "step", body.kind)
    if step == "consultation" and any(mask(s) != s for s in (body.note, body.location or "")):
        conflict("Bỏ thông tin liên hệ hoặc dữ liệu nhạy cảm khỏi ghi chú và địa điểm tư vấn.")
    if step in {"quote", "order"}:
        conflict("Dùng Cơ hội và báo giá để lập, duyệt và chốt đúng phiên bản.")
    if step != "consultation" or not prior.get("landing_source"):
        if body.advice_digest is not None:
            conflict("Gợi ý chỉ áp dụng khi tư vấn phiếu trang đích.")
        return
    if body.advice_digest is None:
        return  # Recording a clarification is still possible without making an offer.
    fresh = advice(desk, user, prior, state["sources"], writing=True)
    if fresh["state"] != "ready" or (body.advice_digest and body.advice_digest != fresh["digest"]):
        conflict("Gợi ý hoặc nguồn đã thay đổi. Kiểm tra lại trước khi tiếp tục.")
    event["advice_digest"] = fresh["digest"]


def sqlite_plan(store, cid):
    """Internal only, after Desk.inspect has checked the role and filtered assignments.
    Return no private claims, customer records, source locations or identities.
    """
    if store.postgres:
        return None  # PostgreSQL uses only the existing signed campaign_desk procedure.
    db, scope = store.db, store.scope
    command = m.KnowledgeCommand
    data = command.result
    base = select(data).filter_by(**scope, visibility="restricted").where(data["campaign_id"].as_string() == cid)
    approval = db.scalar(base.where(command.operation == "campaign_plan_approve").order_by(
        data["revision"].as_integer().desc()).limit(1))
    if not approval:
        return None
    plan = db.scalar(base.where(command.operation == "campaign_plan", data["id"].as_string() == approval["id"]))
    if (not plan or plan.get("scope") != dict(scope, campaign_id=cid) or not plan.get("manifests")
            or any(plan.get(k) != approval[k] for k in ("revision", "digest"))):
        return None

    def profile(kind, key):
        return db.scalar(select(WorkspaceRecord.id).filter_by(
            tenant_id=scope["tenant_id"], client_id=scope["client_id"], kind=kind, scope=key
        ).order_by(WorkspaceRecord.revision.desc()).limit(1))

    company, brand = profile("company", "company"), profile("brand", scope["brand_id"])
    rev, dep, event = m.KnowledgeRevision, m.KnowledgeDependency, m.KnowledgeEvent
    latest = select(event.state).filter_by(**scope).where(event.revision_id == rev.id).order_by(
        event.sequence.desc()).limit(1).correlate(rev).scalar_subquery()
    dependencies = select(rev.id, rev.digest, rev.data["valid_from"].as_string(), rev.data["valid_until"].as_string()).filter_by(
        **scope).join(dep, dep.revision_id == rev.id).where(latest == "approved")
    claims = set()
    try:
        for ref in plan["manifests"].values():
            snap = db.scalar(select(m.KnowledgeSnapshot).filter_by(
                **scope, campaign_id=cid, brief_id=ref["brief_id"], id=ref["id"], digest=ref["digest"]))
            if not snap or digest(snap.canonical) != snap.digest:
                return None
            doc = json.loads(snap.canonical)
            pins = doc["pins"]
            if (doc["scope"] != scope or doc["options"]["workflow"] != ref["workflow"]
                    or pins["company"][0] != company or pins["brand"][0] != brand or not pins["dependencies"]):
                return None
            target = Target(campaign_id=cid, brief_id=snap.brief_id)
            if not doc["target"]["submitted"] or describe(store, target, lock=False) != doc["target"]:
                return None
            objective, expected = pins["company_objective"]
            if check_company_reference(store, objective, require_approved=True).digest != expected:
                return None
            active = db.execute(dependencies.filter_by(**scope, snapshot_id=snap.id)).all()
            now = store.now()
            actual = {rid: signature for rid, signature, start, end in active
                      if in_window({"valid_from": start, "valid_until": end}, now)}
            claims.update(db.scalars(select(rev.id).filter_by(**scope, kind="claim", visibility="public").where(rev.id.in_(actual))))
            if actual != pins["dependencies"]:
                return None
    except HTTPException as exc:
        if exc.status_code not in (404, 409, 422):
            raise
        return None
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return None  # Unsupported or incomplete historic input.
    return dict(claims=sorted(claims), plan_id=plan["id"], plan_digest=plan["digest"],
                intake_contract_digest=(plan.get("intake_contract") or {}).get("digest"),
                product_id=plan["product_id"], selling_unit=plan["selling_unit"])

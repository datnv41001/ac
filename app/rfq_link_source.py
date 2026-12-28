"""Check original landing provenance and quote grants through every revision."""
from collections import defaultdict

from sqlalchemy import JSON, cast, func, type_coerce
from sqlalchemy.dialects.postgresql import JSONB

from . import campaign_operations as operations
from .campaign_planner import history
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import canonical, digest, missing


def sources(store, campaign_id):
    """Eligible synthetic landing receipts, never customer identities. Use the campaign's scoped approver Store."""
    if not store.approver:
        missing()
    rows = operations.entries(store, campaign_id)
    state = operations.state_of(rows)
    if not state["leads"]:
        return {}
    trails, visits = defaultdict(list), {}
    for row in sorted(rows, key=lambda r: r.result["sequence"]):
        event = row.result
        if event["entity"] == "leads":
            trails[event["entity_id"]].append(row)
        elif event["entity"] == "sessions":
            visits[event["entity_id"]] = row

    # A later campaign plan must not rewrite the terms of an earlier submission.
    plans = {p["id"]: p for p in history(store, campaign_id) if p["approval"] and p["buyer_action"] == "rfq"}
    package_ids = {trail[0].result["value"].get("landing_package") for trail in trails.values()} - {None}
    packages = {}
    if package_ids:
        # Same projection as production_studios.packages. Never pull the base64 exports into memory.
        col = Record.result
        slim = cast(col, JSONB).op("-")("payloads") if store.postgres else type_coerce(func.json_remove(col, "$.payloads"), JSON)
        query = store.query(Record).filter_by(**store.scope, operation="studio_landing_v2").where(
            Record.id.in_(package_ids)).with_only_columns(Record.id, slim)
        for pid, package in store.db.execute(query):
            manifest = {k: v for k, v in package.items() if k not in ("digest", "measurement")}
            if package.get("kind") == "landing" and digest(canonical(manifest)) == package.get("digest"):
                packages[pid] = package

    def reason(rfq_id, trail, current):
        original = trail[0].result
        initial = original["value"]
        if current.get("state") in ("cancelled", "rejected"):
            return "inactive_request"
        src = initial.get("landing_source") or {}
        pid, sid = src.get("package_id"), initial.get("session_id")
        plan = plans.get(original.get("plan_id"))
        package, visit = packages.get(pid), visits.get(sid)
        if (not plan or not package or not visit or original["kind"] != "rfq"
                or visit.result["kind"] != "session" or visit.result["sequence"] >= original["sequence"]
                or visit.actor != trail[0].actor or rfq_id != digest(canonical(["landing-form", pid, sid]))):
            return "unverified_source"
        contract = plan.get("intake_contract") or {}
        expected = {
            **store.scope, "campaign_id": campaign_id, "plan_id": plan["id"], "plan_digest": plan["digest"],
            "package_id": pid, "package_digest": package["digest"], "package_version": package["version"],
            "document_id": package["did"], "studio_revision": package["studio_revision"],
            "file_digest": package["files"]["landing.html"]["sha256"], "intake_contract_digest": contract.get("digest"),
        }
        if (not all(v is not None and src.get(k) == v for k, v in expected.items())
                or contract.get("version") != "business-intake/1" or contract.get("action") != "rfq"
                or contract.get("plan_id") != plan["id"] or contract.get("revision") != plan["revision"]
                or package.get("plan_id") != plan["id"] or package.get("plan_digest") != plan["digest"]
                or package["master"].get("scope") != "synthetic_local"
                or package["master"].get("intake_contract") != contract):
            return "unverified_source"
        for revision, row in enumerate([visit, *trail]):
            event, value = row.result, row.result["value"]
            if (row.operation != operations.OP or row.visibility != "restricted"
                    or any(getattr(row, k) != v for k, v in store.scope.items())
                    or event.get("id") != row.id or event.get("actor") != row.actor
                    or event.get("origin") != "landing" or event.get("intake_writer") != "business-intake/1"
                    or event.get("campaign_id") != campaign_id or event.get("plan_id") != plan["id"]
                    or value.get("plan_id") != plan["id"] or value.get("landing_source") != src
                    or value.get("landing_package") != pid or value.get("landing_digest") != package["digest"]):
                return "unverified_source"
            if revision == 0:
                if value.get("id") != sid or state["sessions"].get(sid) != value:
                    return "unverified_source"
                continue
            intake = value.get("intake") or {}
            consent = intake.get("consent") or {}
            if (value.get("contact_purpose") != "quote_request" or contract["consent"].get("purpose") != "quote_request"
                    or contract["consent"].get("required") is not True
                    or consent.get("purpose") != "quote_request" or consent.get("granted") is not True):
                return "no_quote_permission"
            if value.get("state") in ("cancelled", "rejected"):
                return "inactive_request"
            if (value.get("id") != rfq_id or value.get("revision") != revision or value.get("session_id") != sid
                    or value.get("product_id") != plan["product_id"] or value.get("unit") != plan["selling_unit"]
                    or intake != initial.get("intake") or intake.get("contract_digest") != contract["digest"]
                    or intake.get("revision") != contract["revision"] or intake.get("fields") != contract["fields"]):
                return "unverified_source"
        return None

    result = {}
    for rfq_id, current in state["leads"].items():
        trail = trails[rfq_id]
        result[rfq_id] = dict(source_id=trail[0].id, rfq_revision=current["revision"], reason=reason(rfq_id, trail, current))
    return result

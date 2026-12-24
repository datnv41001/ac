"""Classification of the identifier fields of the knowledge group of matrix row 3, by the way each handler looks them up.
The table was read from the handlers on 2026-12-12 (commit 7cebea5); it must list exactly the fields the third inventory records
for the six routes, and the counts are computed here, not typed.
Usage: r43_classify.py <third inventory json> <out json>"""
import json
import sys
from pathlib import Path

v3 = {(r["method"].upper() + " " + r["path"]): sorted(r["fields"]) for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if r["fields"]}


def key(tail):
    found = [k for k in v3 if k.endswith(tail)]
    assert len(found) == 1, (tail, found)
    return found[0]


REVISIONS, EVENTS, PREVIEWS, DRAFTS, CATALOG, OBJECTIVES = (key(tail) for tail in ("/knowledge/revisions", "/knowledge/revisions/{revision_id}/events", "/knowledge/previews", "/knowledge/claim-desk/drafts", "/catalog/items", "/company-objectives"))
NAME, COPY, RECORD = "a name inside the scope", "a copy of a stored entry", "selects a record"
WALKER = "References typed inside the free `data` dict go through scoped_references and Store.get (scoped)."
rows = [
    (REVISIONS, "subject", NAME, "reason", "app/knowledge_authority.py new_revision: the previous revision is looked up with store.query(), filtered by tenant, client and brand, so a subject names a stream inside the scope. " + WALKER + " tests/test_knowledge_commercial.py::test_cross_scope_binding_and_snapshot_history already refuses a binding of another client, brand or tenant with 404"),
    (EVENTS, "preferred_revision", RECORD, "tested", "app/knowledge_authority.py change_state: store.get(m.KnowledgeRevision, ...), filtered by tenant, client and brand"),
    (EVENTS, "qualification_revision", RECORD, "open", "app/knowledge_authority.py change_state: the same store.get as preferred_revision, reached only when an approver who is not the author approves a sensitive claim; no separate refusal test yet"),
    (PREVIEWS, "claims", RECORD, "tested", "app/business_knowledge.py resolved: s.get(m.KnowledgeRevision, rid) for each listed claim"),
    (PREVIEWS, "target.campaign_id", RECORD, "tested", "app/knowledge_target.py describe: select(WorkforceBrief).filter_by(tenant_id, client_id, brand_id, campaign_id, id), then select(Campaign).filter_by(tenant_id, brand_id, id)"),
    (PREVIEWS, "target.brief_id", RECORD, "tested", "app/knowledge_target.py describe: the same scoped select of the workforce brief, which must also belong to the named campaign"),
    (DRAFTS, "subject", NAME, "reason", "app/claim_desk.py save_draft: optional; names the claim stream inside the scope (new_revision looks the previous revision up with the scoped query)"),
    (DRAFTS, "source_revision", RECORD, "tested", "app/claim_desk.py save_draft: s.get(m.KnowledgeRevision, body.source_revision)"),
    *[(DRAFTS, "assertion." + name, COPY, "reason", "app/claim_desk.py save_draft: must equal the assertion of the chosen entry of the source in this scope (409 otherwise); when the binding and the claim are written, the references inside it are resolved by scoped_references through the scoped Store.get") for name in ("availability", "offer", "placement.market", "placement.product", "placement.variant", "policy")],
    (CATALOG, "subject", NAME, "reason", "app/marketing_catalog.py save: a stream name inside the scope, or the master code for master kinds. " + WALKER + " tests/test_company_objectives.py::test_shared_company_brand_campaign_and_cross_scope already refuses company_parent and parent of another scope with 404"),
    (OBJECTIVES, "subject", RECORD, "tested", "app/company_objectives.py revise: the root revision is looked up by rows(s.tenant, s.client).filter_by(subject, sequence=0); the subject of another client or tenant gets 404"),
]
entries = [dict(route=route, field=field, kind=kind, status=status, lookup=lookup) for route, field, kind, status, lookup in rows]
group = (REVISIONS, EVENTS, PREVIEWS, DRAFTS, CATALOG, OBJECTIVES)
for route in group:
    listed = sorted(e["field"] for e in entries if e["route"] == route)
    assert listed == v3[route], (route, listed, v3[route])
assert len({(e["route"], e["field"]) for e in entries}) == len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
tested_routes = sorted({e["route"] for e in by_status["tested"]})
reason_routes = sorted(route for route in group if route not in tested_routes)
out = {
    "read_at_commit": "7cebea5", "group": "knowledge", "fields": entries,
    "counts": {"routes": len(group), "fields": len(entries), "tested": len(by_status["tested"]), "reason": len(by_status["reason"]), "open": len(by_status["open"]),
               "routes_tested": len(tested_routes), "routes_reasoned": len(reason_routes)},
    "tests": "tests/test_knowledge_identifier_scope.py",
}
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(out["counts"]), "| routes reasoned:", [r.rsplit("/", 1)[-1] for r in reason_routes])

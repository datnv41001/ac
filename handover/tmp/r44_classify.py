"""Classification of the identifier fields of the workspace group of matrix row 3, by the way each handler looks them up.
The table was read from the handlers on 2026-12-12 (commit b911835); it must list exactly the fields the third inventory records
for the three routes, and the counts are computed here, not typed.
Usage: r44_classify.py <third inventory json> <out json>"""
import json, sys
from pathlib import Path

v3 = {(r["method"].upper() + " " + r["path"]): sorted(r["fields"]) for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if r["fields"]}


def key(tail):
    found = [k for k in v3 if k.endswith(tail)]
    assert len(found) == 1, (tail, found)
    return found[0]


BRIEFS, APPROVE, GRANTS = (key(tail) for tail in ("/business-workspace/briefs", "/business-workspace/marketing/clarifications/approve", "/business-desk/grants"))
NAME, RECORD = "the caller's own command key", "selects a record"
TEST = "tests/test_workspace_identifier_scope.py"
rows = [
    (BRIEFS, "selections", RECORD, "tested", "app/brief_knowledge.py pin: selectable(store) is Store.query(KnowledgeRevision), filtered by tenant, client and brand (and by visibility public or internal for non-approvers), with the id and the kinds of the slot; a revision of another scope or a hidden one gets 422 «Choose a visible item from this brand for the correct field». Tests: " + TEST + " (another tenant, sent twice with one key, no brief and no command record) and tests/test_brief_knowledge.py (another client of the same tenant, a restricted revision, a revision in the wrong slot)"),
    (APPROVE, "proposal", RECORD, "tested", "app/c3_clarification.py approve: s.get(m.KnowledgeCommand, body.proposal), a Store.get scoped by tenant, client and brand (404); the claim, the offer and the four staged rows the receipt names are read with scoped gets as well. Test: " + TEST + " (a staged proposal of another tenant, sent twice with one key, the staged rows stay drafts)"),
    (APPROVE, "qualification_revision", RECORD, "tested", "app/knowledge_authority.py change_state: store.get(m.KnowledgeRevision, command.qualification_revision), reached when an approver who is not the author approves a claim of a sensitive category; here the replacement claim of the unit correction. Test: " + TEST + " (a mandate of another tenant gets 404 on this route and on the knowledge event route; the mandate of the own scope passes the lookup). Closes the field left open at knowledge/revisions/<revision_id>/events after run 43"),
    (GRANTS, "key", NAME, "reason", "app/knowledge_store.py Store.command looks the key up among the knowledge commands of this scope AND this actor (filter_by(actor=self.actor, key=payload.key)), so a key cannot select the record of another actor or scope; a replay returns the actor's own stored result or is refused with 409"),
    (GRANTS, "subject", RECORD, "tested", "app/campaign_role_desk.py set_grant: db.get(Membership, {tenant_id, user_id}); to be enabled the subject must be a member of this tenant with an internal role (viewer, editor, admin, owner), 404 otherwise; on PostgreSQL the membership epoch comes from amc_acl.campaign_desk. Tests: " + TEST + " (a user of another tenant and a client viewer of this tenant, each sent twice with one key, the grant list unchanged) and tests/test_campaign_role_desk.py (a user of another customer gets 404). Disabling a grant for a former member stays accepted by design and grants nothing"),
]
entries = [dict(route=route, field=field, kind=kind, status=status, lookup=lookup) for route, field, kind, status, lookup in rows]
group = (BRIEFS, APPROVE, GRANTS)
for route in group:
    listed = sorted(e["field"] for e in entries if e["route"] == route)
    assert listed == v3[route], (route, listed, v3[route])
assert len({(e["route"], e["field"]) for e in entries}) == len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
tested_routes = sorted({e["route"] for e in by_status["tested"]})
reason_routes = sorted(route for route in group if route not in tested_routes)
KEY_REASON = "not in the inventory: the Key type is 1 to 96 characters, not a 36-character Ref; the lookup is the same as for the grants key (the command record is looked up by tenant, client, brand or company scope, actor and key in app/business_workspace.py Workspace.command_record, and by scope and actor in app/knowledge_store.py Store.command)"
out = {
    "read_at_commit": "b911835", "group": "workspace", "fields": entries,
    "counts": {"routes": len(group), "fields": len(entries), "tested": len(by_status["tested"]), "reason": len(by_status["reason"]), "open": len(by_status["open"]),
               "routes_tested": len(tested_routes), "routes_reasoned": len(reason_routes)},
    "not_inventoried": [dict(route=BRIEFS, field="key", kind=NAME, status="reason", lookup=KEY_REASON), dict(route=APPROVE, field="key", kind=NAME, status="reason", lookup=KEY_REASON)],
    "tests": TEST,
    "closes_open_field": "knowledge/revisions/{revision_id}/events qualification_revision",
}
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(out["counts"]), "| routes reasoned:", [r.rsplit("/", 1)[-1] for r in reason_routes])

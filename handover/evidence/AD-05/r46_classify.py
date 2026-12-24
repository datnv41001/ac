"""Classification of the 29 identifier fields of matrix row 3 that no test had compared after run 45 (review8-5-facts.json, key row3.extra):
the 26 fields of the 8 swept routes and the 3 fields of sandbox/commands. Status by the way each handler looks the field up and by the
tests that send a real record of another scope in it; read from the handlers on 2026-12-12 at commit fe97488. Counts are computed here.
Usage: r46_classify.py <review8-5-facts.json> <out json>"""
import json, sys
from pathlib import Path

facts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["row3"]["extra"]
NEW, EXISTING = "tests/test_marketing_selection_scope.py", "tests/test_clarification_proposal_scope.py"
SELECT_ROW = "app/c3_projection.py materialize → select_row: s.get(KnowledgeRevision, id), a Store.get scoped by tenant, client and brand (404 «Knowledge resource not found»)"
CLAIMS = "app/c3_projection.py materialize → resolved(s, claims, at) of app/business_knowledge.py, read in the scope of the knowledge store (404)"
TARGET = ("app/knowledge_target.py describe: the brief is looked up by tenant, client, brand, campaign and id (404), the campaign by tenant and brand (404), and the recipient "
          "of the brief must hold a role of this tenant (409; the readiness route answers needs_input); then in materialize the objective and the KPI must belong to the campaign of the target (409)")
PROPOSE_CLAIM = "app/c3_clarification.py: the corrected claim must be one of the claims of the selection (404). Test: " + EXISTING + " (a real claim of another workspace)"
PROPOSE_GUIDELINES = ("not read for a Marketing release: build refuses any `guidelines` of a non-task workflow with 409 before looking it up, and the proposal fixture "
                      "has no issue for a task release; for a task release the field goes through the same select_row line that " + NEW + " exercises on the other two routes")
OPEN = {
    "engine/plans": "intake_fields is a Selections object handed to business_intake.issue (app/campaign_planner_pack.py line 111); read from a grep only in run 46, not tested",
    "sandbox/commands": "not read in run 46; the route was swept for plan and action only; not tested",
    "knowledge/authorize": "not read in run 46; the target of the preview route is tested by tests/test_knowledge_identifier_scope.py, not the target of this route; not tested",
    "content-evidence/research-instructions": "qualification_revision goes through approved_mandate(store, revision, actor, claim type) in app/c3_evidence_review.py (lines 125, 137, 287, 301); read from a grep only, not tested",
    "content-evidence/resolutions": "same lookup as research-instructions: approved_mandate in app/c3_evidence_review.py; read from a grep only, not tested",
    "studio/content-handoff": "qualification_revision goes through approved_mandate in app/c3_strategy_handoff.py (lines 356, 394); read from a grep only, not tested",
}


def tail(route):
    """The last two segments of a route of the inventory, e.g. marketing/manifests."""
    return "/".join(route.split("…/")[-1].split("/")[-2:])


LOOKUP = {"market": (SELECT_ROW, NEW), "kpi": (SELECT_ROW, NEW), "guidelines": (SELECT_ROW, NEW), "claims": (CLAIMS, NEW),
          "target.brief_id": (TARGET, NEW), "target.campaign_id": (TARGET, NEW)}
entries = []
for route, fields in facts.items():
    for field in fields:
        where, status = tail(route), "open"
        if where in ("marketing/manifests", "marketing/readiness"):
            lookup, status = LOOKUP[field][0] + ". Test: " + NEW, "tested"
        elif where == "clarifications/propose":
            if field == "claim":
                lookup, status = PROPOSE_CLAIM, "tested"
            elif field == "guidelines":
                lookup, status = PROPOSE_GUIDELINES, "reason"
            else:
                lookup, status = LOOKUP[field][0] + ". Test: " + NEW, "tested"
        else:
            lookup = OPEN[where]
        entries.append(dict(route=route, field=field, kind="selects a record" if status != "reason" else "read only for a task release", status=status, lookup=lookup))
assert len({(e["route"], e["field"]) for e in entries}) == len(entries) == 29, len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
tested_new = [e for e in by_status["tested"] if NEW in e["lookup"]]
out = {
    "read_at_commit": "fe97488", "source": "review8-5-facts.json, key row3.extra", "group": "field-level sweep of the routes swept earlier",
    "fields": entries,
    "counts": {"fields": len(entries), "tested": len(by_status["tested"]), "tested_new": len(tested_new), "tested_existing": len(by_status["tested"]) - len(tested_new),
               "reason": len(by_status["reason"]), "open": len(by_status["open"]), "open_in_swept_routes": len([e for e in by_status["open"] if "sandbox/commands" not in e["route"]]),
               "open_in_partial_route": len([e for e in by_status["open"] if "sandbox/commands" in e["route"]]),
               "open_routes": len({e["route"] for e in by_status["open"] if "sandbox/commands" not in e["route"]})},
    "tests": [NEW, EXISTING],
}
C = out["counts"]
assert (C["fields"], C["tested"], C["tested_new"], C["tested_existing"], C["reason"], C["open"], C["open_in_swept_routes"], C["open_in_partial_route"], C["open_routes"]) == (29, 18, 17, 1, 1, 10, 7, 3, 5), C
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(C))

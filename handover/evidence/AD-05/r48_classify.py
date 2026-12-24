"""Classification of the 29 identifier fields of matrix row 3 after run 48: the three `qualification_revision` fields that no test had
compared after run 47 now have one (tests/test_reviewer_qualification_scope.py); the four others stay open. Status by the way each handler
looks the field up; read from the handlers on 2026-12-12 at commit 57c3cd1. The expectation follows from the counts of the previous
classification, never typed. Usage: r48_classify.py <previous classification json> <out json>"""
import json, sys
from pathlib import Path

previous = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert previous["read_at_commit"] == "f88b191" and previous["counts"]["open"] == 7, (previous["read_at_commit"], previous["counts"])
RUN_46, RUN_47 = "tests/test_marketing_selection_scope.py", "tests/test_knowledge_authorize_identifier_scope.py"
NEW = "tests/test_reviewer_qualification_scope.py"
MANDATE = ("app/c3_evidence_review.py approved_mandate(store, id_, actor, category): store.get(KnowledgeRevision, id_), a Store.get scoped by tenant, client and brand "
           "(404 «Knowledge resource not found»); then the kind, the approver, the category and an active approver are checked (409 «The reviewer needs an active qualification for "
           "this claim category»); when the decision is recorded the knowledge store checks the authority again (409 «Revision lacks current approved authority»). On PostgreSQL an "
           "unfiltered query still returns nothing for a qualification of another tenant (in-memory probe of run 48 with a trace at the lookup)")
STILL_OPEN = {
    "engine/plans": "intake_fields is a Selections object handed to business_intake.issue (app/campaign_planner_pack.py line 111); read from a grep in runs 46 to 48, not tested",
    "sandbox/commands": "not read in runs 46 to 48; the route was swept for plan and action only; not tested",
}


def tail(route):
    """The last two segments of a route of the inventory, e.g. content-evidence/resolutions."""
    return "/".join(route.split("…/")[-1].split("/")[-2:])


entries = []
for entry in previous["fields"]:
    entry = dict(entry)
    if entry["status"] == "open" and entry["field"] == "qualification_revision":
        assert tail(entry["route"]) in ("content-evidence/research-instructions", "content-evidence/resolutions", "studio/content-handoff"), entry
        entry.update(status="tested", lookup=MANDATE + ". Test: " + NEW)
    elif entry["status"] == "open":
        entry["lookup"] = STILL_OPEN[tail(entry["route"])]
    entries.append(entry)
assert len({(e["route"], e["field"]) for e in entries}) == len(entries) == 29, len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
runs = {46: RUN_46, 47: RUN_47, 48: NEW}
per_run = {run: [e for e in by_status["tested"] if name in e["lookup"]] for run, name in runs.items()}
assert not [e for e in per_run[46] if e in per_run[47] or e in per_run[48]] and not [e for e in per_run[47] if e in per_run[48]], "a field counted for two runs"
P = previous["counts"]
out = {
    "read_at_commit": "57c3cd1", "source": "review8-5-facts.json, key row3.extra; statuses updated from the classification of run 47", "group": "field-level sweep of the routes swept earlier",
    "fields": entries,
    "counts": {"fields": len(entries), "tested": len(by_status["tested"]), "tested_run_46": len(per_run[46]), "tested_run_47": len(per_run[47]), "tested_run_48": len(per_run[48]),
               "tested_existing": len(by_status["tested"]) - sum(len(v) for v in per_run.values()), "reason": len(by_status["reason"]), "open": len(by_status["open"]),
               "open_in_swept_routes": len([e for e in by_status["open"] if "sandbox/commands" not in e["route"]]),
               "open_in_partial_route": len([e for e in by_status["open"] if "sandbox/commands" in e["route"]]),
               "open_routes": len({e["route"] for e in by_status["open"] if "sandbox/commands" not in e["route"]})},
    "tests": previous["tests"] + [NEW],
}
C = out["counts"]
# The expectation follows from the previous counts: the three fields of this run move from open to tested, nothing else moves.
assert (len(per_run[48]), C["tested_run_46"], C["tested_run_47"], C["tested_existing"], C["reason"]) == (3, P["tested_run_46"], P["tested_run_47"], P["tested_existing"], P["reason"]), C
assert (C["fields"], C["tested"], C["open"], C["open_in_swept_routes"], C["open_in_partial_route"]) == (
    P["fields"], P["tested"] + len(per_run[48]), P["open"] - len(per_run[48]), P["open_in_swept_routes"] - len(per_run[48]), P["open_in_partial_route"]), C
assert C["open_routes"] == len({e["route"] for e in by_status["open"] if "sandbox/commands" not in e["route"]}) == 1, C
assert C["tested"] == C["tested_run_46"] + C["tested_run_47"] + C["tested_run_48"] + C["tested_existing"] and C["fields"] == C["tested"] + C["reason"] + C["open"], C
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(C))

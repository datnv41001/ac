"""Classification of the 29 identifier fields of matrix row 3 after run 47: the three fields of the knowledge authorize route that no test
had compared after run 46 now have one (tests/test_knowledge_authorize_identifier_scope.py); the seven others stay open. Status by the way
each handler looks the field up; read from the handlers on 2026-12-12 at commit f88b191. Counts are computed here, never typed twice.
Usage: r47_classify.py <previous classification json> <out json>"""
import json, sys
from pathlib import Path

previous = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert previous["read_at_commit"] == "fe97488" and previous["counts"]["open"] == 10, (previous["read_at_commit"], previous["counts"])
RUN_46 = "tests/test_marketing_selection_scope.py"
NEW = "tests/test_knowledge_authorize_identifier_scope.py"
RECEIPT = ("app/business_knowledge.py authorize: receipt = s.get(m.KnowledgeCommand, body.previous_receipt), a Store.get scoped by tenant, client and brand "
           "(404 «Knowledge resource not found», the answer a receipt that exists nowhere gets as well); the checks that follow refuse with 409. "
           "On PostgreSQL the table knowledge_commands also has row-level security enabled and forced (policies knowledge_read, signed_append; "
           "catalog pg_class and pg_policies read in run 47), so a lookup without the scope filter still does not see the receipt of another tenant there")
TARGET = ("app/business_knowledge.py authorize: the pair (campaign, brief) of the snapshot is compared with the pair named in the body before any lookup "
          "(409 «Snapshot target differs; a brand foundation receipt cannot authorize campaign work»); without that comparison describe of "
          "app/knowledge_target.py looks the campaign and the brief up in this scope (404)")
STILL_OPEN = {
    "engine/plans": "intake_fields is a Selections object handed to business_intake.issue (app/campaign_planner_pack.py line 111); read from a grep in runs 46 and 47, not tested",
    "sandbox/commands": "not read in runs 46 and 47; the route was swept for plan and action only; not tested",
    "content-evidence/research-instructions": ("qualification_revision goes through approved_mandate(store, id_, actor, category) in app/c3_evidence_review.py (lines 125, 137, 287, 301): "
                                               "store.get(KnowledgeRevision, id_), a get scoped by tenant, client and brand (404); the mandate checks that follow refuse with 409. Not tested"),
    "content-evidence/resolutions": "same lookup as research-instructions: approved_mandate in app/c3_evidence_review.py (a scoped get, 404); not tested",
    "studio/content-handoff": "qualification_revision goes through approved_mandate in app/c3_strategy_handoff.py (lines 356, 394), the same scoped get (404); not tested",
}


def tail(route):
    """The last two segments of a route of the inventory, e.g. knowledge/authorize."""
    return "/".join(route.split("…/")[-1].split("/")[-2:])


entries = []
for entry in previous["fields"]:
    entry = dict(entry)
    where = tail(entry["route"])
    if where == "knowledge/authorize":
        assert entry["status"] == "open" and entry["field"] in ("previous_receipt", "target.brief_id", "target.campaign_id"), entry
        entry.update(status="tested", lookup=(RECEIPT if entry["field"] == "previous_receipt" else TARGET) + ". Test: " + NEW)
    elif entry["status"] == "open":
        entry["lookup"] = STILL_OPEN[where]
    entries.append(entry)
assert len({(e["route"], e["field"]) for e in entries}) == len(entries) == 29, len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
this_run = [e for e in by_status["tested"] if NEW in e["lookup"]]
last_run = [e for e in by_status["tested"] if RUN_46 in e["lookup"]]
out = {
    "read_at_commit": "f88b191", "source": "review8-5-facts.json, key row3.extra; statuses updated from the classification of run 46", "group": "field-level sweep of the routes swept earlier",
    "fields": entries,
    "counts": {"fields": len(entries), "tested": len(by_status["tested"]), "tested_run_46": len(last_run), "tested_run_47": len(this_run),
               "tested_existing": len(by_status["tested"]) - len(this_run) - len(last_run), "reason": len(by_status["reason"]), "open": len(by_status["open"]),
               "open_in_swept_routes": len([e for e in by_status["open"] if "sandbox/commands" not in e["route"]]),
               "open_in_partial_route": len([e for e in by_status["open"] if "sandbox/commands" in e["route"]]),
               "open_routes": len({e["route"] for e in by_status["open"] if "sandbox/commands" not in e["route"]})},
    "tests": previous["tests"] + [NEW],
}
C = out["counts"]
# The expectation follows from the counts of the previous classification: the fields of this run move from open to tested, nothing else moves.
P = previous["counts"]
assert len(this_run) == 3 and all("sandbox/commands" not in e["route"] for e in this_run), this_run
assert (C["fields"], C["tested"], C["tested_run_46"], C["tested_run_47"], C["tested_existing"]) == (
    P["fields"], P["tested"] + len(this_run), P["tested_new"], len(this_run), P["tested_existing"]), C
assert (C["reason"], C["open"], C["open_in_swept_routes"], C["open_in_partial_route"], C["open_routes"]) == (
    P["reason"], P["open"] - len(this_run), P["open_in_swept_routes"] - len(this_run), P["open_in_partial_route"],
    len({e["route"] for e in by_status["open"] if "sandbox/commands" not in e["route"]} | {"knowledge/authorize"}) - 1), C
assert C["tested"] == C["tested_run_46"] + C["tested_run_47"] + C["tested_existing"] and C["fields"] == C["tested"] + C["reason"] + C["open"], C
assert (C["open"], C["open_in_swept_routes"], C["open_in_partial_route"], C["open_routes"]) == (7, 4, 3, 4), C  # printed by this script, read back before the spec uses it
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(C))

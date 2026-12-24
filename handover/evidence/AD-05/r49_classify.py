"""Classification of the 29 identifier fields of matrix row 3 after run 49: the four fields that no test had compared after run 48 are
classified. `intake_fields.id` of engine/plans and `details.schema_id` of sandbox/commands are names from a fixed vocabulary and have a
test (tests/test_vocabulary_identifier_scope.py); `actor_key` and `lines.allocation_id` of sandbox/commands are not looked up and carry a
reason. Read from the handlers on 2026-12-12 at commit c6b89d3. The expectation follows from the previous counts, never typed.
Usage: r49_classify.py <previous classification json> <out json>"""
import json, sys
from pathlib import Path

previous = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert previous["read_at_commit"] == "57c3cd1" and previous["counts"]["open"] == 4, (previous["read_at_commit"], previous["counts"])
NEW = "tests/test_vocabulary_identifier_scope.py"
VOCABULARY = {
    "engine/plans": ("app/business_intake.py IntakeField.id is a Literal of seven form-field names (box_count, quantity, destination, need_date, site, receiving_shift, preferred_time); "
                     "business_intake.issue uses them as keys of the static tables FIELDS and LABELS, never as records. The other tenant's real plan id named there is refused at "
                     "validation (422) and leaves no plan; the same request id with valid names builds this tenant's own contract"),
    "sandbox/commands": ("app/campaign_operations_contracts.py: CommercialDetails is a union discriminated by schema_id, a Literal of three fixed schemas (materials_v1, service_v1, seats_v1); "
                         "app/campaign_operations_crm.py uses it as a key of the static table DETAIL_UNITS. The other tenant's real plan id named there is refused at validation (422) "
                         "and leaves nothing under the request id"),
}
LABELS = {
    "actor_key": ("app/campaign_operations_contracts.py SessionEvent.actor_key: a synthetic anonymous visitor key supplied by the caller; app/campaign_operations_crm.py copies it into the "
                  "session event of this campaign (\"visitor\"), nothing looks a record up by it. Not a selector of a record of another scope, so no test; not exercised by a test"),
    "lines.allocation_id": ("app/campaign_operations_contracts.py MeterLine.allocation_id: the id of a slice of a real invoice or timesheet supplied by the cost meter; "
                            "app/campaign_operations_cost.py verify() requires four distinct ids and refuses one already used by another commissioned unit among this campaign's events. "
                            "A label compared inside one campaign, not a selector of a record of another scope, so no test; not exercised by a test"),
}


def tail(route):
    return "/".join(route.split("…/")[-1].split("/")[-2:])


entries = []
for entry in previous["fields"]:
    entry = dict(entry)
    if entry["status"] != "open":
        entries.append(entry)
        continue
    where, field = tail(entry["route"]), entry["field"]
    assert (where, field) in {("engine/plans", "intake_fields.id"), ("sandbox/commands", "actor_key"), ("sandbox/commands", "details.schema_id"), ("sandbox/commands", "lines.allocation_id")}, entry
    if field in ("actor_key", "lines.allocation_id"):
        entry.update(status="reason", kind="a label inside one campaign, not a record selector", lookup=LABELS[field])
    else:
        entry.update(status="tested", lookup=VOCABULARY[where] + ". Test: " + NEW)
    entries.append(entry)
assert len({(e["route"], e["field"]) for e in entries}) == len(entries) == 29, len(entries)
by_status = {status: [e for e in entries if e["status"] == status] for status in ("tested", "reason", "open")}
per_run = {run: [e for e in by_status["tested"] if name in e["lookup"]] for run, name in ((46, "tests/test_marketing_selection_scope.py"), (47, "tests/test_knowledge_authorize_identifier_scope.py"),
                                                                                           (48, "tests/test_reviewer_qualification_scope.py"), (49, NEW))}
assert not [e for e in per_run[46] if any(e in per_run[r] for r in (47, 48, 49))] and not [e for e in per_run[47] if any(e in per_run[r] for r in (48, 49))] and not [e for e in per_run[48] if e in per_run[49]]
P = previous["counts"]
out = {
    "read_at_commit": "c6b89d3", "source": "review8-5-facts.json, key row3.extra; statuses updated from the classification of run 48", "group": "field-level sweep of the routes swept earlier",
    "fields": entries,
    "counts": {"fields": len(entries), "tested": len(by_status["tested"]), "tested_run_46": len(per_run[46]), "tested_run_47": len(per_run[47]), "tested_run_48": len(per_run[48]), "tested_run_49": len(per_run[49]),
               "tested_existing": len(by_status["tested"]) - sum(len(v) for v in per_run.values()), "reason": len(by_status["reason"]), "open": len(by_status["open"]),
               "open_in_swept_routes": len([e for e in by_status["open"] if "sandbox/commands" not in e["route"]]),
               "open_in_partial_route": len([e for e in by_status["open"] if "sandbox/commands" in e["route"]]),
               "open_routes": len({e["route"] for e in by_status["open"] if "sandbox/commands" not in e["route"]})},
    "tests": previous["tests"] + [NEW],
}
C = out["counts"]
# The expectation follows from the previous counts: two fields move from open to tested, two from open to reason, nothing else moves.
assert (len(per_run[49]), C["tested_run_46"], C["tested_run_47"], C["tested_run_48"], C["tested_existing"]) == (2, P["tested_run_46"], P["tested_run_47"], P["tested_run_48"], P["tested_existing"]), C
assert (C["fields"], C["tested"], C["reason"], C["open"]) == (P["fields"], P["tested"] + len(per_run[49]), P["reason"] + (P["open"] - len(per_run[49])), P["open"] - len(per_run[49]) - (P["open"] - len(per_run[49]))), C
assert C["fields"] == C["tested"] + C["reason"] + C["open"], C
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print(json.dumps(C))

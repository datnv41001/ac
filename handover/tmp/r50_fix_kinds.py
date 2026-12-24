"""Review 6, a correction of evidence: the `kind` of four entries of the closed 29-field classification still carries the assumption of the
fifth review («selects a record») although the lookup text of the same entry says what the handler does. Set it from the handler reading
recorded in that text. Statuses, counts and the other entries are not touched.
Usage: r50_fix_kinds.py <classification json>"""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
VOCABULARY = "a name from a fixed vocabulary, not a record selector"
PAIR = "compared with the manifest's own target before any lookup, not a record selector"
changed = {"intake_fields.id": VOCABULARY, "details.schema_id": VOCABULARY, "target.campaign_id": PAIR, "target.brief_id": PAIR}
seen = []
for entry in data["fields"]:
    if entry["route"] in ("POST …/campaigns/{campaign_id}/engine/plans", "POST …/campaigns/{campaign_id}/sandbox/commands",
                          "POST …/clients/{client_id}/brands/{brand_id}/knowledge/authorize") and entry["field"] in changed:
        assert entry["status"] == "tested" and entry["kind"] == "selects a record", (entry["route"], entry["field"], entry["kind"])
        entry["kind"] = changed[entry["field"]]
        seen.append(entry["field"])
assert sorted(seen) == sorted(changed), seen
data["kinds_updated"] = ("run 50, review 6: the kind of four entries set from the handler reading in their lookup text; the kind of the other tested "
                         "entries is still the assumption of the fifth review, not read again")
before = [(entry["route"], entry["field"], entry["status"]) for entry in data["fields"]]
assert len(before) == 29 and data["counts"]["tested"] == 26 and data["counts"]["open"] == 0, data["counts"]
path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
kinds = {}
for entry in json.loads(path.read_text(encoding="utf-8"))["fields"]:
    kinds[entry["kind"]] = kinds.get(entry["kind"], 0) + 1
print("kinds changed:", seen)
print("kinds now:", json.dumps(kinds, ensure_ascii=False, indent=1))
print("statuses unchanged:", before == [(e["route"], e["field"], e["status"]) for e in data["fields"]])

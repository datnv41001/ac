"""Mutation specs for the run 36 test. The receipt block is copied from the source file itself, so its line endings are kept.
Usage: r36_mutations.py <repo> <out folder>"""
import json
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
nl = "\r\n" if "\r\n" in (repo / "app" / "product_guide_admission.py").read_bytes().decode("utf-8") else "\n"
lines = (repo / "app" / "product_guide_admission.py").read_bytes().decode("utf-8").split(nl)
first = lines.index('    if (view.get("decision") or {}).get("receipt_id") != receipt_id:')
block = lines[first:first + 13]
assert block[8].strip() == "receipt = store.get(KnowledgeCommand, receipt_id)", block[8]
assert block[11].strip() == 'if user.id != recipient_id and (admission or user.id != receipt.actor):', block[11]
assert block[12].strip() == "missing()", block[12]
one, two, three = (
    ('if (view.get("decision") or {}).get("receipt_id") != receipt_id:', "if False:  # mutation: the named receipt need not be this document's live decision"),
    ("receipt = store.get(KnowledgeCommand, receipt_id)", "receipt = db.get(KnowledgeCommand, UUID(receipt_id))  # mutation: read by primary key, outside the caller's scope"),
    ("if user.id != recipient_id and (admission or user.id != receipt.actor):", "if False:  # mutation: the caller need not be the receipt's recipient"),
)
old = nl.join(block)
combined = old
for before, after in (one, two, three):
    assert combined.count(before) == 1, before
    combined = combined.replace(before, after)
specs = {
    "r36-mutation-recipient.json": {
        "file": "app/c3_strategy_handoff.py", "after": "def _decide(tenant, did, user, db, body):",
        "old": "or not active_approver(db, tenant, body.recipient_id, lock=True)):",
        "new": "or False):  # mutation: any recipient id is accepted, whatever its tenant",
    },
    "r36-mutation-receipt-three.json": {
        "file": "app/product_guide_admission.py", "after": "def _parent(db, user, tenant, document, receipt_id, *, admission):",
        "old": old, "new": combined,
    },
    "r36-mutation-receipt-one.json": {
        "file": "app/product_guide_admission.py", "after": "def _parent(db, user, tenant, document, receipt_id, *, admission):",
        "old": one[0], "new": one[1],
    },
}
for name, spec in specs.items():
    (out / name).write_text(json.dumps(spec, indent=1), encoding="utf-8", newline="")
    print(name, "old chars", len(spec["old"]))

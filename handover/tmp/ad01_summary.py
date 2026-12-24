"""Print the facts of a first-return record that the ledger needs.

Usage: ad01_summary.py <first-return.json>
"""

import json
import sys
from pathlib import Path

record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
run = record["run"]
print("run_id:", run["id"], "| state:", run["state"], "| deliverable_id:", run["deliverable_id"], "| checkpoints:", run["checkpoint_count"])
print("runtime_s:", record["runtime_s"], "| budget_microusd:", run["budget_microusd"], "| reserved_microusd:", run["reserved_microusd"], "| last_error:", run["last_error"])
print("commission:", {k: record["commission"][k] for k in ("plan_id", "revision", "plan_digest", "manifest_id", "manifest_digest", "target_outcome", "duration_days")})
print("journal:", run["journal"])
print("attempts:", [{k: a.get(k) for k in ("skill", "input_tokens", "output_tokens", "reported", "error")} for a in record["attempts"]])
print("input_tokens sum:", sum(a.get("input_tokens", 0) for a in record["attempts"]), "| output_tokens sum:", sum(a.get("output_tokens", 0) for a in record["attempts"]))
doc = record["document"]
print("document:", None if doc is None else {k: doc[k] for k in ("id", "title", "status", "qa_revision", "digest")})
if doc:
    print("body chars:", len(doc["body"]))
    print("body head:", doc["body"][:600])
print("model:", record["model"])

"""Print what the AD-02 after-run record says about quality issues and evidence findings.

Usage: ad02_after_run.py <after-run.json> [<share-before-qa.json>]
"""

import json
import sys
from pathlib import Path

record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print("document:", {k: record["document"][k] for k in ("status", "qa_revision", "content_keys", "title")})
print("body chars:", len(record["document"]["body"]))
print("studio:", {k: record["studio"][k] for k in ("mode", "status", "revision", "workflow", "delivery_version", "approvals", "strategy_handoff_available")})
print("groups:")
for group, fields in record["studio"]["groups"].items():
    for field, value in fields.items():
        print(f"  {group}.{field}: {str(value)[:170]!r}")
print("quality_issues:", record["studio"]["quality_issues"])
outcomes = {}
for row in record["findings"]:
    outcomes.setdefault(row["outcome"], []).append(row["field"])
for outcome, fields in outcomes.items():
    print("findings", outcome, len(fields), fields[:40])
print("model_values_in_preview:", record["model_values_in_preview"])
print("plan:", record["plan"])
print("pending:", record["pending_plan"])
for attempt in record["attempts"]:
    print("attempt", attempt["skill"], attempt["input_tokens"], attempt["output_tokens"], attempt.get("error"))
if len(sys.argv) > 2:
    print("share:", Path(sys.argv[2]).read_text(encoding="utf-8")[:400])

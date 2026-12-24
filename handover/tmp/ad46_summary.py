"""Print the agreement block of one stability summary and compare with AD-25. Read-only. Usage: ad46_summary.py <ad46 summary> <ad25 summary>"""
import json, sys
new = json.loads(open(sys.argv[1], encoding="utf-8").read())
old = json.loads(open(sys.argv[2], encoding="utf-8").read())
for label, summary in (("AD-46 (after, 3 runs)", new), ("AD-25 (before, 5 runs)", old)):
    agreement, review = summary["agreement"], summary["review"]
    print(f"== {label}")
    print("runs", summary["runs"], "| completed", summary["completed"], "| attempts", summary["attempts"], "| failed", summary["failed_attempts"])
    print("input_versions", agreement["input_versions"], "| request_versions", agreement["request_versions"])
    print("same_input_in_every_run", agreement["same_input_in_every_run"], "| identical_returns", agreement["identical_returns"], "| same_in_every_run", agreement["same_in_every_run"])
    print("fields", agreement["fields"], "| distinct_values", agreement["distinct_values"])
    print("tokens in/out", summary["tokens"]["in"], summary["tokens"]["out"], "| per run", [(r["in"], r["out"]) for r in summary["tokens"]["per_run"]])
    print("latency per call", summary["latency_s"]["per_call"], "| per run", summary["latency_s"]["per_run"])
    print("review: needs_edit", review["needs_edit"], "| findings", review["findings_by_outcome"], "| issue reasons", review["quality_issue_reasons"], "| equal to studio", review["fields_equal_to_studio_suggestion"])
for key in new["agreement"]:
    if key not in ("input_versions", "request_versions", "same_input_in_every_run", "identical_returns", "same_in_every_run", "fields", "distinct_values"):
        print("other agreement key:", key, new["agreement"][key])

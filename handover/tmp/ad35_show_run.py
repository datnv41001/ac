"""Print what one saved benchmark run holds. Read-only. Usage: ad35_show_run.py <run json> [<run json> ...]"""
import json, sys
for name in sys.argv[1:]:
    run = json.loads(open(name, encoding="utf-8").read())
    state = (run.get("run") or {}).get("state")
    print(f"== {name.split(chr(92))[-1].split('/')[-1]} | case {run.get('case')} | state {state} | attempts {len(run['attempts'])} | runtime_s {run.get('runtime_s')} | error {run.get('error')}")
    for fact in run.get("projection") or []:
        print("   fact", fact["id"], fact["category"], "|", fact["wording"][:70], "|", str(fact["qualifiers"])[:80])
    for attempt in run["attempts"]:
        print("   call", attempt["skill"], "| in", attempt.get("input_tokens"), "out", attempt.get("output_tokens"), "| s", attempt.get("seconds"), "| input", attempt["input_digest"][:10], "| error", attempt.get("error"))
    studio = run.get("studio") or {}
    print("   quality_issues", studio.get("quality_issues"), "| findings", sorted({(f["field"], f["outcome"]) for f in run.get("findings") or []})[:8], "| editorial", run.get("editorial_fields"), "| model text in preview", run.get("model_values_in_preview"))
    if run["attempts"]:
        strategy = [a for a in run["attempts"] if a["skill"].endswith("strategy")]
        if strategy:
            print("   strategy output", json.dumps(strategy[-1].get("raw_output"), ensure_ascii=False)[:500])

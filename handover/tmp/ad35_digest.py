"""Digest of the benchmark evidence: totals, one line per brief, and quotes of typical failures. Read-only.
Usage: ad35_digest.py <evidence folder> <out text file>"""
import json, sys
from collections import Counter
from pathlib import Path
folder, out = Path(sys.argv[1]), Path(sys.argv[2])
load = lambda path: json.loads(path.read_text(encoding="utf-8"))
bench, gate = load(folder / "benchmark.json"), load(folder / "gate.json")
lines = []
say = lines.append
say("== benchmark.json (briefs that reached the model)")
for key, value in bench.items():
    say(f"{key}: {json.dumps(value, ensure_ascii=False)}")
say(f"== gate.json passed: {gate['passed']}")
for key, part in gate["briefs"].items():
    say(f"   {key}: {json.dumps(part, ensure_ascii=False)[:200]}")
say("== one line per brief")
for path in sorted(folder.glob("summary-*.json")):
    s = load(path)
    key = path.stem[len("summary-"):]
    runs = [load(p) for p in sorted(folder.glob(f"run-{key}-*.json"))]
    source = next((r["case"] for r in runs if r.get("case")), {})
    issues = Counter(f"{i['group']}.{i['field']}:{i['reason']}" for r in runs for i in (r.get("studio") or {}).get("quality_issues") or [])
    say(f"{key} | persona {source.get('persona')} | action {source.get('buyer_action')} | runs {s['runs']} completed {s['completed']} attempts {s['attempts']} failed {s['failed_attempts']} | "
        f"input_versions {s['agreement']['input_versions']} identical {s['agreement']['identical_returns']} distinct {sorted(set(s['agreement']['distinct_values'].values())) if s['agreement']['distinct_values'] else []} | "
        f"needs_edit {s['review']['needs_edit']} issues {dict(s['review']['quality_issue_reasons'])} findings {s['review']['findings_by_outcome']} equal_studio {list(s['review']['fields_equal_to_studio_suggestion'].values())} "
        f"model_in_preview {s['model_values_in_preview']} | tokens/run {[(r['in'], r['out']) for r in s['tokens']['per_run']]} | per_call {s['latency_s']['per_call']['min']}-{s['latency_s']['per_call']['mean']}-{s['latency_s']['per_call']['max']} | per_run {s['latency_s']['per_run']['min']}-{s['latency_s']['per_run']['max']}")
say("== issue fields over all runs")
all_runs = [load(p) for p in sorted(folder.glob("run-*.json")) if not p.name.startswith("run-service") and not p.name.startswith("run-inhouse")]
say(json.dumps(dict(Counter(f"{i['group']}.{i['field']}:{i['reason']}" for r in all_runs for i in (r.get("studio") or {}).get("quality_issues") or [])), ensure_ascii=False))
say("== finding field by outcome over all runs (count)")
say(json.dumps(dict(Counter(f"{f['field']}:{f['outcome']}" for r in all_runs for f in r.get("findings") or [])), ensure_ascii=False))
say("== model-written fields whose value equals the Studio suggestion, over runs")
for group in ("research", "strategy", "measurement"):
    say(f"   {group}: " + json.dumps(dict(Counter(f for r in all_runs for f in r.get("editorial_fields") or [] if f.startswith(group + "."))), ensure_ascii=False))
say("== state of runs: " + json.dumps(dict(Counter((r.get("run") or {}).get("state") or r.get("error", "?")[:40] for r in all_runs)), ensure_ascii=False))
for key in ("v2-05", "agency-01"):
    run = load(folder / f"run-{key}-1.json")
    say(f"== quotes from {key} run 1")
    for attempt in run["attempts"]:
        say(f"   {attempt['skill']}: " + json.dumps(attempt.get("raw_output"), ensure_ascii=False)[:700])
    say("   issues: " + json.dumps((run.get("studio") or {}).get("quality_issues"), ensure_ascii=False)[:400])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(line[:1300] for line in lines))

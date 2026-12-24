"""Print the stability summary and a few per-run facts from AD-25 evidence (read-only).

Usage: ad25_show.py <evidence folder> <summary file name>
"""

import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
summary = json.loads((folder / sys.argv[2]).read_text(encoding="utf-8"))
print(json.dumps({key: summary[key] for key in ("runs", "states", "completed", "completion_rate", "attempts", "failed_attempts", "model_values_in_preview")}, ensure_ascii=False))
print("tokens:", summary["tokens"]["in"], "in /", summary["tokens"]["out"], "out | per run:", [(row["number"], row["in"], row["out"]) for row in summary["tokens"]["per_run"]])
print("latency per call:", summary["latency_s"]["per_call"])
print("latency per skill:", json.dumps(summary["latency_s"]["per_skill"]))
print("latency per run:", summary["latency_s"]["per_run"])
print("review:", json.dumps(summary["review"], ensure_ascii=False))
print("agreement:", json.dumps(summary["agreement"], ensure_ascii=False))
for path in sorted(folder.glob("run-*.json"), key=lambda item: int(item.stem.split("-")[1])):
    run = json.loads(path.read_text(encoding="utf-8"))
    row = run.get("run") or {}
    print(f"--- {path.name}: state={row.get('state')} deliverable={row.get('deliverable_id')} checkpoints={row.get('checkpoint_count')} last_error={row.get('last_error')!r} "
          f"runtime={run.get('runtime_s')} queue_http={run.get('queue_http')} error={run.get('error')}")
    print("    brief:", {key: run["brief"][key] for key in ("id", "revision", "digest", "duration_days")}, "objective:", run["brief"]["objective"])
    for attempt in run["attempts"]:
        print(f"    {attempt['skill']}: {attempt.get('input_tokens')} in {attempt.get('output_tokens')} out {attempt.get('seconds')} s reported={attempt.get('reported')} input={attempt.get('input_digest', '')[:12]} request={attempt.get('request_digest', '')[:12]}")
        print("       raw:", json.dumps(attempt.get("raw_output"), ensure_ascii=False)[:420])

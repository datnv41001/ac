"""Recompute the AD-25 summary from all run files, then show how the model inputs differ between runs.

Usage: ad25_diff.py <evidence folder> <pinned model digest>
Reads run-*.json only; writes summary.json next to them (same content the CLI in the repository writes).
"""

import difflib
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("run-*.json"), key=lambda item: int(item.stem.split("-")[1]))]
print("run files:", [run["number"] for run in runs])
for skill in sorted({attempt["skill"] for run in runs for attempt in run["attempts"]}):
    groups = {}
    for run in runs:
        for attempt in run["attempts"]:
            if attempt["skill"] == skill:
                groups.setdefault(attempt["input_digest"][:12], []).append((run["number"], attempt))
    print(f"== {skill}: {len(groups)} input version(s):", {digest: [number for number, _ in rows] for digest, rows in groups.items()})
    versions = list(groups.values())
    if len(versions) > 1 and all("messages" in attempt for _, attempt in versions[0]) and all("messages" in attempt for _, attempt in versions[1]):
        left = json.dumps(versions[0][0][1]["messages"], ensure_ascii=False, indent=1).splitlines()
        right = json.dumps(versions[1][0][1]["messages"], ensure_ascii=False, indent=1).splitlines()
        changed = [line for line in difflib.unified_diff(left, right, lineterm="", n=0) if line[:1] in "+-" and not line.startswith(("+++", "---"))]
        print(f"   differences between run {versions[0][0][0]} and run {versions[1][0][0]}: {len(changed)} line(s)")
        for line in changed[:12]:
            print("   ", line[:400])
        if versions[0][0][1].get("messages"):
            text = versions[0][0][1]["messages"][-1]["content"]
            print("    last message of run", versions[0][0][0], "(", len(text), "chars ) starts:", text[:200].replace("\n", " / "))
for run in runs:
    row = run.get("run") or {}
    print(f"run {run['number']}: state={row.get('state')} checkpoints={row.get('checkpoint_count')} runtime={run.get('runtime_s')} tokens="
          f"{sum(a.get('input_tokens') or 0 for a in run['attempts'])}/{sum(a.get('output_tokens') or 0 for a in run['attempts'])} "
          f"editorial={len(run.get('editorial_fields') or [])}/{run.get('staff_fields')} open={sum(1 for f in run.get('findings') or [] if f['outcome'] == 'unresolved')} "
          f"issues={[issue['field'] + ':' + issue['reason'] for issue in (run.get('studio') or {}).get('quality_issues') or []]} doc_digest={(run.get('document') or {}).get('digest', '')[:12]}")

"""Run 125 (main session): usage of a subagent, summed per model request from its model-io rollout file (response.usage), split
at a boundary time (the first session of the records agent ended at 15:34:40.991Z; the resumed session began at 15:34:52.125Z).
Compares the sums with the numbers of the application (metadata.json of the agent folder; the completion events of the app log).
Read-only. Prints totals only.
Usage: r125m_usage.py <rollout jsonl> <out> [boundary ISO]"""
import json
import sys
from pathlib import Path

path, out = Path(sys.argv[1]), Path(sys.argv[2])
BOUNDARY = sys.argv[3] if len(sys.argv) > 3 else None
KEYS = ("inputTokens", "outputTokens", "totalTokens", "cacheReadTokens", "cacheWriteTokens")
parts = {"before": [], "after": []}
gaps = []
previous = None
stamps = []
for raw in path.read_bytes().decode("utf-8", errors="replace").split("\n"):
    if not raw.strip():
        continue
    event = json.loads(raw)
    if event.get("type") != "model_io":
        continue
    usage = (event.get("response") or {}).get("usage") or {}
    stamp = event["completedAt"]
    stamps.append(stamp)
    if previous and previous < "2026-12-17T15:34:40.991Z" < stamp:
        gaps.append((previous, stamp))
    previous = stamp
    which = "after" if BOUNDARY and stamp >= BOUNDARY else "before"
    parts[which].append((event.get("attempt"), tuple(usage.get(k) for k in KEYS)))
lines = [f"{path.name}: {len(stamps)} model requests | first {stamps[0]} | last {stamps[-1]} | boundary {BOUNDARY}"]
for name, rows in parts.items():
    sums = [sum((r[1][i] or 0) for r in rows) for i in range(len(KEYS))]
    attempts = sum(1 for r in rows if (r[0] or 1) > 1)
    lines.append(f"{name}: {len(rows)} requests (retried attempts among them: {attempts}) | " + " | ".join(f"{k} {s}" for k, s in zip(KEYS, sums)))
for gap in gaps:
    lines.append(f"gap around the boundary: {gap[0]} -> {gap[1]}")
missing = [s for s in stamps if s < "2026-12-17T15:34:40.991Z"]
lines.append(f"requests before the first session's end: {len(missing)}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines))

"""Run 125 (main session): the usage events of the MAIN session's own turn in the application log of 17/12/2026 (events
model.request.completed / subagent.* with sessionId of the main session), since 14:30Z — to see whether the application holds a
measurable number for the main session (ids are never printed). Read-only.
Usage: r125m_mainusage.py <app log jsonl> <main session id> <out>"""
import json
import sys
from pathlib import Path

log, main, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
rows = []
events = {}
for number, raw in enumerate(log.read_bytes().decode("utf-8", errors="replace").split("\n"), 1):
    if not raw.strip() or '"sessionId":"' + main + '"' not in raw:
        continue
    try:
        event = json.loads(raw)
    except ValueError:
        continue
    if event.get("sessionId") != main or event.get("timestamp", "") < "2026-12-17T14:30":
        continue
    name = event.get("event")
    events[name] = events.get(name, 0) + 1
    context = event.get("context") or {}
    if name == "model.request.completed":
        rows.append((number, event["timestamp"][11:19], event.get("status"), context.get("iteration"), context.get("toolCallCount"), context.get("totalTokens"), event.get("durationMs"), context.get("modelId")))
lines = [f"events of the main session since 14:30Z by name: {events}"]
lines.append(f"model.request.completed events: {len(rows)} | first {rows[0][1] if rows else None} | last {rows[-1][1] if rows else None}")
for row in rows[:6]:
    lines.append(f"   line {row[0]} {row[1]} status {row[2]} iteration {row[3]} toolCalls {row[4]} totalTokens {row[5]} durationMs {row[6]} model {row[7]}")
lines.append("   …")
for row in rows[-10:]:
    lines.append(f"   line {row[0]} {row[1]} status {row[2]} iteration {row[3]} toolCalls {row[4]} totalTokens {row[5]} durationMs {row[6]} model {row[7]}")
tokens = [r[5] for r in rows if isinstance(r[5], int)]
lines.append(f"totalTokens: max {max(tokens) if tokens else None} | sum of all events {sum(tokens)} | sum of the maxima per iteration group see below")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines))

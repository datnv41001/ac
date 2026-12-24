"""Run 125 (main session): the usage of the subagents of the run as metadata copies WITHOUT ids and without the prompt (the raw
application record carries agentId, session ids and the prompt). Never prints an agent id.
Writes $W/tmp/r125-reader1-agent-meta.json and, when it exists, $W/tmp/r125-records-agent-meta.json (the fields the closing
and r125_evidence.py read: status, createdAt, completedAt, totalDurationMs, totalTokens, totalToolUseCount).
Usage: r125m_agentmeta.py <agents dir of the session> <W tmp>"""
import json
import sys
from pathlib import Path

A, T = Path(sys.argv[1]), Path(sys.argv[2])
FIELDS = ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")
WANT = {"reader1": "Ledger reader run 125", "records": "Records agent run 125"}
found = {}
for d in sorted(A.iterdir()):
    meta = d / "metadata.json"
    if not meta.is_file() or not d.name.startswith("agent_"):
        continue
    try:
        m = json.loads(meta.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        continue
    created = str(m.get("createdAt", ""))
    if not created.startswith("2026-12-17T1") or created[11:13] not in ("13", "14", "15"):  # UTC 13:xx-15:xx = local 20:xx-22:xx on 17/12
        continue
    desc = str(m.get("description", ""))
    for key, marker in WANT.items():
        if key not in found and marker.lower() in desc.lower():
            found[key] = m
for key in WANT:
    if key not in found:
        print(f"{key}: not found among the finished agents of this session (still running, or its description differs)")
        continue
    m = found[key]
    out = T / f"r125-{key}-agent-meta.json"
    out.write_text(json.dumps({k: m.get(k) for k in FIELDS}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{key}: status {m.get('status')} | created {m.get('createdAt')} | completed {m.get('completedAt')} | totalTokens {m.get('totalTokens')} | tool uses {m.get('totalToolUseCount')} | duration {m.get('totalDurationMs')} ms -> {out.name}")
text = (T / "r125-reader1-agent-meta.json").read_text(encoding="utf-8")
assert "agentId" not in text and "prompt" not in text and "SessionId" not in text

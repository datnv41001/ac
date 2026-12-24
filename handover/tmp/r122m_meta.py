# r122m_meta.py — run 122 (main session): write the usage files the closing script reads (tmp/r122-agent-meta.json,
# r122-codefacts-agent-meta.json, r122-code-agent-meta.json, r122-records-agent-meta.json) from the metadata files of the
# agents of this run. The code slot merges the TWO agents that wrote the code (the SQL layer and the Python layer): tokens
# and tool uses are summed, the two source totals are quoted in the file. Nothing is typed by hand. A missing or unfinished
# agent stops the script. Usage: r122m_meta.py
import json
from pathlib import Path

AGENTS = Path("C:/Users/PC/.zcode/cli/agents/sess_75dbaddb-edee-4e0e-99f3-390fddebf949")
T = Path(__file__).resolve().parent
SLOTS = {"r122-agent-meta.json": ["agent_96efbbd4-8413-4ca1-bbf4-1eab55021739"],
         "r122-codefacts-agent-meta.json": ["agent_cd5e2693-b84f-4d61-a8bf-e2aa8d1941b5"],
         "r122-code-agent-meta.json": ["agent_2dcc1c48-07a7-4487-8d4b-f53d97744c2c", "agent_96d4d7b3-b2d4-4dcf-81d7-6d11e6de7505"],
         "r122-records-agent-meta.json": ["agent_9a74356c-e13f-4e0d-90d4-9ba496b79798"]}
for target, ids in SLOTS.items():
    metas = []
    for agent_id in ids:
        meta = json.loads((AGENTS / agent_id / "metadata.json").read_text(encoding="utf-8"))
        assert meta.get("status") == "completed", (agent_id, meta.get("status"))
        assert isinstance(meta.get("totalTokens"), int) and isinstance(meta.get("totalToolUseCount"), int), agent_id
        metas.append(meta)
    if len(metas) == 1:
        out = metas[0]
    else:
        out = dict(metas[0])
        out["description"] = " + ".join(m["description"] for m in metas)
        out["totalTokens"] = sum(m["totalTokens"] for m in metas)
        out["totalToolUseCount"] = sum(m["totalToolUseCount"] for m in metas)
        out["totalDurationMs"] = max(m["totalDurationMs"] for m in metas)
        out["sources"] = [{"agentId": m["agentId"], "description": m["description"], "totalTokens": m["totalTokens"],
                           "totalToolUseCount": m["totalToolUseCount"], "totalDurationMs": m["totalDurationMs"]} for m in metas]
    (T / target).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{target}: status {out['status']} | tokens {out['totalTokens']} | tools {out['totalToolUseCount']} | {out['description'][:90]}")

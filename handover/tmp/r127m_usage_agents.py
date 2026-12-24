"""Run 127 (main session): writes the agents json of the usage tool (ids stay in this file and in the json, never printed) and, for an
agent whose model-io file exists NOW, stores the sums per request measured from it (the application keeps only its three newest files:
the sums are kept here before the file is rotated away) and the application's own count of the agent's tool uses. Read-only on the
application's records. Run it right after every agent completes, and once more before the usage evidence is written.
Usage: r127m_usage_agents.py <Z as posix> <agents json out>"""
import hashlib
import json
import sys
from pathlib import Path

Z, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SESSION = "sess_75dbaddb-edee-4e0e-99f3-390fddebf949"
ROLES = {"reader": ("Ledger reader run 127", "agent_278d3d2d-6aad-47a3-81ee-99101ae65dcc"),
         "facts": ("Billing page facts run 127", "agent_2d37da53-beee-4eed-8e9f-f072f128cc9f"),
         "records": ("Run 127 records toolchain", "agent_150832d6-51aa-46ea-b5ba-0be43b7fa779")}
old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
KEYS = ("inputTokens", "outputTokens", "totalTokens", "cacheReadTokens")
agents = {}
for role, (description, agent) in ROLES.items():
    meta_path = Z / "agents" / SESSION / agent / "metadata.json"
    assert meta_path.exists(), role
    meta = json.loads(meta_path.read_bytes().decode("utf-8"))
    assert meta["description"] == description, (role, meta["description"])
    rollout = Z / "rollout" / f"model-io-sess_subagent_{agent}.jsonl"
    spec = {"rollout": str(rollout) if rollout.exists() else None, "meta": str(meta_path)}
    if rollout.exists():
        sums, count = [0, 0, 0, 0], 0
        for raw in rollout.read_bytes().decode("utf-8", errors="replace").split("\n"):
            if raw.strip():
                event = json.loads(raw)
                if event.get("type") == "model_io":
                    usage = (event.get("response") or {}).get("usage") or {}
                    sums = [a + (usage.get(k) or 0) for a, k in zip(sums, KEYS)]
                    count += 1
        spec["per_request"] = {"requests": count, "input": sums[0], "output": sums[1], "cache_read": sums[3], "tokens": sums[2]}
        spec["rollout_sha256"] = hashlib.sha256(rollout.read_bytes()).hexdigest()
    elif old.get(role, {}).get("per_request"):
        spec["per_request"] = old[role]["per_request"]  # kept from an earlier run of this tool, before the file was rotated away
    if meta.get("status") == "completed":
        # the application's own count of the agent's TOOL USES: a different number from the model requests of per_request
        spec["tool_uses"] = meta["totalToolUseCount"]
    else:
        spec["tool_uses"] = old.get(role, {}).get("tool_uses")
    agents[role] = spec
    print(role, "| status:", meta.get("status"), "| per-request file:", "present" if rollout.exists() else "absent",
          "| sums kept:", "yes" if spec.get("per_request") else "no", "| tool uses:", spec["tool_uses"])
OUT.write_text(json.dumps(agents, indent=1) + "\n", encoding="utf-8", newline="\n")
print("written", OUT.name)

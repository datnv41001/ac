"""Run 126 (main session): writes the agents json of the usage tool (ids stay in this file, never printed) and, for an agent whose
model-io file exists NOW, stores the sums per request measured from it (the application keeps only its three newest files: the
sums are kept here before the file is rotated away). Read-only on the application's records.
Usage: r126m_usage_agents.py <Z as posix> <agents json out>"""
import hashlib
import json
import sys
from pathlib import Path

Z, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SESSION = "sess_75dbaddb-edee-4e0e-99f3-390fddebf949"
ROLES = {"reader": ("Ledger reader run 126", "agent_4103b802-2c2f-4d4a-9a29-e6ceb7fcf6ab"),
         "facts": ("Billing code facts run 126", "agent_fe87435f-e50d-4a8d-9ea8-4176fe921344"),
         "records": ("Records agent run 126", "agent_5f7a9d77-5399-4ed3-beb8-13487bc70a23")}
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
        # (run 126: the ledger reader made 59 tool uses in 42 model requests); null while the agent runs
        spec["tool_uses"] = meta["totalToolUseCount"]
    else:
        spec["tool_uses"] = old.get(role, {}).get("tool_uses")
    agents[role] = spec
    print(role, "| per-request file:", "present" if rollout.exists() else "absent", "| sums kept:", "yes" if spec.get("per_request") else "no",
          "| tool uses:", spec["tool_uses"])
OUT.write_text(json.dumps(agents, indent=1) + "\n", encoding="utf-8", newline="\n")
print("written", OUT.name)
